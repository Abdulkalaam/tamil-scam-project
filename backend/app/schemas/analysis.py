from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


VerdictType = Literal["Safe", "Suspicious", "Scam"]
EvidenceCategory = Literal[
    "url",
    "urgency",
    "otp_credential",
    "payment_upi",
    "kyc_impersonation",
    "reward_bait",
    "remote_access",
]


class HighlightedSpan(BaseModel):
    text: str
    start: int
    end: int
    category: EvidenceCategory
    weight: float
    explanation: str


class TokenAttribution(BaseModel):
    token: str
    score: float = Field(..., description="Signed attribution in [-1, 1]; positive pushes toward Scam")
    direction: Literal["scam", "safe", "neutral"]


class SimilarMessage(BaseModel):
    id: str
    text: str
    label: Literal["scam", "safe"]
    category: str
    language: str
    similarity: float = Field(..., ge=0.0, le=1.0)


class ScoreBreakdown(BaseModel):
    similarity_score: float = Field(..., ge=0.0, le=100.0)
    lexical_score: float = Field(..., ge=0.0, le=100.0)
    max_scam_similarity: float = Field(..., ge=0.0, le=1.0)
    max_safe_similarity: float = Field(..., ge=0.0, le=1.0)
    embedding_model: str


class AnalyzeTextRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=3000, description="SMS text in Tamil, English, or Tanglish")
    top_k: int = Field(default=5, ge=1, le=15)

    @field_validator("text")
    @classmethod
    def validate_non_whitespace(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 3:
            raise ValueError("SMS text must contain at least 3 non-whitespace characters.")
        return stripped


class OCRInfo(BaseModel):
    extracted_text: str
    ocr_confidence: float = Field(..., ge=0.0, le=1.0)
    detected_blocks: int
    image_width: int
    image_height: int
    filename: str


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    input_source: Literal["text", "image"]
    original_filename: Optional[str] = None
    raw_text: str
    cleaned_text: str
    detected_language: str

    verdict: VerdictType
    risk_score: float = Field(..., ge=0.0, le=100.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    scam_category: str

    breakdown: ScoreBreakdown
    ocr_info: Optional[OCRInfo] = None

    highlighted_spans: List[HighlightedSpan]
    token_attributions: List[TokenAttribution]
    reasons: List[str]
    scam_reasons: List[str] = Field(default_factory=list)
    safe_reasons: List[str] = Field(default_factory=list)
    similar_messages: List[SimilarMessage]
    advice: List[str]

    processing_time_ms: float
    created_at: datetime


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    input_source: Literal["text", "image"]
    original_filename: Optional[str] = None
    cleaned_text: str
    detected_language: str
    verdict: VerdictType
    risk_score: float
    confidence: float
    scam_category: str
    similarity_score: float
    lexical_score: float
    ocr_confidence: Optional[float] = None
    processing_time_ms: float
    created_at: datetime


class HistoryListResponse(BaseModel):
    items: List[HistoryItem]
    total: int
    page: int
    page_size: int


class CategoryStat(BaseModel):
    category: str
    count: int


class TrendPoint(BaseModel):
    date: str
    scam: int
    suspicious: int
    safe: int
    total: int


class LanguageStat(BaseModel):
    language: str
    count: int


class DashboardStatsResponse(BaseModel):
    total_analyzed: int
    scam_count: int
    suspicious_count: int
    safe_count: int
    ocr_count: int
    average_risk_score: float
    category_breakdown: List[CategoryStat]
    language_breakdown: List[LanguageStat]
    trend: List[TrendPoint]
    recent_analyses: List[HistoryItem]


class SampleItem(BaseModel):
    id: str
    text: str
    label: str
    category: str
    language: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    embedding_model: str
    faiss_index_size: int
    ocr_ready: bool
    database_connected: bool
