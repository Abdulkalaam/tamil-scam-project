import re
from dataclasses import dataclass, field
from typing import Dict, List, Pattern, Set, Tuple

from app.schemas.analysis import EvidenceCategory, HighlightedSpan


@dataclass(frozen=True)
class LexicalRule:
    pattern: Pattern[str]
    category: EvidenceCategory
    weight: float
    explanation: str


@dataclass(frozen=True)
class ProtectiveRule:
    pattern: Pattern[str]
    explanation: str


@dataclass
class LexicalAnalysisResult:
    lexical_score: float
    highlighted_spans: List[HighlightedSpan]
    reasons: List[str]
    category_votes: Dict[str, float]
    protective_hits: int
    protective_reasons: List[str] = field(default_factory=list)
    matched_categories: Set[str] = field(default_factory=set)


# High-signal URL rules
URL_RULES: List[LexicalRule] = [
    LexicalRule(
        pattern=re.compile(
            r"(?:https?://|www\.)?(?:bit\.ly|tinyurl\.com|rb\.gy|t\.co|cutt\.ly|is\.gd|shorturl\.at|t\.me)/\S+",
            re.IGNORECASE,
        ),
        category="url",
        weight=26.0,
        explanation="Shortened or messaging redirect URL masking the true destination.",
    ),
    LexicalRule(
        pattern=re.compile(
            r"https?://[^\s/]*\.(?:xyz|top|click|tk|ml|ga|cf|gq|shop|info|buzz|live)(?:/\S*)?",
            re.IGNORECASE,
        ),
        category="url",
        weight=26.0,
        explanation="Suspicious domain extension frequently abused in phishing campaigns.",
    ),
    LexicalRule(
        pattern=re.compile(
            r"https?://\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?(?:/\S*)?",
            re.IGNORECASE,
        ),
        category="url",
        weight=28.0,
        explanation="Raw IP address URL instead of an official bank or government domain.",
    ),
    LexicalRule(
        pattern=re.compile(
            r"http://[^\s]+",
            re.IGNORECASE,
        ),
        category="url",
        weight=18.0,
        explanation="Unencrypted HTTP link found in a financial alert.",
    ),
    LexicalRule(
        pattern=re.compile(
            r"https://[^\s]+",
            re.IGNORECASE,
        ),
        category="url",
        weight=10.0,
        explanation="External clickable link embedded in SMS.",
    ),
]

