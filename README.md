# KavalanSMS — Explainable Tamil Financial Scam SMS Detection

An end-to-end, real-AI cybersecurity application that detects fraudulent financial SMS messages in **Tamil script (தமிழ்)**, **English**, and **Tanglish** (Romanized Tamil / code-mixed) from either typed text or uploaded SMS screenshots (`JPG`/`JPEG`/`PNG`) before users become victims.

> 📖 **Detailed Technical & Viva Explanation**: See [PROJECT_EXPLANATION.md](./PROJECT_EXPLANATION.md) for a deep dive into the AI architecture, scoring math, token attribution, OCR pipeline, and security controls.

## Architecture Overview

```
   [Analyze Text] ──────────────────────────┐
                                            ▼
   [Upload Screenshot] -> EasyOCR (ta+en) -> Clean & Normalize -> Language Detection
                                                                        │
                  ┌─────────────────────────────────────────────────────┘
                  ▼
     LaBSE Transformer Embeddings (768-d L2-normalized)
                  │
                  ├──► FAISS IndexFlatIP Top-k Cosine Similarity Search (Scam vs Safe Corpus)
                  ├──► Leave-One-Out Perturbation Token Attribution (Batched LaBSE Pass)
                  └──► Multilingual Lexical & Structural Evidence Analyzer (URLs, OTP, Urgency, UPI)
                  │
                  ▼
     Calibrated Risk Fusion (0–100) + Verdict (Safe / Suspicious / Scam) + Confidence + Advice
                  │
                  ▼
     SQLite / PostgreSQL Persistence ──► Dashboard (Chart.js) & Searchable History
```

## Tech Stack

- **Frontend**: React 18, Vite, Tailwind CSS, Chart.js (`react-chartjs-2`), Lucide Icons, `Noto Sans Tamil` + `Inter` + `JetBrains Mono`
- **Backend**: FastAPI, Pydantic v2, SQLAlchemy (SQLite by default, PostgreSQL-compatible via `DATABASE_URL`)
- **AI / ML**: `sentence-transformers/LaBSE` (cross-lingual Tamil/English/Tanglish embeddings), `faiss-cpu` (`IndexFlatIP` cosine search)
- **OCR**: `easyocr` (`ta`, `en`) with Pillow preprocessing (dark-mode inversion, upscaling, autocontrast)
- **Security**: File extension + MIME + Pillow magic-byte & dimension checks, sliding-window per-IP rate limiting, security headers middleware, strict CORS & validation

## Project Structure

```
tamil-scam-sms-detector/
├── backend/
│   ├── app/
│   │   ├── api/routes.py               # REST endpoints (/analyze/text, /analyze/image, /history, /dashboard/stats)
│   │   ├── core/config.py              # Environment-backed configuration
│   │   ├── core/database.py            # SQLAlchemy engine & session setup
│   │   ├── core/security.py            # Security headers & sliding-window rate limiter
│   │   ├── models/analysis.py          # AnalysisRecord ORM model
│   │   ├── schemas/analysis.py         # Pydantic request/response schemas
│   │   └── services/
│   │       ├── text_processor.py       # Unicode NFC normalization, script/Tanglish detection
│   │       ├── lexical_analyzer.py     # Multilingual URL, OTP, urgency, UPI & protective rules
│   │       ├── vector_engine.py        # LaBSE embeddings, FAISS index, perturbation attribution
│   │       ├── ocr_service.py          # Image validation & EasyOCR Tamil+English extraction
│   │       ├── advice_engine.py        # Category-tailored cybersecurity guidance (1930 / cybercrime.gov.in)
│   │       └── scam_detector.py        # Unified detection & explainability orchestrator
│   ├── data/sms_dataset.json           # 99 curated Tamil, English & Tanglish scam/safe SMS messages
│   ├── tests/                          # Unit & end-to-end API pytest suite
│   ├── .env.example
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── components/
    │   │   ├── AnalyzerPage.jsx        # Dual "Analyze Text" & "Upload Image" workspace
    │   │   ├── ExplainabilityView.jsx  # Gauge, highlighted spans, token attribution, FAISS neighbors
    │   │   ├── DashboardPage.jsx       # KPI cards + Chart.js category/trend/language charts
    │   │   ├── HistoryPage.jsx         # Search, filter, CSV export, pagination & inspection modal
    │   │   ├── Navbar.jsx
    │   │   ├── RiskGauge.jsx
    │   │   └── DetailModal.jsx
    │   ├── services/api.js
    │   └── utils/riskTheme.js
    ├── index.html
    └── package.json
```

## Setup & Running Locally

### Prerequisites
- Python **3.11+**
- Node.js **18+** and npm
- Internet connection on first run to download `sentence-transformers/LaBSE` (~1.8 GB) and EasyOCR `ta`+`en` weights (cached locally afterward).

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

API documentation will be available at `http://127.0.0.1:8000/docs`.

> **PostgreSQL Option**: Update `DATABASE_URL` in `backend/.env` to `postgresql+psycopg2://user:password@localhost:5432/kavalansms`.

### 2. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser (Vite proxies `/api/*` requests to `http://127.0.0.1:8000`).

### 3. Running Automated Tests

```powershell
cd backend
.\.venv\Scripts\pytest -v
```

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Service, FAISS index, DB, and model status |
| `POST` | `/api/v1/analyze/text` | Analyze typed Tamil / English / Tanglish SMS |
| `POST` | `/api/v1/analyze/image` | OCR screenshot (`JPG`/`JPEG`/`PNG`) + unified AI detection |
| `GET` | `/api/v1/dashboard/stats` | KPIs, category & language breakdown, daily trend, recent scans |
| `GET` | `/api/v1/history` | Searchable, filterable, paginated analysis history |
| `GET` | `/api/v1/history/{id}` | Full explainability report for a stored scan |
| `DELETE` | `/api/v1/history/{id}` | Delete a scan record |
| `GET` | `/api/v1/samples` | Curated Tamil, English & Tanglish test messages |
