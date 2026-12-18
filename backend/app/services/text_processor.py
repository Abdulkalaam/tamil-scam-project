import re
import unicodedata
from typing import List, Tuple

TAMIL_CHAR_RE = re.compile(r"[\u0B80-\u0BFF]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]{2,}")
URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
ZERO_WIDTH_RE = re.compile(r"[\u200B-\u200D\uFEFF]")
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
WHITESPACE_RE = re.compile(r"\s+")

TANGLISH_MARKERS = {
    "ungal",
    "unga",
    "udane",
    "aagum",
    "aagiruku",
    "aayiduchu",
    "aaga",
    "pannunga",
    "pannala",
    "pannathinga",
    "pannina",
    "panna",
    "panni",
    "panniyachu",
    "sollunga",
    "anuppunga",
    "anuppa",
    "anuppura",
    "anuppina",
    "iruku",
    "irukka",
    "irunga",
    "irunthu",
    "irunthe",
    "kidaikum",
    "kidaichiruku",
    "kidaika",
    "kattunga",
    "panam",
    "vangi",
    "parisu",
    "kadaisi",
    "vaippu",
    "innaiku",
    "naalaiku",
    "kaalaila",
    "ippo",
    "illa",
    "illama",
    "matrum",
    "moolama",
    "vazhiya",
    "kitta",
    "kittayum",
    "nerathukulla",
    "thogai",
    "urimai",
    "kadan",
    "vandhiruku",
    "vandhucha",
    "varum",
    "varra",
    "varama",
    "machan",
    "nandri",
    "maasam",
    "thadai",
    "podhum",
    "podunga",
    "poguthu",
    "matha",
    "thirumba",
    "enga",
    "intha",
    "athu",
    "itha",
    "yaar",
    "ethuvum",
    "thevai",
    "veetla",
    "vaangikonga",
    "vachukonga",
    "peru",
    "pona",
    "la",
    "ku",
    "na",
}


def clean_sms_text(raw_text: str) -> str:
    """Normalize Unicode (NFC), strip zero-width/control chars, and collapse whitespace."""
    normalized = unicodedata.normalize("NFC", raw_text)
    normalized = ZERO_WIDTH_RE.sub("", normalized)
    normalized = CONTROL_CHAR_RE.sub(" ", normalized)
    cleaned = WHITESPACE_RE.sub(" ", normalized).strip()
    return cleaned


def detect_language(text: str) -> str:
    """Classify SMS script/language into Tamil, English, Tanglish, or Mixed (Tamil + English)."""
    tamil_chars = len(TAMIL_CHAR_RE.findall(text))
    # Strip URLs before counting Latin words so domain names don't skew script detection
    text_no_urls = URL_RE.sub(" ", text)
    latin_words = [w.lower() for w in LATIN_WORD_RE.findall(text_no_urls)]
    latin_chars = sum(len(w) for w in latin_words)

    if tamil_chars >= 6:
        # Most Tamil financial SMS naturally include acronyms like SBI, OTP, KYC, UPI
        non_acronym_latin = [w for w in latin_words if len(w) > 4 or w not in {"sbi", "hdfc", "icici", "otp", "kyc", "upi", "pin", "cvv", "tneb", "pan", "atm", "emi", "pnr", "fd"}]
        if len(non_acronym_latin) >= 6 and latin_chars > tamil_chars * 1.2:
            return "Mixed (Tamil + English)"
        return "Tamil"

    if tamil_chars > 0:
        return "Mixed (Tamil + English)"

    tanglish_hits = sum(1 for w in latin_words if w in TANGLISH_MARKERS)
    if tanglish_hits >= 2 or (latin_words and tanglish_hits / len(latin_words) >= 0.12):
        return "Tanglish"

    return "English"


def tokenize_for_attribution(text: str, max_tokens: int = 28) -> List[Tuple[str, int, int]]:
    """
    Split text into non-whitespace tokens with character offsets, prioritizing
    diverse meaningful words up to `max_tokens` for fast perturbation attribution.
    """
    tokens: List[Tuple[str, int, int]] = []
    for match in re.finditer(r"\S+", text):
        token = match.group(0)
        # Skip single-character punctuation
        if len(token.strip(".,!?:;\"'()[]{}")) == 0:
            continue
        tokens.append((token, match.start(), match.end()))

    if len(tokens) <= max_tokens:
        return tokens

    # Keep longest / highest-signal tokens in original order
    indexed = list(enumerate(tokens))
    scored = sorted(
        indexed,
        key=lambda item: (
            1 if ("http" in item[1][0].lower() or "@" in item[1][0]) else 0,
            len(item[1][0]),
        ),
        reverse=True,
    )
    keep_indices = sorted(idx for idx, _ in scored[:max_tokens])
    return [tokens[i] for i in keep_indices]
