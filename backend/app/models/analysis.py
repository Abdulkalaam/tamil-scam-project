from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AnalysisRecord(Base):
    """Persisted record of each analyzed SMS (from text or OCR image)."""

    __tablename__ = "analysis_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    input_source: Mapped[str] = mapped_column(String(16), nullable=False, index=True)  # "text" | "image"
    original_filename: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    cleaned_text: Mapped[str] = mapped_column(Text, nullable=False)
    detected_language: Mapped[str] = mapped_column(String(32), nullable=False, index=True)

    verdict: Mapped[str] = mapped_column(String(24), nullable=False, index=True)  # Safe | Suspicious | Scam
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 - 100.0
    confidence: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 - 1.0
    scam_category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 - 100.0
    lexical_score: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0 - 100.0
    ocr_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    highlighted_spans: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    token_attributions: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    reasons: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    scam_reasons: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    safe_reasons: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    similar_messages: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    advice: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)

    processing_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
