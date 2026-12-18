import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import desc, func, or_, text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.analysis import AnalysisRecord
from app.schemas.analysis import (
    AnalysisResponse,
    AnalyzeTextRequest,
    CategoryStat,
    DashboardStatsResponse,
    HealthResponse,
    HistoryItem,
    HistoryListResponse,
    LanguageStat,
    OCRInfo,
    SampleItem,
    ScoreBreakdown,
    TrendPoint,
)
from app.services.scam_detector import ScamDetectionPipeline

router = APIRouter()


def get_pipeline(request: Request) -> ScamDetectionPipeline:
    pipeline: Optional[ScamDetectionPipeline] = getattr(request.app.state, "pipeline", None)
    if pipeline is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Detection pipeline is not initialized yet.",
        )
    return pipeline


def _record_to_analysis_response(
    record: AnalysisRecord,
    embedding_model: str,
) -> AnalysisResponse:
    ocr_info = None
    if record.input_source == "image":
        ocr_info = OCRInfo(
            extracted_text=record.raw_text,
            ocr_confidence=record.ocr_confidence or 0.0,
            detected_blocks=max(1, len(record.raw_text.splitlines())),
            image_width=0,
            image_height=0,
            filename=record.original_filename or "uploaded_image",
        )

    sim_msgs = record.similar_messages or []
    max_scam = max((m["similarity"] for m in sim_msgs if m.get("label") == "scam"), default=0.0)
    max_safe = max((m["similarity"] for m in sim_msgs if m.get("label") == "safe"), default=0.0)

    return AnalysisResponse(
        id=record.id,
        input_source=record.input_source,  # type: ignore[arg-type]
        original_filename=record.original_filename,
        raw_text=record.raw_text,
        cleaned_text=record.cleaned_text,
        detected_language=record.detected_language,
        verdict=record.verdict,  # type: ignore[arg-type]
        risk_score=record.risk_score,
        confidence=record.confidence,
        scam_category=record.scam_category,
        breakdown=ScoreBreakdown(
            similarity_score=record.similarity_score,
            lexical_score=record.lexical_score,
            max_scam_similarity=round(max_scam, 4),
            max_safe_similarity=round(max_safe, 4),
            embedding_model=embedding_model,
        ),
        ocr_info=ocr_info,
        highlighted_spans=record.highlighted_spans or [],
        token_attributions=record.token_attributions or [],
        reasons=record.reasons or [],
        scam_reasons=record.scam_reasons or ([] if record.verdict == "Safe" else (record.reasons or [])),
        safe_reasons=record.safe_reasons or ((record.reasons or []) if record.verdict == "Safe" else []),
        similar_messages=sim_msgs,
        advice=record.advice or [],
        processing_time_ms=record.processing_time_ms,
        created_at=record.created_at,
    )


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    pipeline: Optional[ScamDetectionPipeline] = getattr(request.app.state, "pipeline", None)
    model_loaded = bool(pipeline and pipeline.vector_engine.is_ready)
    index_size = pipeline.vector_engine.index_size if pipeline else 0
    ocr_ready = bool(pipeline and pipeline.ocr_service.is_ready)

    return HealthResponse(
        status="ok" if (db_ok and model_loaded) else "degraded",
        model_loaded=model_loaded,
        embedding_model=settings.EMBEDDING_MODEL,
        faiss_index_size=index_size,
        ocr_ready=ocr_ready,
        database_connected=db_ok,
    )


@router.post("/analyze/text", response_model=AnalysisResponse, tags=["Detection"])
def analyze_text_sms(
    payload: AnalyzeTextRequest,
    db: Session = Depends(get_db),
    pipeline: ScamDetectionPipeline = Depends(get_pipeline),
) -> AnalysisResponse:
    try:
        return pipeline.analyze_text(
            db=db,
            raw_text=payload.text,
            top_k=payload.top_k,
            input_source="text",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/analyze/image", response_model=AnalysisResponse, tags=["Detection"])
async def analyze_image_sms(
    file: UploadFile = File(...),
    top_k: int = Form(default=5, ge=1, le=15),
    db: Session = Depends(get_db),
    pipeline: ScamDetectionPipeline = Depends(get_pipeline),
    settings: Settings = Depends(get_settings),
) -> AnalysisResponse:
    # Read up to MAX_IMAGE_SIZE_BYTES + 1 to detect oversized files before loading huge buffers
    max_bytes = settings.MAX_IMAGE_SIZE_BYTES
    file_bytes = await file.read(max_bytes + 1)
    if len(file_bytes) > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {max_mb:.1f} MB.",
        )

    return pipeline.analyze_image(
        db=db,
        file_bytes=file_bytes,
        filename=file.filename or "screenshot.png",
        content_type=file.content_type,
        top_k=top_k,
    )