CONTENT_RULES: List[LexicalRule] = [
    # Remote access apps (very strong scam indicator)
    LexicalRule(
        pattern=re.compile(
            r"\b(?:anydesk|teamviewer|quicksupport|rustdesk|ammyy|screen\s*share)\b|9[\s-]*(?:digit|number)\s*code|9\s*இலக்க\s*குறியீட்",
            re.IGNORECASE,
        ),
        category="remote_access",
        weight=34.0,
        explanation="Requests installation or code sharing for a remote screen-control app.",
    ),
    # OTP / PIN / CVV / Password requests
    LexicalRule(
        pattern=re.compile(
            r"\b(?:share|send|enter|submit|verify|provide|tell|podunga|sollunga|anuppunga|anuppa)\b[^.!\n]{0,45}\b(?:otp|pin|mpin|upi\s*pin|atm\s*pin|cvv|password)\b"
            r"|\b(?:otp|pin|mpin|upi\s*pin|atm\s*pin|cvv|password)\b[^.!\n]{0,35}\b(?:share|send|enter|submit|podunga|sollunga|anuppunga|anuppa|ah)\b"
            r"|(?:otp|ஓடிபி|பின்\s*எண்|பாஸ்வேர்டு)\s*(?:எண்ணை|ஐ)?[^.!\n]{0,30}(?:பகிரவும்|உள்ளிடவும்|தெரிவிக்கவும்|சொல்லவும்|அனுப்பவும்|பதிவு\s*செய்யவும்)",
            re.IGNORECASE,
        ),
        category="otp_credential",
        weight=28.0,
        explanation="Asks the recipient to share or enter an OTP, PIN, CVV, or password.",
    ),
    # Explicit credential terms when paired with links/urgency
    LexicalRule(
        pattern=re.compile(
            r"\b(?:atm\s*pin|upi\s*pin|mpin|cvv|netbanking\s*password)\b|ATM\s*பின்|UPI\s*பின்|நெட்பேங்கிங்\s*பாஸ்வேர்டு",
            re.IGNORECASE,
        ),
        category="otp_credential",
        weight=16.0,
        explanation="References sensitive banking credentials (PIN/CVV/Password).",
    ),
    # Urgency & threat language (English, Tamil, Tanglish)
    LexicalRule(
        pattern=re.compile(
            r"\b(?:urgent|immediately|today|tonight|within\s*\d+\s*hours?|before\s*midnight|blocked|suspended|deactivated|freeze|disconnected|court\s*warrant|penalty|expiring|expire\s*aaguthu|block\s*aagum|suspend\s*aagum|suspend\s*aayiduchu|cut\s*aagum|freeze\s*aagama|udane|ippo|innaiku\s*night|kadaisi\s*vaippu)\b"
            r"|அவசர\s*அறிவிப்பு|உடனடியாக|உடனே|இன்று\s*இரவு|முடக்கப்படும்|தடை\s*செய்யப்படும்|துண்டிக்கப்படும்|நிறுத்தப்படும்|காலாவதியாகிறது|கடைசி\s*வாய்ப்பு|அபராதம்\s*தவிர்க்க|நிறுத்தப்பட்டுள்ளது",
            re.IGNORECASE,
        ),
        category="urgency",
        weight=16.0,
        explanation="Uses artificial urgency, countdowns, or account suspension/disconnection threats.",
    ),
    # Payment / UPI collect / fee demands
    LexicalRule(
        pattern=re.compile(
            r"[a-zA-Z0-9._-]+@(?:ybl|okaxis|okicici|oksbi|okhdfcbank|paytm|ibl|axl)\b"
            r"|\b(?:collect\s*request|processing\s*fee|registration\s*charge|security\s*deposit|gst\s*charge|tax\s*fee|advance\s*rs|gpay\s*pannunga|pay\s*pannunga|kattunga|anuppunga)\b"
            r"|செயலாக்க\s*கட்டணம்|பதிவு\s*கட்டணம்|வரி\s*கட்டணத்தை|கோரிக்கையை\s*ஏற்று|உடனடியாக\s*அனுப்பவும்|செலுத்தவும்",
            re.IGNORECASE,
        ),
        category="payment_upi",
        weight=20.0,
        explanation="Solicits an upfront fee, UPI transfer, or approval of a UPI collect request.",
    ),
    # KYC / Bank / Utility / Govt impersonation
    LexicalRule(
        pattern=re.compile(
            r"\b(?:e-?kyc|kyc\s*(?:expired|pending|incomplete|update)|pan\s*(?:card|update)|aadhaar\s*seeding|tneb|eb\s*bill|parivahan|e-?challan|pm\s*kisan|urimai\s*thogai|ration\s*card)\b"
            r"|மின்சார\s*வாரியம்|மின்\s*இணைப்பு|ரேஷன்\s*கார்டு|உரிமைத்\s*தொகை|கிசான்\s*திட்டம்|KYC\s*(?:முடிக்காததால்|காலாவதியாகிவிட்டது)",
            re.IGNORECASE,
        ),
        category="kyc_impersonation",
        weight=15.0,
        explanation="References KYC, bank verification, utility disconnection, or government scheme lures.",
    ),
    # Lottery / Prize / Fake Loan / Job bait
    LexicalRule(
        pattern=re.compile(
            r"\b(?:congratulations|lucky\s*draw|bumper\s*offer|won\s*rs|prize|lottery|cashback|reward\s*points|without\s*cibil|cibil\s*illama|0%\s*interest|zero\s*interest|work\s*from\s*home|part-?time\s*job|earn\s*rs|parisu|kidaichiruku|win\s*aagiruku|sampathikalam)\b"
            r"|வாழ்த்துக்கள்|பரிசு\s*வென்றுள்ளீர்கள்|வென்றுள்ளீர்கள்|குலுக்கலில்|கேஷ்பேக்|ரிவார்ட்\s*பாயிண்ட்கள்|CIBIL\s*இல்லாமல்|தனிநபர்\s*கடன்|தொழில்\s*கடன்|பகுதி\s*நேர\s*வேலை|சம்பாதிக்கலாம்",
            re.IGNORECASE,
        ),
        category="reward_bait",
        weight=18.0,
        explanation="Promises unexpected prizes, cashback, zero-CIBIL loans, or high daily task income.",
    ),
]

