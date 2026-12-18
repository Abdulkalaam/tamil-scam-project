from typing import List


def generate_safety_advice(verdict: str, scam_category: str, detected_language: str) -> List[str]:
    """Return actionable, category-specific cybersecurity guidance for users."""
    if verdict == "Safe":
        advice = [
            "This message aligns with legitimate notifications, but always verify sender IDs before acting.",
            "Never share OTPs, ATM PINs, or CVV numbers with anyone—even if a caller claims to be from your bank.",
        ]
        if "Tamil" in detected_language or detected_language == "Tanglish":
            advice.append(
                "வங்கி அதிகாரிகள் ஒருபோதும் OTP அல்லது PIN எண்ணை கேட்க மாட்டார்கள் — official bank app-ல் மட்டுமே சரிபார்க்கவும்."
            )
        return advice

    advice: List[str] = [
        "Do NOT click any links, call unknown mobile numbers, or reply to this SMS.",
    ]

    category_advice_map = {
        "KYC / Account Suspension": [
            "Open your official bank app (e.g., YONO SBI, HDFC MobileBanking) or visit your branch directly to check KYC status.",
            "Banks never suspend accounts via unverified shortened links or SMS threats.",
        ],
        "OTP / Credential Phishing": [
            "Never share your 6-digit OTP, ATM PIN, CVV, or NetBanking password with anyone.",
            "Do NOT install remote screen-sharing apps like AnyDesk, TeamViewer, or QuickSupport on request.",
        ],
        "UPI / Payment Fraud": [
            "Remember: Entering your UPI PIN always DEBITS money—you never need a UPI PIN to receive cashback or refunds.",
            "Decline and report any unknown UPI collect requests inside Google Pay, PhonePe, or Paytm.",
        ],
        "Utility / Govt Impersonation": [
            "Verify electricity bills only on the official TANGEDCO / TNEB portal or app—power is never disconnected via personal mobile SMS.",
            "Check government scheme eligibility exclusively on official .gov.in / tn.gov.in portals.",
        ],
        "Lottery / Prize Scam": [
            "Ignore unexpected prize or lucky-draw claims; legitimate rewards never require upfront GST, tax, or processing fees.",
        ],
        "Fake Loan / Credit Offer": [
            "Avoid instant loan offers demanding advance registration or processing charges before disbursement.",
            "Apply for loans only through RBI-registered banks or verified NBFC apps.",
        ],
        "Job / Task Scam": [
            "Legitimate employers never ask you to pay a security deposit or Telegram task fee to earn daily wages.",
        ],
    }

    advice.extend(
        category_advice_map.get(
            scam_category,
            [
                "Verify the alert independently using the official customer care number printed on the back of your bank card.",
            ],
        )
    )

    if verdict == "Scam":
        advice.append(
            "Report this scam SMS immediately to the National Cyber Crime Helpline 1930 or at https://cybercrime.gov.in (and block the sender)."
        )
    else:
        advice.append(
            "Treat this message with caution. Cross-check via official channels or call 1930 if you already clicked a link."
        )

    return advice
