from app.services.lexical_analyzer import analyze_lexical_evidence
from app.services.text_processor import clean_sms_text, detect_language, tokenize_for_attribution


def test_clean_sms_text_normalizes_and_strips_zero_width():
    raw = "  URGENT:\u200b  Your SBI   account\n\tis blocked!  "
    cleaned = clean_sms_text(raw)
    assert cleaned == "URGENT: Your SBI account is blocked!"


def test_detect_language_tamil_english_tanglish():
    assert detect_language("உங்கள் SBI கணக்கு முடக்கப்படும் உடனடியாக சரிபார்க்கவும்") == "Tamil"
    assert detect_language("Unga SBI account innaiku night block aagum udane update pannunga") == "Tanglish"
    assert detect_language("Your HDFC account has been credited with Rs. 5,000.00 today.") == "English"


def test_lexical_analyzer_flags_scam_indicators():
    scam = (
        "URGENT: Ungal SBI KYC update pannala na block aagum. "
        "Udane https://bit.ly/sbi-kyc-99 click panni OTP and ATM PIN podunga."
    )
    res = analyze_lexical_evidence(scam)
    categories = {span.category for span in res.highlighted_spans}
    assert "url" in categories
    assert "urgency" in categories
    assert "otp_credential" in categories
    assert res.lexical_score >= 60.0
    assert len(res.reasons) >= 3


def test_lexical_analyzer_respects_legitimate_otp_warning():
    safe_en = "482910 is your OTP for HDFC login. Do NOT share this OTP with anyone including bank officials."
    res_en = analyze_lexical_evidence(safe_en)
    assert res_en.protective_hits >= 1
    assert len(res_en.protective_reasons) >= 1
    assert res_en.lexical_score == 0.0

    safe_ta = "உங்கள் OTP எண் 619284. தயவுசெய்து இந்த OTP எண்ணை யாருடனும் பகிர வேண்டாம்."
    res_ta = analyze_lexical_evidence(safe_ta)
    assert res_ta.protective_hits >= 1
    assert len(res_ta.protective_reasons) >= 1
    assert res_ta.lexical_score == 0.0


def test_tokenize_for_attribution_limits_and_preserves_order():
    text = " ".join(f"word{i}" for i in range(40))
    tokens = tokenize_for_attribution(text, max_tokens=15)
    assert len(tokens) == 15
    starts = [t[1] for t in tokens]
    assert starts == sorted(starts)