PROTECTIVE_RULES: List[ProtectiveRule] = [
    ProtectiveRule(
        pattern=re.compile(
            r"\b(?:do\s+not|don't|never)\s+share\b[^.!\n]{0,40}\b(?:otp|pin|cvv|password|code)\b",
            re.IGNORECASE,
        ),
        explanation="Explicitly warns recipients NOT to share OTP, PIN, CVV, or password.",
    ),
    ProtectiveRule(
        pattern=re.compile(
            r"\b(?:yaar\s*kittayum|yaaridamum)\s+share\s+pannathinga\b|\botp\s+kekka\s+maattanga\b|\bunknown\s+links\s+click\s+pannathinga\b",
            re.IGNORECASE,
        ),
        explanation="Includes Tanglish anti-fraud disclaimer (bank staff never ask for OTP / avoid unknown links).",
    ),
    ProtectiveRule(
        pattern=re.compile(
            r"யாருடனும்\s*பகிர\s*வேண்டாம்|யாருக்கும்\s*பகிர\s*வேண்டாம்|போனில்\s*கேட்க\s*மாட்டார்கள்",
            re.IGNORECASE,
        ),
        explanation="Includes Tamil security warning instructing users never to share OTP/PIN over phone.",
    ),
    ProtectiveRule(
        pattern=re.compile(
            r"\b(?:official\s+(?:banking\s+)?app|toll\s*free\s*1800|no\s*further\s*action\s*required)\b|நேரில்\s*வந்து\s*பெற்றுக்கொள்ளவும்",
            re.IGNORECASE,
        ),
        explanation="Directs user to official bank app, toll-free 1800 helpline, or physical branch rather than external links.",
    ),
]

LEGIT_TRANSACTION_PATTERNS: List[ProtectiveRule] = [
    ProtectiveRule(
        pattern=re.compile(r"\b(?:a/c|account|card)\s*(?:no\.?\s*)?(?:xx+|x{2,})\d{3,4}\b|கணக்கு\s*XX\d{3,4}", re.IGNORECASE),
        explanation="Uses standard masked account/card format (e.g., XX1234) typical of genuine bank alerts.",
    ),
    ProtectiveRule(
        pattern=re.compile(r"\b(?:avl\.?\s*bal|available\s*balance|receipt\s*no|pnr\s*\d+|upi\s*ref)\b|இருப்புத்?\s*தொகை|ரசீது\s*எண்", re.IGNORECASE),
        explanation="Contains structured balance, receipt, or transaction reference metadata without demanding credentials.",
    ),
]


def _overlaps(start: int, end: int, existing: List[Tuple[int, int]]) -> bool:
    return any(not (end <= s or start >= e) for s, e in existing)


