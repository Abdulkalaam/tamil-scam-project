# Project Explanation — Explainable Tamil Financial Scam SMS Detection

This document explains **why** the system is built this way, **how** each AI/ML and software component works under the hood, and **how** the explainability outputs are computed and presented.

---

## 1. Problem & Motivation

Financial SMS fraud in Tamil Nadu and across multilingual Indian user bases rarely arrives in clean textbook English alone. Attackers write messages in:
- **Tamil script** (e.g., `உங்கள் SBI வங்கி கணக்கு முடக்கப்படும்...`)
- **Tanglish** (Romanized Tamil mixed with English banking terms, e.g., `Unga account block aagum, udane KYC update pannunga...`)
- **English** (e.g., fake `TNEB`, `Parivahan`, `SBI YONO`, `AnyDesk`, or `UPI collect` lures)

Furthermore, victims frequently receive fraudulent SMS messages as **WhatsApp-forwarded screenshots** rather than copy-pasted text. Relying on simple keyword blacklists fails on Tanglish spelling variations and paraphrased Tamil fraud, while black-box classifiers fail to explain *why* a message is dangerous.

**KavalanSMS** solves both problems by combining **cross-lingual Transformer embeddings (`LaBSE`)**, **FAISS vector similarity search**, **multilingual lexical/structural forensics**, **model-based token attribution**, and **EasyOCR (`ta` + `en`)** into a single consistent pipeline.

---

## 2. Unified Dual-Input Pipeline (Text & Image Consistency)

Both user flows converge into the exact same detection engine (`ScamDetectionPipeline.analyze_text` in `backend/app/services/scam_detector.py`):

1. **Analyze Text (`POST /api/v1/analyze/text`)**:
   - Validates non-empty input (`3–3000` characters via `AnalyzeTextRequest`).
   - Sends raw text straight into `analyze_text(...)`.
2. **Upload Image (`POST /api/v1/analyze/image`)**:
   - Validates file extension (`.jpg`, `.jpeg`, `.png`), MIME type, size (`<= 5 MB`), Pillow image integrity (`verify()` + `load()`), format, and dimensions (`<= 4096px`).
   - Preprocesses the screenshot in `OCRService._preprocess_for_ocr` (`backend/app/services/ocr_service.py`): upscales narrow screenshots (`width < 900px`), automatically inverts dark-mode SMS screenshots (`mean_luma < 95.0`) so dark text sits on a bright canvas, and applies `autocontrast`.
   - Extracts Tamil + English text using `EasyOCR` (`OCR_LANGUAGES=ta,en`), sorts detected text boxes top-to-bottom / left-to-right, computes average OCR confidence, and passes the extracted text directly into `ScamDetectionPipeline.analyze_text(...)`.

Because OCR output feeds the exact same function as typed text, screenshots and typed messages receive identical scoring, highlighting, token attribution, and persistence.

---

## 3. Step-by-Step AI & Explainability Pipeline

### Step 1: Text Cleaning & Language Detection (`backend/app/services/text_processor.py`)
- **`clean_sms_text`**: Applies Unicode `NFC` normalization (critical so Tamil vowel-consonant ligatures match consistently), strips zero-width (`\u200B-\u200D`, `\uFEFF`) and control characters, and collapses whitespace.
- **`detect_language`**: Counts Tamil Unicode block characters (`\u0B80-\u0BFF`), ignores URL domains, and checks Romanized Tamil vocabulary markers (`TANGLISH_MARKERS` such as `unga`, `udane`, `aagum`, `pannunga`, `panam`, `kattunga`) to classify each SMS into `Tamil`, `English`, `Tanglish`, or `Mixed (Tamil + English)`.

