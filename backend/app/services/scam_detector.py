import time
from typing import Dict, List, Literal, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.analysis import AnalysisRecord
from app.schemas.analysis import AnalysisResponse, OCRInfo, ScoreBreakdown, TokenAttribution, VerdictType
from app.services.advice_engine import generate_safety_advice
from app.services.lexical_analyzer import analyze_lexical_evidence
from app.services.ocr_service import OCRExtractionResult, OCRService
from app.services.text_processor import clean_sms_text, detect_language
from app.services.vector_engine import VectorSearchEngine


class ScamDetectionPipeline:
    """Unified Tamil/English/Tanglish financial scam SMS detection & explainability pipeline."""

    def __init__(
        self,
        settings: Settings,
        vector_engine: VectorSearchEngine,
        ocr_service: OCRService,
    ) -> None:
        self.settings = settings
        self.vector_engine = vector_engine
        self.ocr_service = ocr_service

    def _determine_category(
        self,
        verdict: VerdictType,
        semantic_votes: Dict[str, float],
        lexical_votes: Dict[str, float],
    ) -> str:
        if verdict == "Safe":
            return "Safe / Legitimate"

        combined: Dict[str, float] = {}
        for cat, val in semantic_votes.items():
            combined[cat] = combined.get(cat, 0.0) + val * 1.4
        for cat, val in lexical_votes.items():
            combined[cat] = combined.get(cat, 0.0) + (val / 35.0)

        if not combined:
            return "Suspicious Financial Alert"
        return max(combined.items(), key=lambda kv: kv[1])[0]

    def _fuse_scores(
        self,
        similarity_score: float,
        max_scam_sim: float,
        max_safe_sim: float,
        lexical_score: float,
        protective_hits: int,
        has_url_flag: bool,
    ) -> float:
        """Combine vector similarity score and lexical evidence into a calibrated 0-100 risk score."""
        fused = 0.60 * similarity_score + 0.40 * lexical_score

        # Strong semantic match + supporting lexical cues
        if max_scam_sim >= 0.70 and max_scam_sim > max_safe_sim + 0.08 and lexical_score >= 25.0:
            fused = max(fused, 72.0)

        # Severe multi-indicator lexical evidence (e.g., shortened URL + OTP/remote access)
        if lexical_score >= 64.0 and max_safe_sim < 0.72:
            fused = max(fused, 68.0)

        # Dampen false positives when text matches legitimate safe alerts and warns against sharing OTP
        if protective_hits >= 1 and not has_url_flag and max_safe_sim >= max_scam_sim:
            fused = min(fused, 28.0)

        return round(float(max(0.0, min(100.0, fused))), 2)

    def _classify_verdict(self, risk_score: float) -> VerdictType:
        if risk_score >= 60.0:
            return "Scam"
        if risk_score >= 34.0:
            return "Suspicious"
        return "Safe"

    def _compute_confidence(
        self,
        risk_score: float,
        verdict: VerdictType,
        similarity_score: float,
        lexical_score: float,
        max_scam_sim: float,
        max_safe_sim: float,
    ) -> float:
        """Compute calibrated prediction confidence in [0.50, 0.99]."""
        if verdict == "Scam":
            boundary_dist = (risk_score - 60.0) / 40.0
        elif verdict == "Safe":
            boundary_dist = (34.0 - risk_score) / 34.0
        else:
            # Suspicious sits in [34, 60]
            mid_dist = 1.0 - abs(risk_score - 47.0) / 13.0
            boundary_dist = 0.35 + 0.35 * max(0.0, mid_dist)

        signal_agreement = 1.0 - min(1.0, abs(similarity_score - lexical_score) / 100.0)
        semantic_strength = max(max_scam_sim, max_safe_sim)
        conf = 0.52 + 0.28 * min(1.0, max(0.0, boundary_dist)) + 0.12 * signal_agreement + 0.08 * semantic_strength
        return round(float(max(0.50, min(0.99, conf))), 4)

    def _build_bidirectional_reasons(
        self,
        verdict: VerdictType,
        language: str,
        similarity_score: float,
        max_scam_sim: float,
        max_safe_sim: float,
        lexical_reasons: List[str],
        matched_categories: Set[str],
        protective_reasons: List[str],
        token_attributions: List[TokenAttribution],
        top_neighbor_category: Optional[str],
    ) -> Tuple[List[str], List[str], List[str]]:
        """Explain both why the SMS could be a scam AND why it might not be a scam."""
        scam_reasons: List[str] = []
        safe_reasons: List[str] = []

        # --- Why it IS / could be a scam ---
        if max_scam_sim >= 0.35 and (max_scam_sim >= max_safe_sim or max_scam_sim >= 0.45):
            cat_note = f" ({top_neighbor_category})" if top_neighbor_category else ""
            scam_reasons.append(
                f"Transformer semantic search matched known scam patterns{cat_note} with {max_scam_sim * 100:.1f}% peak cosine similarity (similarity risk score: {similarity_score:.1f}/100)."
            )

        scam_reasons.extend(lexical_reasons)

        scam_tokens = [
            f"'{t.token}' (+{t.score:.2f})"
            for t in sorted(
                (a for a in token_attributions if a.direction == "scam"),
                key=lambda a: a.score,
                reverse=True,
            )[:4]
        ]
        if scam_tokens:
            scam_reasons.append(
                f"Transformer leave-one-out attribution found scam-driving tokens: {', '.join(scam_tokens)}."
            )

        if not scam_reasons:
            scam_reasons.append(
                "No phishing URLs, credential theft requests, urgency threats, or high-confidence scam semantic matches were detected."
            )

        # --- Why it is NOT / may not be a scam ---
        if max_safe_sim >= 0.35 and (max_safe_sim > max_scam_sim or max_safe_sim >= 0.48):
            safe_reasons.append(
                f"Semantic embedding aligns with verified legitimate {language} SMS alerts ({max_safe_sim * 100:.1f}% peak cosine similarity)."
            )

        safe_reasons.extend(protective_reasons)

        if "url" not in matched_categories:
            safe_reasons.append("No suspicious, shortened, or unencrypted phishing URLs were found.")
        if "otp_credential" not in matched_categories and "remote_access" not in matched_categories:
            safe_reasons.append(
                "Does not ask to share an OTP, ATM/UPI PIN, CVV, or install remote-access apps (AnyDesk/TeamViewer)."
            )
        if "payment_upi" not in matched_categories:
            safe_reasons.append("No upfront fee demand, tax/GST payment lure, or UPI collect request detected.")
        if "urgency" not in matched_categories and verdict == "Safe":
            safe_reasons.append("No artificial countdowns or account-disconnection intimidation tactics present.")

        safe_tokens = [
            f"'{t.token}' ({t.score:.2f})"
            for t in sorted(
                (a for a in token_attributions if a.direction == "safe"),
                key=lambda a: a.score,
            )[:4]
        ]
        if safe_tokens:
            safe_reasons.append(
                f"Transformer leave-one-out attribution found safe-leaning tokens: {', '.join(safe_tokens)}."
            )

        if verdict == "Scam":
            safe_reasons.append(
                "Overall assessment: Despite any absent attack vectors above, active scam signals strongly outweigh safe indicators."
            )

        combined_reasons = scam_reasons if verdict != "Safe" else safe_reasons
        return scam_reasons, safe_reasons, combined_reasons

    def analyze_text(
        self,
        db: Session,
        raw_text: str,
        top_k: int = 5,
        input_source: Literal["text", "image"] = "text",
        ocr_result: Optional[OCRExtractionResult] = None,
    ) -> AnalysisResponse:
        """Run the full detection, explainability, and persistence pipeline."""
        start_time = time.perf_counter()

        cleaned_text = clean_sms_text(raw_text)
        if len(cleaned_text) < 3:
            raise ValueError("Cleaned SMS text must contain at least 3 characters.")

        detected_language = detect_language(cleaned_text)

        # 1. Transformer embedding + FAISS similarity search
        search_res = self.vector_engine.search_similar(cleaned_text, top_k=top_k)

        # 2. Lexical & structural evidence
        lexical_res = analyze_lexical_evidence(cleaned_text)
        has_url_flag = any(span.category == "url" for span in lexical_res.highlighted_spans)

        # 3. Fusion & decision
        risk_score = self._fuse_scores(
            similarity_score=search_res.similarity_score,
            max_scam_sim=search_res.max_scam_similarity,
            max_safe_sim=search_res.max_safe_similarity,
            lexical_score=lexical_res.lexical_score,
            protective_hits=lexical_res.protective_hits,
            has_url_flag=has_url_flag,
        )
        verdict = self._classify_verdict(risk_score)
        confidence = self._compute_confidence(
            risk_score=risk_score,
            verdict=verdict,
            similarity_score=search_res.similarity_score,
            lexical_score=lexical_res.lexical_score,
            max_scam_sim=search_res.max_scam_similarity,
            max_safe_sim=search_res.max_safe_similarity,
        )
        scam_category = self._determine_category(
            verdict=verdict,
            semantic_votes=search_res.scam_category_votes,
            lexical_votes=lexical_res.category_votes,
        )

        # 4. Model-based token attribution (batched leave-one-out via transformer)
        token_attributions = (
            self.vector_engine.compute_token_attributions(
                cleaned_text,
                search_res,
                max_tokens=self.settings.MAX_ATTRIBUTION_TOKENS,
            )
            if self.settings.ENABLE_TOKEN_ATTRIBUTION
            else []
        )

        top_scam_neighbor = next((m for m in search_res.similar_messages if m.label == "scam"), None)
        scam_reasons, safe_reasons, reasons = self._build_bidirectional_reasons(
            verdict=verdict,
            language=detected_language,
            similarity_score=search_res.similarity_score,
            max_scam_sim=search_res.max_scam_similarity,
            max_safe_sim=search_res.max_safe_similarity,
            lexical_reasons=lexical_res.reasons,
            matched_categories=lexical_res.matched_categories,
            protective_reasons=lexical_res.protective_reasons,
            token_attributions=token_attributions,
            top_neighbor_category=top_scam_neighbor.category if top_scam_neighbor else None,
        )
        advice = generate_safety_advice(verdict, scam_category, detected_language)

        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2)

        record = AnalysisRecord(
            input_source=input_source,
            original_filename=ocr_result.filename if ocr_result else None,
            raw_text=raw_text,
            cleaned_text=cleaned_text,
            detected_language=detected_language,
            verdict=verdict,
            risk_score=risk_score,
            confidence=confidence,
            scam_category=scam_category,
            similarity_score=search_res.similarity_score,
            lexical_score=lexical_res.lexical_score,
            ocr_confidence=ocr_result.ocr_confidence if ocr_result else None,
            highlighted_spans=[span.model_dump() for span in lexical_res.highlighted_spans],
            token_attributions=[attr.model_dump() for attr in token_attributions],
            reasons=reasons,
            scam_reasons=scam_reasons,
            safe_reasons=safe_reasons,
            similar_messages=[sim.model_dump() for sim in search_res.similar_messages],
            advice=advice,
            processing_time_ms=elapsed_ms,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        ocr_info = (
            OCRInfo(
                extracted_text=ocr_result.extracted_text,
                ocr_confidence=ocr_result.ocr_confidence,
                detected_blocks=ocr_result.detected_blocks,
                image_width=ocr_result.image_width,
                image_height=ocr_result.image_height,
                filename=ocr_result.filename,
            )
            if ocr_result
            else None
        )

        return AnalysisResponse(
            id=record.id,
            input_source=input_source,
            original_filename=record.original_filename,
            raw_text=record.raw_text,
            cleaned_text=record.cleaned_text,
            detected_language=record.detected_language,
            verdict=verdict,
            risk_score=record.risk_score,
            confidence=record.confidence,
            scam_category=record.scam_category,
            breakdown=ScoreBreakdown(
                similarity_score=search_res.similarity_score,
                lexical_score=lexical_res.lexical_score,
                max_scam_similarity=search_res.max_scam_similarity,
                max_safe_similarity=search_res.max_safe_similarity,
                embedding_model=self.settings.EMBEDDING_MODEL,
            ),
            ocr_info=ocr_info,
            highlighted_spans=lexical_res.highlighted_spans,
            token_attributions=token_attributions,
            reasons=reasons,
            scam_reasons=scam_reasons,
            safe_reasons=safe_reasons,
            similar_messages=search_res.similar_messages,
            advice=advice,
            processing_time_ms=record.processing_time_ms,
            created_at=record.created_at,
        )

    def analyze_image(
        self,
        db: Session,
        file_bytes: bytes,
        filename: str,
        content_type: Optional[str],
        top_k: int = 5,
    ) -> AnalysisResponse:
        """Extract text via EasyOCR and feed into the exact same detection pipeline."""
        ocr_result = self.ocr_service.extract_text(
            file_bytes=file_bytes,
            filename=filename,
            content_type=content_type,
        )
        return self.analyze_text(
            db=db,
            raw_text=ocr_result.extracted_text,
            top_k=top_k,
            input_source="image",
            ocr_result=ocr_result,
        )
