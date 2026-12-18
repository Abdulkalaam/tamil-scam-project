import {
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Cpu,
  ExternalLink,
  FileText,
  Lightbulb,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { EVIDENCE_CATEGORY_META, VERDICT_STYLES } from "../utils/riskTheme";
import RiskGauge from "./RiskGauge";

function HighlightedSmsText({ text, spans }) {
  if (!spans || spans.length === 0) {
    return <p className="tamil-text whitespace-pre-wrap text-sm leading-relaxed text-slate-200">{text}</p>;
  }

  const sorted = [...spans].sort((a, b) => a.start - b.start);
  const parts = [];
  let cursor = 0;

  sorted.forEach((span, idx) => {
    if (span.start > cursor) {
      parts.push({ type: "plain", text: text.slice(cursor, span.start), key: `p-${idx}-${cursor}` });
    }
    if (span.start >= cursor && span.end <= text.length) {
      parts.push({
        type: "highlight",
        text: text.slice(span.start, span.end),
        span,
        key: `h-${idx}-${span.start}`,
      });
      cursor = span.end;
    }
  });

  if (cursor < text.length) {
    parts.push({ type: "plain", text: text.slice(cursor), key: `p-end-${cursor}` });
  }

  return (
    <p className="tamil-text whitespace-pre-wrap text-sm leading-7 text-slate-100">
      {parts.map((part) => {
        if (part.type === "plain") {
          return <span key={part.key}>{part.text}</span>;
        }
        const meta = EVIDENCE_CATEGORY_META[part.span.category] || EVIDENCE_CATEGORY_META.url;
        return (
          <span
            key={part.key}
            title={`${meta.label}: ${part.span.explanation}`}
            className={`mx-0.5 inline rounded px-1.5 py-0.5 font-medium cursor-help transition-opacity hover:opacity-90 ${meta.chip}`}
          >
            {part.text}
          </span>
        );
      })}
    </p>
  );
}

export default function ExplainabilityView({ result }) {
  if (!result) return null;

  const style = VERDICT_STYLES[result.verdict] || VERDICT_STYLES.Safe;
  const VerdictIcon =
    result.verdict === "Scam"
      ? ShieldAlert
      : result.verdict === "Suspicious"
        ? AlertTriangle
        : ShieldCheck;

  const uniqueCategories = Array.from(
    new Set((result.highlighted_spans || []).map((s) => s.category))
  );

  return (
    <div className="space-y-5">
      {/* Top Verdict Summary Card */}
      <div
        className={`rounded-2xl border p-5 sm:p-6 transition-all ${style.banner} ${style.glow}`}
      >
        <div className="flex flex-col gap-5 md:flex-row md:items-center md:justify-between">
          <div className="flex items-start gap-4">
            <div className={`rounded-xl p-3 ${style.badge}`}>
              <VerdictIcon className="h-7 w-7" />
            </div>
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className={`rounded-full px-3 py-0.5 text-xs font-bold tracking-wide ${style.badge}`}>
                  {style.label}
                </span>
                <span className="rounded-full border border-slate-700 bg-slate-900/70 px-2.5 py-0.5 text-xs text-slate-300">
                  {result.detected_language}
                </span>
                <span className="rounded-full border border-slate-700 bg-slate-900/70 px-2.5 py-0.5 text-xs uppercase text-slate-300">
                  {result.input_source === "image" ? "OCR Screenshot" : "Text Input"}
                </span>
              </div>
              <h2 className="text-xl font-bold text-white sm:text-2xl">
                {result.scam_category}
              </h2>
              <div className="flex flex-wrap items-center gap-4 text-xs text-slate-300">
                <span>
                  Confidence:{" "}
                  <strong className="font-mono text-white">
                    {(result.confidence * 100).toFixed(1)}%
                  </strong>
                </span>
                <span>
                  Inference:{" "}
                  <strong className="font-mono text-white">
                    {result.processing_time_ms.toFixed(0)} ms
                  </strong>
                </span>
                <span>
                  Record ID: <strong className="font-mono text-slate-200">#{result.id}</strong>
                </span>
              </div>
            </div>
          </div>

          <div className="flex shrink-0 items-center justify-center">
            <RiskGauge score={result.risk_score} verdict={result.verdict} />
          </div>
        </div>
      </div>

      {/* OCR Extraction Metadata (if uploaded image) */}
      {result.ocr_info && (
        <div className="rounded-2xl border border-cyan-500/30 bg-[#0D1322] p-4 sm:p-5">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-cyan-300">
              <FileText className="h-4 w-4" />
              <span>EasyOCR Extracted Text (Tamil + English)</span>
            </div>
            <div className="flex flex-wrap gap-3 text-xs text-slate-400">
              <span>File: <strong className="text-slate-200">{result.ocr_info.filename}</strong></span>
              <span>
                OCR Confidence:{" "}
                <strong className="font-mono text-cyan-300">
                  {(result.ocr_info.ocr_confidence * 100).toFixed(1)}%
                </strong>
              </span>
              {result.ocr_info.image_width > 0 && (
                <span>
                  Resolution:{" "}
                  <strong className="font-mono text-slate-200">
                    {result.ocr_info.image_width}×{result.ocr_info.image_height}
                  </strong>
                </span>
              )}
            </div>
          </div>
          <p className="tamil-text rounded-xl border border-slate-800 bg-[#070B14] p-3 text-sm text-slate-200">
            {result.ocr_info.extracted_text}
          </p>
        </div>
      )}

      {/* Dual Scoring Breakdown */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <BrainCircuit className="h-4 w-4 text-cyan-400" />
              <span>AI Detection Score Breakdown</span>
            </div>
            <span className="font-mono text-[11px] text-slate-400">
              {result.breakdown?.embedding_model}
            </span>
          </div>

          <div className="space-y-4">
            <div>
              <div className="mb-1 flex justify-between text-xs">
                <span className="text-slate-300">FAISS Vector Similarity Score (60% weight)</span>
                <span className="font-mono font-semibold text-cyan-300">
                  {result.breakdown?.similarity_score?.toFixed(1)} / 100
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-blue-500 transition-all duration-500"
                  style={{ width: `${Math.min(100, result.breakdown?.similarity_score || 0)}%` }}
                />
              </div>
            </div>

            <div>
              <div className="mb-1 flex justify-between text-xs">
                <span className="text-slate-300">Lexical & Structural Evidence (40% weight)</span>
                <span className="font-mono font-semibold text-amber-300">
                  {result.breakdown?.lexical_score?.toFixed(1)} / 100
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-amber-500 to-rose-500 transition-all duration-500"
                  style={{ width: `${Math.min(100, result.breakdown?.lexical_score || 0)}%` }}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-1 text-xs">
              <div className="rounded-xl border border-slate-800 bg-[#070B14] p-2.5">
                <span className="text-slate-400">Peak Scam Cosine Sim</span>
                <p className="mt-0.5 font-mono text-sm font-bold text-rose-400">
                  {((result.breakdown?.max_scam_similarity || 0) * 100).toFixed(1)}%
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-[#070B14] p-2.5">
                <span className="text-slate-400">Peak Safe Cosine Sim</span>
                <p className="mt-0.5 font-mono text-sm font-bold text-emerald-400">
                  {((result.breakdown?.max_safe_similarity || 0) * 100).toFixed(1)}%
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Highlighted Suspicious Evidence */}
        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <Sparkles className="h-4 w-4 text-amber-400" />
              <span>Highlighted Suspicious Indicators</span>
            </div>
            <span className="text-xs text-slate-400">
              {result.highlighted_spans?.length || 0} span(s)
            </span>
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#070B14] p-3.5">
            <HighlightedSmsText text={result.cleaned_text} spans={result.highlighted_spans} />
          </div>

          {uniqueCategories.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {uniqueCategories.map((cat) => {
                const meta = EVIDENCE_CATEGORY_META[cat] || EVIDENCE_CATEGORY_META.url;
                return (
                  <span
                    key={cat}
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${meta.pill}`}
                  >
                    {meta.label}
                  </span>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Model-based Token Attribution */}
      {result.token_attributions && result.token_attributions.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
              <Cpu className="h-4 w-4 text-violet-400" />
              <span>Transformer Token Attribution (Leave-One-Out Perturbation)</span>
            </div>
            <div className="flex items-center gap-3 text-[11px] text-slate-400">
              <span className="flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-rose-500/70" /> Pushes toward Scam (+)
              </span>
              <span className="flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500/70" /> Pushes toward Safe (−)
              </span>
            </div>
          </div>

          <div className="mt-3 flex flex-wrap gap-2">
            {result.token_attributions.map((item, index) => {
              const absScore = Math.min(1, Math.abs(item.score));
              let chipClass = "border-slate-700/80 bg-slate-900/70 text-slate-300";
              if (item.direction === "scam") {
                chipClass =
                  absScore > 0.55
                    ? "border-rose-500/60 bg-rose-500/25 text-rose-100"
                    : "border-rose-500/35 bg-rose-500/10 text-rose-200";
              } else if (item.direction === "safe") {
                chipClass =
                  absScore > 0.55
                    ? "border-emerald-500/60 bg-emerald-500/25 text-emerald-100"
                    : "border-emerald-500/35 bg-emerald-500/10 text-emerald-200";
              }

              return (
                <div
                  key={`${item.token}-${index}`}
                  className={`tamil-text inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs ${chipClass}`}
                  title={`Attribution score: ${item.score > 0 ? "+" : ""}${item.score}`}
                >
                  <span>{item.token}</span>
                  <span className="font-mono text-[10px] opacity-75">
                    {item.score > 0 ? `+${item.score.toFixed(2)}` : item.score.toFixed(2)}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Bidirectional Explainability: Why Scam vs Why Not Scam */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-rose-500/30 bg-[#0D1322] p-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-rose-300">
              <ShieldAlert className="h-4 w-4 text-rose-400" />
              <span>Why It Is a Scam (Risk Signals)</span>
            </div>
            <span className="rounded-full border border-rose-500/30 bg-rose-500/10 px-2 py-0.5 font-mono text-[11px] text-rose-300">
              {(result.scam_reasons?.length ? result.scam_reasons : result.reasons || []).length}
            </span>
          </div>
          <ul className="space-y-2.5 text-sm text-slate-300">
            {(result.scam_reasons?.length ? result.scam_reasons : result.reasons || []).map(
              (reason, idx) => (
                <li key={idx} className="flex items-start gap-2.5">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                  <span className="tamil-text leading-relaxed">{reason}</span>
                </li>
              )
            )}
          </ul>
        </div>

        <div className="rounded-2xl border border-emerald-500/30 bg-[#0D1322] p-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm font-semibold text-emerald-300">
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
              <span>Why It Is Not a Scam (Safe Signals)</span>
            </div>
            <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] text-emerald-300">
              {(result.safe_reasons || []).length}
            </span>
          </div>
          <ul className="space-y-2.5 text-sm text-slate-300">
            {(result.safe_reasons || []).map((reason, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <span className="tamil-text leading-relaxed">{reason}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Actionable Advice */}
      <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-200">
            <Lightbulb className="h-4 w-4 text-amber-400" />
            <span>Recommended Safety Actions</span>
          </div>
          <a
            href="https://cybercrime.gov.in"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300"
          >
            cybercrime.gov.in <ExternalLink className="h-3 w-3" />
          </a>
        </div>
        <ul className="grid gap-2.5 text-sm text-slate-300 md:grid-cols-2">
          {(result.advice || []).map((tip, idx) => (
            <li
              key={idx}
              className="flex items-start gap-2.5 rounded-xl border border-slate-800/80 bg-[#070B14] p-3"
            >
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
              <span className="tamil-text leading-relaxed">{tip}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Similar Known Messages from FAISS */}
      <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-200">
            Top-{result.similar_messages?.length || 0} Nearest Known Messages (FAISS Cosine Search)
          </h3>
          <span className="text-xs text-slate-400">Cross-lingual Tamil · English · Tanglish</span>
        </div>

        <div className="space-y-3">
          {(result.similar_messages || []).map((sim) => {
            const isScam = sim.label === "scam";
            return (
              <div
                key={sim.id}
                className="rounded-xl border border-slate-800 bg-[#070B14] p-3.5 transition-colors hover:border-slate-700"
              >
                <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase ${
                        isScam
                          ? "bg-rose-500/15 text-rose-300 border border-rose-500/30"
                          : "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                      }`}
                    >
                      {sim.label}
                    </span>
                    <span className="text-xs font-medium text-slate-300">{sim.category}</span>
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-400">
                      {sim.language}
                    </span>
                  </div>
                  <span className="font-mono text-xs font-semibold text-cyan-300">
                    {(sim.similarity * 100).toFixed(1)}% match
                  </span>
                </div>
                <p className="tamil-text text-xs leading-relaxed text-slate-300">{sim.text}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