### Step 2: Multilingual Transformer Embeddings + FAISS Search (`backend/app/services/vector_engine.py`)
- **Embedding Model**: `sentence-transformers/LaBSE` (Language-agnostic BERT Sentence Embedding) encodes Tamil, English, and Tanglish into a shared **768-dimensional L2-normalized** semantic vector space.
- **Vector Index (`faiss.IndexFlatIP`)**: At startup, `VectorSearchEngine` encodes all **99 labelled messages** from `backend/data/sms_dataset.json` (spanning 7 scam categories plus legitimate bank, utility, telecom, and OTP-warning messages across Tamil, English, and Tanglish), builds a `faiss.IndexFlatIP` index, and caches it on disk (`backend/data/faiss_index/sms.faiss`) with a SHA-256 dataset+model signature.
- **Cosine Similarity & Weighted Scoring**:
  - Since vectors are L2-normalized, inner product equals cosine similarity in `[0, 1]`.
  - Top-$k$ neighbors are retrieved (`default k = 5`), and each neighbor contributes weight $w_i = \text{sim}_i^2$ to either `scam_weights` or `safe_weights`.
  - The raw scam ratio $\frac{\text{scam\_weights}}{\text{scam\_weights} + \text{safe\_weights}}$ is scaled by semantic match strength and peak margin ($\text{max\_scam\_sim} - \text{max\_safe\_sim}$) to produce a `similarity_score` in `0–100`.

### Step 3: Lexical & Structural Evidence (`backend/app/services/lexical_analyzer.py`)
While embeddings capture meaning across languages, high-risk technical artifacts (such as raw IP URLs, URL shorteners, or UPI collect handles) provide concrete, highlightable proof:
- **7 Evidence Categories**:
  1. `url`: Shorteners (`bit.ly`, `tinyurl.com`, `rb.gy`, `t.me`), risky TLDs (`.xyz`, `.top`, `.click`, `.tk`, `.shop`, `.info`), raw IP links, unencrypted `http://`, and general `https://`.
  2. `remote_access`: `AnyDesk`, `TeamViewer`, `QuickSupport`, `9-digit code` / `9 இலக்க குறியீடு`.
  3. `otp_credential`: Requests to share/enter `OTP`, `ATM PIN`, `UPI PIN`, `MPIN`, `CVV`, or `NetBanking password` in English, Tamil, or Tanglish.
  4. `urgency`: Threats and countdowns (`urgent`, `within 2 hours`, `blocked`, `udane`, `innaiku night`, `உடனடியாக`, `முடக்கப்படும்`, `துண்டிக்கப்படும்`).
  5. `payment_upi`: UPI VPAs (`@ybl`, `@okaxis`, `@okicici`, etc.), `processing fee`, `collect request`, `gpay pannunga`, `செயலாக்க கட்டணம்`.
  6. `kyc_impersonation`: `e-KYC`, `PAN`, `Aadhaar seeding`, `TNEB`, `Parivahan`, `PM Kisan`, `ரேஷன் கார்டு`, `உரிமைத் தொகை`.
  7. `reward_bait`: `lucky draw`, `won Rs.`, `0% interest`, `without CIBIL`, `work from home`, `பரிசு வென்றுள்ளீர்கள்`, `பகுதி நேர வேலை`.
- **False-Positive Guard (`PROTECTIVE_PATTERNS`)**: Legitimate bank OTP messages say *"Do NOT share this OTP"* or *"யாருடனும் பகிர வேண்டாம்"*. The analyzer detects protective phrases and skips flagging negative-context OTP warnings, preventing genuine bank alerts from being misclassified as scams.
- **Multi-Signal Synergy**: Each category's contribution is capped (`34.0`), and co-occurrence of multiple distinct indicator categories adds a synergy bonus (`+8.0` per additional category).

### Step 4: Risk Score Fusion, Verdict & Category (`backend/app/services/scam_detector.py`)
- **Hybrid Fusion**:
  $$\text{risk\_score} = 0.60 \times \text{similarity\_score} + 0.40 \times \text{lexical\_score}$$
  with calibration guardrails for high-confidence semantic+lexical scam matches (`>= 72.0`), multi-indicator lexical traps (`>= 68.0`), and verified protective legitimate messages (`<= 28.0`).
- **Thresholds**:
  - `risk_score >= 60.0` → **Scam**
  - `34.0 <= risk_score < 60.0` → **Suspicious**
  - `risk_score < 34.0` → **Safe**
- **Scam Category & Confidence**: Combines FAISS neighbor category votes with lexical category votes to assign specific categories (e.g., *KYC / Account Suspension*, *OTP / Credential Phishing*, *UPI / Payment Fraud*, *Utility / Govt Impersonation*, *Fake Loan / Credit Offer*, *Lottery / Prize Scam*, *Job / Task Scam*) and a calibrated confidence in `[0.50, 0.99]`.

