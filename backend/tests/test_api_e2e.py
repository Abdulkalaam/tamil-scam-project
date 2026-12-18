import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.core.config import Settings
from app.main import create_app


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("scam_test_db")
    db_file = tmp_dir / "test_scam.db"
    backend_dir = Path(__file__).resolve().parents[1]

    test_settings = Settings(
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        FAISS_INDEX_DIR=str(backend_dir / "data" / "faiss_index"),
        DATASET_PATH=str(backend_dir / "data" / "sms_dataset.json"),
        RATE_LIMIT_REQUESTS=100,
        RATE_LIMIT_WINDOW_SECONDS=60,
        MAX_IMAGE_SIZE_BYTES=5 * 1024 * 1024,
    )

    app = create_app(custom_settings=test_settings)
    with TestClient(app) as test_client:
        yield test_client


def _make_sms_screenshot_png(lines: list[str]) -> bytes:
    img = Image.new("RGB", (920, 320), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
    y = 40
    for line in lines:
        draw.text((40, y), line, fill=(15, 23, 42), font=font)
        y += 54
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_health_and_security_headers(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["model_loaded"] is True
    assert data["faiss_index_size"] >= 90
    assert data["database_connected"] is True
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in res.headers


def test_analyze_text_tamil_tanglish_english_scam_and_safe(client: TestClient):
    # 1. Tamil scam
    ta_scam = client.post(
        "/api/v1/analyze/text",
        json={
            "text": "அவசர அறிவிப்பு: உங்கள் SBI வங்கி கணக்கு KYC முடிக்காததால் இன்று இரவு முடக்கப்படும். உடனே http://sbi-kyc-tn.xyz லிங்கில் PAN மற்றும் OTP உள்ளிடவும்."
        },
    )
    assert ta_scam.status_code == 200
    d_ta = ta_scam.json()
    assert d_ta["verdict"] == "Scam"
    assert d_ta["risk_score"] >= 60.0
    assert d_ta["detected_language"] == "Tamil"
    assert len(d_ta["highlighted_spans"]) >= 2
    assert len(d_ta["token_attributions"]) >= 3
    assert len(d_ta["scam_reasons"]) >= 2
    assert len(d_ta["safe_reasons"]) >= 1
    assert len(d_ta["similar_messages"]) == 5
    assert len(d_ta["advice"]) >= 2

    # 2. Tanglish scam
    tg_scam = client.post(
        "/api/v1/analyze/text",
        json={
            "text": "TNEB Alert: Pona maasam EB bill kattathala innaiku night 9 PM ku current cut aagum. Udane https://bit.ly/tneb-quick pay pannunga."
        },
    )
    assert tg_scam.status_code == 200
    d_tg = tg_scam.json()
    assert d_tg["verdict"] == "Scam"
    assert d_tg["detected_language"] == "Tanglish"

    # 3. Safe legitimate English bank alert
    en_safe = client.post(
        "/api/v1/analyze/text",
        json={
            "text": "482910 is your OTP for HDFC Bank NetBanking login. Valid for 5 minutes. Do NOT share this OTP with anyone including bank officials."
        },
    )
    assert en_safe.status_code == 200
    d_safe = en_safe.json()
    assert d_safe["verdict"] == "Safe"
    assert d_safe["risk_score"] < 34.0
    assert len(d_safe["scam_reasons"]) >= 1
    assert len(d_safe["safe_reasons"]) >= 3


def test_analyze_text_validation(client: TestClient):
    bad = client.post("/api/v1/analyze/text", json={"text": "  "})
    assert bad.status_code == 422


def test_analyze_image_ocr_pipeline_and_validation(client: TestClient):
    # Valid PNG screenshot
    png_bytes = _make_sms_screenshot_png(
        [
            "URGENT: Your SBI account is suspended!",
            "Update KYC at http://sbi-kyc-verify.xyz",
            "Share OTP immediately to avoid block.",
        ]
    )
    res = client.post(
        "/api/v1/analyze/image",
        files={"file": ("sms_shot.png", png_bytes, "image/png")},
        data={"top_k": "5"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["input_source"] == "image"
    assert data["ocr_info"] is not None
    assert len(data["ocr_info"]["extracted_text"]) > 10
    assert data["verdict"] in ("Scam", "Suspicious")
    assert data["risk_score"] >= 34.0

    # Invalid extension
    bad_ext = client.post(
        "/api/v1/analyze/image",
        files={"file": ("payload.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Spoofed PNG magic bytes
    spoof = client.post(
        "/api/v1/analyze/image",
        files={"file": ("fake.png", b"not-a-real-png-image", "image/png")},
    )
    assert spoof.status_code == 400


def test_history_search_and_dashboard_stats(client: TestClient):
    hist = client.get("/api/v1/history", params={"verdict": "Scam", "page": 1, "page_size": 10})
    assert hist.status_code == 200
    h_data = hist.json()
    assert h_data["total"] >= 2
    first_id = h_data["items"][0]["id"]

    detail = client.get(f"/api/v1/history/{first_id}")
    assert detail.status_code == 200
    assert detail.json()["id"] == first_id

    stats = client.get("/api/v1/dashboard/stats")
    assert stats.status_code == 200
    s_data = stats.json()
    assert s_data["total_analyzed"] >= 4
    assert s_data["scam_count"] >= 2
    assert s_data["ocr_count"] >= 1
    assert len(s_data["category_breakdown"]) >= 1
    assert len(s_data["trend"]) >= 1

    samples = client.get("/api/v1/samples")
    assert samples.status_code == 200
    assert len(samples.json()) >= 5


def test_rate_limiting_enforced(tmp_path):
    backend_dir = Path(__file__).resolve().parents[1]
    strict_settings = Settings(
        DATABASE_URL=f"sqlite:///{(tmp_path / 'rl.db').as_posix()}",
        FAISS_INDEX_DIR=str(backend_dir / "data" / "faiss_index"),
        DATASET_PATH=str(backend_dir / "data" / "sms_dataset.json"),
        RATE_LIMIT_REQUESTS=3,
        RATE_LIMIT_WINDOW_SECONDS=60,
    )
    app = create_app(custom_settings=strict_settings)
    with TestClient(app) as rl_client:
        for _ in range(3):
            ok = rl_client.get("/api/v1/samples")
            assert ok.status_code == 200
        blocked = rl_client.get("/api/v1/samples")
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
