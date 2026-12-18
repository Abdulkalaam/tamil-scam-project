import { useEffect, useRef, useState } from "react";
import {
  FileImage,
  Loader2,
  MessageSquareWarning,
  ScanText,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { analyzeImage, analyzeText, getSamples } from "../services/api";
import ExplainabilityView from "./ExplainabilityView";

const MAX_FILE_BYTES = 5 * 1024 * 1024;
const ALLOWED_TYPES = ["image/jpeg", "image/jpg", "image/png"];

export default function AnalyzerPage({ onAnalysisComplete }) {
  const [mode, setMode] = useState("text"); // "text" | "image"
  const [smsText, setSmsText] = useState("");
  const [topK, setTopK] = useState(5);
  const [samples, setSamples] = useState([]);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [dragActive, setDragActive] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const fileInputRef = useRef(null);

  useEffect(() => {
    getSamples()
      .then((data) => setSamples(data || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const validateAndSetFile = (file) => {
    setError("");
    if (!file) return;

    const lower = file.name.toLowerCase();
    const validExt = lower.endsWith(".jpg") || lower.endsWith(".jpeg") || lower.endsWith(".png");
    if (!validExt || (file.type && !ALLOWED_TYPES.includes(file.type.toLowerCase()))) {
      setError("Only JPG, JPEG, or PNG screenshots are supported.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("File exceeds the 5.0 MB limit. Please upload a smaller screenshot.");
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleAnalyzeText = async (e) => {
    e.preventDefault();
    setError("");
    if (smsText.trim().length < 3) {
      setError("Please enter at least 3 characters of SMS text.");
      return;
    }
    setLoading(true);
    try {
      const data = await analyzeText(smsText, topK);
      setResult(data);
      if (onAnalysisComplete) onAnalysisComplete(data);
    } catch (err) {
      setError(err.message || "Failed to analyze SMS text.");
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeImage = async (e) => {
    e.preventDefault();
    setError("");
    if (!selectedFile) {
      setError("Please select or drop a JPG/JPEG/PNG SMS screenshot.");
      return;
    }
    setLoading(true);
    try {
      const data = await analyzeImage(selectedFile, topK);
      setResult(data);
      if (onAnalysisComplete) onAnalysisComplete(data);
    } catch (err) {
      setError(err.message || "Failed to run OCR and scam detection on image.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Input Workspace Card */}
      <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5 sm:p-6 shadow-xl">
        <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-lg font-bold text-white sm:text-xl">
              SMS Fraud & Phishing Inspector
            </h1>
            <p className="text-xs text-slate-400 sm:text-sm">
              Paste a suspicious SMS or upload a screenshot — both run through the exact same LaBSE + FAISS AI pipeline.
            </p>
          </div>

          <div className="flex items-center gap-1 self-start rounded-xl border border-slate-800 bg-[#070B14] p-1">
            <button
              type="button"
              onClick={() => {
                setMode("text");
                setError("");
              }}
              className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all sm:text-sm ${
                mode === "text"
                  ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/40"
                  : "text-slate-400 hover:text-slate-200 border border-transparent"
              }`}
            >
              <ScanText className="h-4 w-4" />
              Analyze Text
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("image");
                setError("");
              }}
              className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-all sm:text-sm ${
                mode === "image"
                  ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/40"
                  : "text-slate-400 hover:text-slate-200 border border-transparent"
              }`}
            >
              <FileImage className="h-4 w-4" />
              Upload Image
            </button>
          </div>
        </div>

        {mode === "text" ? (
          <form onSubmit={handleAnalyzeText} className="space-y-4">
            <div>
              <div className="mb-1.5 flex items-center justify-between text-xs text-slate-400">
                <span>SMS Content (Tamil script / English / Tanglish)</span>
                <span className="font-mono">{smsText.length} / 3000</span>
              </div>
              <textarea
                rows={4}
                maxLength={3000}
                value={smsText}
                onChange={(e) => setSmsText(e.target.value)}
                placeholder="Paste SMS here... e.g., அவசர அறிவிப்பு: உங்கள் SBI வங்கி கணக்கு முடக்கப்படும்... or Ungal KYC update pannunga..."
                className="tamil-text w-full rounded-xl border border-slate-700/80 bg-[#070B14] p-3.5 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-500 focus:outline-none focus:ring-1 focus:ring-cyan-500"
              />
            </div>

            {samples.length > 0 && (
              <div className="space-y-1.5">
                <div className="flex items-center gap-1.5 text-xs font-medium text-slate-400">
                  <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
                  <span>Try curated test messages:</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {samples.map((sample) => (
                    <button
                      key={sample.id}
                      type="button"
                      onClick={() => {
                        setSmsText(sample.text);
                        setError("");
                      }}
                      className={`rounded-lg border px-2.5 py-1 text-xs transition-colors ${
                        sample.label === "scam"
                          ? "border-rose-500/30 bg-rose-500/10 text-rose-300 hover:bg-rose-500/20"
                          : "border-emerald-500/30 bg-emerald-500/10 text-emerald-300 hover:bg-emerald-500/20"
                      }`}
                    >
                      {sample.language} · {sample.category}
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <label htmlFor="topk-text">FAISS Top-k Neighbors:</label>
                <select
                  id="topk-text"
                  value={topK}
                  onChange={(e) => setTopK(Number(e.target.value))}
                  className="rounded-lg border border-slate-700 bg-[#070B14] px-2.5 py-1 text-slate-200 focus:border-cyan-500 focus:outline-none"
                >
                  <option value={3}>3</option>
                  <option value={5}>5</option>
                  <option value={8}>8</option>
                  <option value={10}>10</option>
                </select>
              </div>

              <div className="flex items-center gap-2">
                {smsText && (
                  <button
                    type="button"
                    onClick={() => {
                      setSmsText("");
                      setError("");
                    }}
                    className="rounded-xl border border-slate-700 px-3.5 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800"
                  >
                    Clear
                  </button>
                )}
                <button
                  type="submit"
                  disabled={loading}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-cyan-500/20 transition-all hover:from-cyan-400 hover:to-blue-500 disabled:opacity-60"
                >
                  {loading ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Running LaBSE + FAISS...
                    </>
                  ) : (
                    <>
                      <MessageSquareWarning className="h-4 w-4" />
                      Analyze SMS
                    </>
                  )}
                </button>
              </div>
            </div>
          </form>
        ) : (
          <form onSubmit={handleAnalyzeImage} className="space-y-4">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                if (e.dataTransfer.files?.[0]) {
                  validateAndSetFile(e.dataTransfer.files[0]);
                }
              }}
              onClick={() => fileInputRef.current?.click()}
              className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center transition-colors ${
                dragActive
                  ? "border-cyan-400 bg-cyan-500/10"
                  : "border-slate-700 bg-[#070B14] hover:border-slate-500"
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                className="hidden"
                onChange={(e) => validateAndSetFile(e.target.files?.[0])}
              />
              <UploadCloud className="mb-2 h-9 w-9 text-cyan-400" />
              <p className="text-sm font-medium text-slate-200">
                Drop an SMS screenshot here, or <span className="text-cyan-400 underline">browse</span>
              </p>
              <p className="mt-1 text-xs text-slate-400">
                Supports JPG, JPEG, PNG up to 5 MB · EasyOCR (Tamil + English)
              </p>
            </div>

            {selectedFile && (
              <div className="flex flex-col gap-4 rounded-xl border border-slate-800 bg-[#070B14] p-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-3">
                  {previewUrl && (
                    <img
                      src={previewUrl}
                      alt="SMS screenshot preview"
                      className="h-20 w-20 rounded-lg border border-slate-700 object-cover"
                    />
                  )}
                  <div>
                    <p className="text-sm font-medium text-slate-200">{selectedFile.name}</p>
                    <p className="font-mono text-xs text-slate-400">
                      {(selectedFile.size / 1024).toFixed(1)} KB · {selectedFile.type || "image"}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    setSelectedFile(null);
                    if (previewUrl) URL.revokeObjectURL(previewUrl);
                    setPreviewUrl("");
                  }}
                  className="inline-flex items-center gap-1.5 self-start rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/20 sm:self-center"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Remove
                </button>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs text-slate-400">
                <label htmlFor="topk-img">FAISS Top-k Neighbors:</label>
                <select
                  id="topk-img"
                  value={topK}
                  onChange={(e) => setTopK(Number(e.target.value))}
                  className="rounded-lg border border-slate-700 bg-[#070B14] px-2.5 py-1 text-slate-200 focus:border-cyan-500 focus:outline-none"
                >
                  <option value={3}>3</option>
                  <option value={5}>5</option>
                  <option value={8}>8</option>
                  <option value={10}>10</option>
                </select>
              </div>

              <button
                type="submit"
                disabled={loading || !selectedFile}
                className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-cyan-500/20 transition-all hover:from-cyan-400 hover:to-blue-500 disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Extracting OCR & Detecting...
                  </>
                ) : (
                  <>
                    <FileImage className="h-4 w-4" />
                    Extract & Analyze Screenshot
                  </>
                )}
              </button>
            </div>
          </form>
        )}

        {error && (
          <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
            {error}
          </div>
        )}
      </div>

      {/* Explainable Output */}
      {result && <ExplainabilityView result={result} />}
    </div>
  );
}