@router.get("/history", response_model=HistoryListResponse, tags=["History"])
def list_history(
    search: Optional[str] = Query(default=None, max_length=200),
    verdict: Optional[str] = Query(default=None, pattern="^(Safe|Suspicious|Scam)$"),
    input_source: Optional[str] = Query(default=None, pattern="^(text|image)$"),
    language: Optional[str] = Query(default=None, max_length=40),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=100),
    db: Session = Depends(get_db),
) -> HistoryListResponse:
    query = db.query(AnalysisRecord)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                AnalysisRecord.cleaned_text.ilike(pattern),
                AnalysisRecord.scam_category.ilike(pattern),
                AnalysisRecord.detected_language.ilike(pattern),
            )
        )
    if verdict:
        query = query.filter(AnalysisRecord.verdict == verdict)
    if input_source:
        query = query.filter(AnalysisRecord.input_source == input_source)
    if language:
        query = query.filter(AnalysisRecord.detected_language == language)

    total = query.count()
    rows = (
        query.order_by(desc(AnalysisRecord.created_at), desc(AnalysisRecord.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return HistoryListResponse(
        items=[HistoryItem.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/history/{record_id}", response_model=AnalysisResponse, tags=["History"])
def get_history_detail(
    record_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AnalysisResponse:
    record = db.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")
    return _record_to_analysis_response(record, settings.EMBEDDING_MODEL)


@router.delete("/history/{record_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["History"])
def delete_history_record(
    record_id: int,
    db: Session = Depends(get_db),
) -> None:
    record = db.query(AnalysisRecord).filter(AnalysisRecord.id == record_id).first()
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis record not found.")
    db.delete(record)
    db.commit()


@router.get("/dashboard/stats", response_model=DashboardStatsResponse, tags=["Dashboard"])
def get_dashboard_stats(
    db: Session = Depends(get_db),
) -> DashboardStatsResponse:
    total = db.query(func.count(AnalysisRecord.id)).scalar() or 0
    scam_count = db.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.verdict == "Scam").scalar() or 0
    suspicious_count = (
        db.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.verdict == "Suspicious").scalar() or 0
    )
    safe_count = db.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.verdict == "Safe").scalar() or 0
    ocr_count = db.query(func.count(AnalysisRecord.id)).filter(AnalysisRecord.input_source == "image").scalar() or 0
    avg_risk = db.query(func.avg(AnalysisRecord.risk_score)).scalar()
    average_risk_score = round(float(avg_risk), 2) if avg_risk is not None else 0.0

    cat_rows = (
        db.query(AnalysisRecord.scam_category, func.count(AnalysisRecord.id))
        .group_by(AnalysisRecord.scam_category)
        .order_by(desc(func.count(AnalysisRecord.id)))
        .all()
    )
    category_breakdown = [CategoryStat(category=c, count=n) for c, n in cat_rows]

    lang_rows = (
        db.query(AnalysisRecord.detected_language, func.count(AnalysisRecord.id))
        .group_by(AnalysisRecord.detected_language)
        .order_by(desc(func.count(AnalysisRecord.id)))
        .all()
    )
    language_breakdown = [LanguageStat(language=lang, count=n) for lang, n in lang_rows]

    # Build chronological trend grouped by YYYY-MM-DD
    all_for_trend = (
        db.query(AnalysisRecord.created_at, AnalysisRecord.verdict)
        .order_by(AnalysisRecord.created_at.asc())
        .all()
    )
    buckets: Dict[str, Dict[str, int]] = defaultdict(lambda: {"scam": 0, "suspicious": 0, "safe": 0, "total": 0})
    for created_at, verdict in all_for_trend:
        day_str = created_at.strftime("%Y-%m-%d")
        key = verdict.lower()
        if key in buckets[day_str]:
            buckets[day_str][key] += 1
        buckets[day_str]["total"] += 1

    trend = [
        TrendPoint(
            date=day,
            scam=vals["scam"],
            suspicious=vals["suspicious"],
            safe=vals["safe"],
            total=vals["total"],
        )
        for day, vals in sorted(buckets.items())[-14:]
    ]

    recent_rows = (
        db.query(AnalysisRecord)
        .order_by(desc(AnalysisRecord.created_at), desc(AnalysisRecord.id))
        .limit(8)
        .all()
    )

    return DashboardStatsResponse(
        total_analyzed=total,
        scam_count=scam_count,
        suspicious_count=suspicious_count,
        safe_count=safe_count,
        ocr_count=ocr_count,
        average_risk_score=average_risk_score,
        category_breakdown=category_breakdown,
        language_breakdown=language_breakdown,
        trend=trend,
        recent_analyses=[HistoryItem.model_validate(r) for r in recent_rows],
    )


@router.get("/samples", response_model=List[SampleItem], tags=["Dataset"])
def get_curated_samples(
    settings: Settings = Depends(get_settings),
) -> List[SampleItem]:
    """Return representative Tamil, English, and Tanglish SMS examples for quick testing."""
    dataset_path = Path(settings.DATASET_PATH)
    if not dataset_path.exists():
        return []
    records = json.loads(dataset_path.read_text(encoding="utf-8"))
    preferred_ids = [
        "scam_ta_001",
        "scam_ta_002",
        "scam_tg_001",
        "scam_tg_003",
        "scam_en_001",
        "scam_en_010",
        "safe_ta_002",
        "safe_tg_002",
        "safe_en_001",
    ]
    by_id = {r["id"]: r for r in records}
    selected = [SampleItem(**by_id[sid]) for sid in preferred_ids if sid in by_id]
    return selected