def analyze_lexical_evidence(text: str) -> LexicalAnalysisResult:
    """Detect suspicious keywords, URLs, urgency, OTP requests, and protective cues."""
    spans: List[HighlightedSpan] = []
    occupied: List[Tuple[int, int]] = []
    category_weights: Dict[str, float] = {}
    reasons_seen: Dict[str, str] = {}

    # Check protective / legitimate anti-phishing phrases first
    protective_reasons: List[str] = []
    protective_hits = 0
    for rule in PROTECTIVE_RULES:
        if rule.pattern.search(text):
            protective_hits += 1
            protective_reasons.append(rule.explanation)
    for rule in LEGIT_TRANSACTION_PATTERNS:
        if rule.pattern.search(text):
            protective_reasons.append(rule.explanation)

    # Match URL rules in priority order so shorteners/risky TLDs take precedence over generic https
    for rule in URL_RULES:
        for match in rule.pattern.finditer(text):
            s, e = match.start(), match.end()
            if _overlaps(s, e, occupied):
                continue
            occupied.append((s, e))
            spans.append(
                HighlightedSpan(
                    text=match.group(0),
                    start=s,
                    end=e,
                    category=rule.category,
                    weight=rule.weight,
                    explanation=rule.explanation,
                )
            )
            category_weights[rule.category] = category_weights.get(rule.category, 0.0) + rule.weight
            reasons_seen.setdefault(rule.category, rule.explanation)

    # Match content rules
    for rule in CONTENT_RULES:
        for match in rule.pattern.finditer(text):
            s, e = match.start(), match.end()
            if _overlaps(s, e, occupied):
                continue
            # Avoid flagging "Do NOT share OTP" as an OTP theft request
            window_start = max(0, s - 28)
            context_window = text[window_start:e].lower()
            if rule.category == "otp_credential" and any(
                neg in context_window for neg in ("do not", "don't", "never", "pannathinga", "பகிர வேண்டாம்", "மாட்டார்கள்")
            ):
                continue
            occupied.append((s, e))
            spans.append(
                HighlightedSpan(
                    text=match.group(0),
                    start=s,
                    end=e,
                    category=rule.category,
                    weight=rule.weight,
                    explanation=rule.explanation,
                )
            )
            category_weights[rule.category] = category_weights.get(rule.category, 0.0) + rule.weight
            reasons_seen.setdefault(rule.category, rule.explanation)

    spans.sort(key=lambda sp: sp.start)

    # Cap per-category contribution so repeated synonyms don't artificially hit 100 alone
    capped_sum = sum(min(w, 34.0) for w in category_weights.values())
    # Multi-signal synergy bonus when 2+ distinct scam indicators co-occur
    distinct_categories = len(category_weights)
    synergy_bonus = 8.0 * max(0, distinct_categories - 1) if distinct_categories >= 2 else 0.0

    # Reduce score if genuine protective security guidance is present (and no suspicious URL)
    has_suspicious_url = "url" in category_weights
    protective_penalty = (18.0 * protective_hits) if not has_suspicious_url else (6.0 * protective_hits)

    raw_score = max(0.0, min(100.0, capped_sum + synergy_bonus - protective_penalty))

    # Map lexical evidence categories to high-level scam category votes
    category_votes: Dict[str, float] = {}
    if "remote_access" in category_weights or "otp_credential" in category_weights:
        category_votes["OTP / Credential Phishing"] = category_weights.get("remote_access", 0.0) + category_weights.get("otp_credential", 0.0)
    if "kyc_impersonation" in category_weights:
        lower = text.lower()
        if any(k in lower for k in ("tneb", "eb bill", "challan", "ration", "kisan", "urimai")) or any(
            k in text for k in ("மின்சார", "மின் கட்டணம்", "ரேஷன்", "உரிமைத்", "கிசான்")
        ):
            category_votes["Utility / Govt Impersonation"] = category_weights["kyc_impersonation"] + 6.0
        else:
            category_votes["KYC / Account Suspension"] = category_weights["kyc_impersonation"] + 4.0
    if "payment_upi" in category_weights:
        category_votes["UPI / Payment Fraud"] = category_weights["payment_upi"]
    if "reward_bait" in category_weights:
        lower = text.lower()
        if any(k in lower for k in ("loan", "cibil", "kadan", "credit card limit")) or "கடன்" in text:
            category_votes["Fake Loan / Credit Offer"] = category_weights["reward_bait"] + 5.0
        elif any(k in lower for k in ("job", "telegram", "youtube", "work from home", "earn")) or "வேலை" in text:
            category_votes["Job / Task Scam"] = category_weights["reward_bait"] + 5.0
        else:
            category_votes["Lottery / Prize Scam"] = category_weights["reward_bait"]

    return LexicalAnalysisResult(
        lexical_score=round(raw_score, 2),
        highlighted_spans=spans,
        reasons=list(reasons_seen.values()),
        category_votes=category_votes,
        protective_hits=protective_hits,
        protective_reasons=protective_reasons,
        matched_categories=set(category_weights.keys()),
    )
