import io
import logging
import threading
from dataclasses import dataclass
from typing import List, Optional, Tuple

import easyocr
import numpy as np
from fastapi import HTTPException, status
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import Settings

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png"}


@dataclass
class OCRExtractionResult:
    extracted_text: str
    ocr_confidence: float
    detected_blocks: int
    image_width: int
    image_height: int
    filename: str


class OCRService:
    """Validates uploaded SMS screenshots and extracts Tamil + English text via EasyOCR."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._reader: Optional[easyocr.Reader] = None

    @property
    def is_ready(self) -> bool:
        return self._reader is not None

    def initialize(self) -> None:
        """Lazy-load EasyOCR reader for Tamil + English."""
        with self._lock:
            if self._reader is not None:
                return
            # Fix EasyOCR 1.7.x upstream truncation in recognition_models['gen1']['tamil_g1']['characters']
            # where 16 Tamil characters ('வஷஸஹாிீுூெேைொோௌ்') were omitted, causing a 143 vs 127 class mismatch.
            from easyocr.config import recognition_models

            tamil_cfg = recognition_models.get("gen1", {}).get("tamil_g1")
            if tamil_cfg and "வ" not in tamil_cfg["characters"]:
                tamil_cfg["characters"] = tamil_cfg["characters"] + "வஷஸஹாிீுூெேைொோௌ்"

            logger.info("Initializing EasyOCR reader for languages=%s", self.settings.ocr_language_list)
            self._reader = easyocr.Reader(
                self.settings.ocr_language_list,
                gpu=self.settings.OCR_GPU,
                verbose=False,
            )
            logger.info("EasyOCR reader initialized.")

    def validate_and_load_image(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: Optional[str],
    ) -> Tuple[Image.Image, str]:
        """Validate extension, MIME type, file size, magic bytes, and dimensions."""
        safe_name = (filename or "upload.png").strip()
        lower_name = safe_name.lower()
        if not any(lower_name.endswith(ext) for ext in ALLOWED_EXTENSIONS):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file extension. Only JPG, JPEG, and PNG screenshots are allowed.",
            )

        if content_type and content_type.lower() not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported MIME type '{content_type}'. Allowed: image/jpeg, image/png.",
            )

        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded image file is empty.",
            )

        if len(file_bytes) > self.settings.MAX_IMAGE_SIZE_BYTES:
            max_mb = self.settings.MAX_IMAGE_SIZE_BYTES / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Image exceeds maximum allowed size of {max_mb:.1f} MB.",
            )

        try:
            with Image.open(io.BytesIO(file_bytes)) as probe:
                probe.verify()
            image = Image.open(io.BytesIO(file_bytes))
            image.load()
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted image file.",
            ) from exc

        if image.format not in {"JPEG", "PNG"}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Image content does not match allowed JPEG or PNG formats.",
            )

        width, height = image.size
        if width <= 0 or height <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Image has invalid dimensions.",
            )
        if width > self.settings.MAX_IMAGE_DIMENSION or height > self.settings.MAX_IMAGE_DIMENSION:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image dimensions ({width}x{height}) exceed {self.settings.MAX_IMAGE_DIMENSION}px limit.",
            )

        return image.convert("RGB"), safe_name

    def _preprocess_for_ocr(self, image: Image.Image) -> np.ndarray:
        """Normalize dark-mode screenshots, upscale small images, and enhance contrast."""
        rgb = image
        width, height = rgb.size
        if width < 900:
            scale = min(2.0, 900.0 / max(1, width))
            rgb = rgb.resize((int(width * scale), int(height * scale)), Image.Resampling.LANCZOS)

        gray = ImageOps.grayscale(rgb)
        mean_luma = float(np.mean(np.asarray(gray, dtype=np.float32)))
        # Invert dark-mode SMS screenshots so dark text sits on a bright background
        if mean_luma < 95.0:
            rgb = ImageOps.invert(rgb)

        rgb = ImageOps.autocontrast(rgb, cutoff=1)
        return np.asarray(rgb)

    def extract_text(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: Optional[str],
    ) -> OCRExtractionResult:
        """Validate screenshot and extract Tamil + English SMS text."""
        image, safe_name = self.validate_and_load_image(file_bytes, filename, content_type)
        width, height = image.size

        if not self.is_ready:
            self.initialize()

        assert self._reader is not None
        processed = self._preprocess_for_ocr(image)
        detections = self._reader.readtext(processed, detail=1, paragraph=False)

        if not detections:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No readable Tamil or English text could be detected in this screenshot. Please upload a clearer SMS image.",
            )

        # Sort bounding boxes top-to-bottom, left-to-right
        def sort_key(det: Tuple) -> Tuple[int, int]:
            bbox = det[0]
            top_y = int(min(pt[1] for pt in bbox))
            left_x = int(min(pt[0] for pt in bbox))
            return (top_y // 18, left_x)

        detections.sort(key=sort_key)

        lines: List[str] = []
        confidences: List[float] = []
        for _, text_piece, conf in detections:
            cleaned_piece = str(text_piece).strip()
            if cleaned_piece:
                lines.append(cleaned_piece)
                confidences.append(float(conf))

        joined_text = " ".join(lines).strip()
        if len(joined_text) < 3:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="OCR extracted insufficient text (< 3 characters). Please crop closer to the SMS message.",
            )

        avg_conf = round(sum(confidences) / len(confidences), 4) if confidences else 0.0

        return OCRExtractionResult(
            extracted_text=joined_text,
            ocr_confidence=avg_conf,
            detected_blocks=len(lines),
            image_width=width,
            image_height=height,
            filename=safe_name,
        )