### Step 5: Model-Based Token Attribution (`VectorSearchEngine.compute_token_attributions`)
To make the **Transformer itself** explainable (beyond regex highlights), the engine runs **batched leave-one-out occlusion**:
- Up to `MAX_ATTRIBUTION_TOKENS` (`28`) tokens are individually masked/removed to create perturbed versions of the SMS.
- All perturbed strings are encoded in a single batched `LaBSE` forward pass.
- For each token $t$, the shift in semantic margin between retrieved scam neighbors and safe neighbors is measured:
  $$\Delta_t = \text{margin}(x) - \text{margin}(x \setminus \{t\})$$
- Positive scores (`+0.12` to `+1.00`) identify words that push the Transformer embedding **toward Scam**; negative scores (`-1.00` to `-0.12`) identify words that push it **toward Safe**.

### Step 6: Bidirectional Explainability ("Why Scam" vs "Why Not Scam") & Actionable Advice (`scam_detector.py` + `advice_engine.py`)
Every response explicitly explains **both sides** of the decision so users understand what pushed the score up and what kept it down:
- **Why It Is a Scam (`scam_reasons`)**: Summarizes FAISS scam-neighbor cosine similarity, matched lexical red flags (URLs, OTP/PIN theft, urgency, remote-access apps, UPI/fee lures), and the top scam-driving tokens from LaBSE occlusion. When no threat signals exist, it explicitly confirms none were found.
- **Why It Is Not a Scam (`safe_reasons`)**: Summarizes semantic alignment with verified legitimate Tamil/English/Tanglish SMS alerts, explicit anti-phishing disclaimers (`PROTECTIVE_PATTERNS`), masked account/transaction reference formatting (`XX1234`, `Avl Bal`), the specific attack vectors absent from the SMS, and safe-leaning tokens from LaBSE occlusion.
- **Actionable Advice (`advice_engine.py`)**: Generates tailored cybersecurity guidance based on `verdict`, `scam_category`, and `detected_language` — including reminders about UPI PIN debit rules, avoiding remote-desktop apps, verifying via official bank apps/TNEB portals, and reporting scams to **1930** or **https://cybercrime.gov.in**.

---

## 4. Storage, Analytics & Security Architecture

- **Database (`SQLAlchemy`)**: `AnalysisRecord` (`backend/app/models/analysis.py`) persists every scan (input source, cleaned text, detected language, verdict, risk score, confidence, category, score breakdown, OCR confidence, highlighted spans, token attributions, reasons, similar messages, advice, latency, timestamp). Works out-of-the-box with **SQLite** and switches to **PostgreSQL** by updating `DATABASE_URL` in `backend/.env`.
- **Dashboard & History APIs**:
  - `GET /api/v1/dashboard/stats` aggregates total scans, verdict counts, OCR scan count, average risk score, category breakdown, language breakdown, 14-day daily trend, and recent analyses.
  - `GET /api/v1/history` supports full-text search, verdict/source/language filters, pagination, record inspection (`GET /api/v1/history/{id}`), and deletion (`DELETE /api/v1/history/{id}`).
- **Security Controls (`backend/app/core/security.py`)**:
  - **Rate Limiting**: Thread-safe sliding-window per-IP limiter (`60` requests / `60s` by default, returning `429` with `Retry-After`).
  - **Security Headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store`, and `Content-Security-Policy`.
  - **Upload Hardening**: Strict extension, MIME, size, and Pillow image decoding checks before OCR runs.

---

## 5. Frontend Design (`frontend/src/`)

- **Cybersecurity Dark Theme** with `Noto Sans Tamil` typography for crisp Tamil script rendering alongside `Inter` and `JetBrains Mono`.
- **`AnalyzerPage.jsx`**: Mode switcher between **Analyze Text** (with curated Tamil/English/Tanglish sample buttons) and **Upload Image** (drag-and-drop with preview and client-side validation).
- **`ExplainabilityView.jsx`**: Displays the SVG `RiskGauge`, OCR extracted text box, FAISS vs. lexical progress bars, inline color-coded suspicious span highlights with hover explanations, Transformer token attribution chips, bulleted detection reasons, actionable advice, and top-$k$ FAISS matches.
- **`DashboardPage.jsx` & `HistoryPage.jsx`**: Interactive `Chart.js` visualizations (Category Doughnut, Daily Verdict Stacked Bar, Language Bar), recent analyses table, searchable/filterable history table, CSV export, and inspection modal (`DetailModal.jsx`).
