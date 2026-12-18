import { useEffect, useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  Search,
  Trash2,
} from "lucide-react";
import { deleteHistoryRecord, getHistory, getHistoryDetail } from "../services/api";
import { formatDateTime, VERDICT_STYLES } from "../utils/riskTheme";
import DetailModal from "./DetailModal";

export default function HistoryPage({ refreshTrigger }) {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [search, setSearch] = useState("");
  const [verdict, setVerdict] = useState("");
  const [inputSource, setInputSource] = useState("");
  const [language, setLanguage] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [selectedRecord, setSelectedRecord] = useState(null);

  const fetchHistory = async (targetPage = page) => {
    setLoading(true);
    setError("");
    try {
      const data = await getHistory({
        search,
        verdict,
        inputSource,
        language,
        page: targetPage,
        pageSize,
      });
      setItems(data.items || []);
      setTotal(data.total || 0);
    } catch (err) {
      setError(err.message || "Failed to load analysis history.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory(page);
  }, [page, verdict, inputSource, language, refreshTrigger]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    setPage(1);
    fetchHistory(1);
  };

  const handleViewDetail = async (id) => {
    try {
      const detail = await getHistoryDetail(id);
      setSelectedRecord(detail);
    } catch (err) {
      setError(err.message || "Unable to open analysis details.");
    }
  };

  const handleDelete = async (id) => {
    try {
      await deleteHistoryRecord(id);
      fetchHistory(page);
    } catch (err) {
      setError(err.message || "Failed to delete record.");
    }
  };

  const handleExportCsv = () => {
    if (!items.length) return;
    const headers = ["ID", "Verdict", "RiskScore", "Confidence", "Category", "Language", "Source", "Text", "CreatedAt"];
    const escapeCsv = (val) => `"${String(val ?? "").replace(/"/g, '""')}"`;
    const rows = items.map((r) =>
      [
        r.id,
        r.verdict,
        r.risk_score,
        r.confidence,
        r.scam_category,
        r.detected_language,
        r.input_source,
        r.cleaned_text,
        r.created_at,
      ]
        .map(escapeCsv)
        .join(",")
    );
    const blob = new Blob([[headers.join(","), ...rows].join("\n")], {
      type: "text/csv;charset=utf-8;",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `kavalansms-history-page-${page}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Searchable Scan History</h1>
          <p className="text-xs text-slate-400 sm:text-sm">
            Filter past SMS & OCR analyses by keyword, verdict, source, or language.
          </p>
        </div>

        <button
          type="button"
          onClick={handleExportCsv}
          disabled={!items.length}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-[#0D1322] px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-40"
        >
          <Download className="h-3.5 w-3.5" />
          Export Page CSV
        </button>
      </div>

      {/* Filters Bar */}
      <form
        onSubmit={handleSearchSubmit}
        className="grid gap-3 rounded-2xl border border-slate-800 bg-[#0D1322] p-4 md:grid-cols-5"
      >
        <div className="relative md:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search SMS text, category, or language..."
            className="w-full rounded-xl border border-slate-700 bg-[#070B14] py-2 pl-9 pr-3 text-sm text-slate-100 placeholder-slate-500 focus:border-cyan-500 focus:outline-none"
          />
        </div>

        <select
          value={verdict}
          onChange={(e) => {
            setPage(1);
            setVerdict(e.target.value);
          }}
          className="rounded-xl border border-slate-700 bg-[#070B14] px-3 py-2 text-sm text-slate-200 focus:border-cyan-500 focus:outline-none"
        >
          <option value="">All Verdicts</option>
          <option value="Scam">Scam</option>
          <option value="Suspicious">Suspicious</option>
          <option value="Safe">Safe</option>
        </select>

        <select
          value={inputSource}
          onChange={(e) => {
            setPage(1);
            setInputSource(e.target.value);
          }}
          className="rounded-xl border border-slate-700 bg-[#070B14] px-3 py-2 text-sm text-slate-200 focus:border-cyan-500 focus:outline-none"
        >
          <option value="">All Sources</option>
          <option value="text">Text Input</option>
          <option value="image">Image (OCR)</option>
        </select>

        <div className="flex gap-2">
          <select
            value={language}
            onChange={(e) => {
              setPage(1);
              setLanguage(e.target.value);
            }}
            className="w-full rounded-xl border border-slate-700 bg-[#070B14] px-3 py-2 text-sm text-slate-200 focus:border-cyan-500 focus:outline-none"
          >
            <option value="">All Languages</option>
            <option value="Tamil">Tamil</option>
            <option value="Tanglish">Tanglish</option>
            <option value="English">English</option>
            <option value="Mixed (Tamil + English)">Mixed</option>
          </select>
          <button
            type="submit"
            className="rounded-xl bg-cyan-500/20 px-4 py-2 text-xs font-semibold text-cyan-300 border border-cyan-500/40 hover:bg-cyan-500/30"
          >
            Search
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* Results Table */}
      <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
        {loading ? (
          <p className="py-8 text-center text-sm text-slate-400">Loading records...</p>
        ) : items.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-500">
            No matching records found.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2.5 pr-3 font-medium">ID</th>
                  <th className="pb-2.5 pr-3 font-medium">Verdict</th>
                  <th className="pb-2.5 pr-3 font-medium">Risk</th>
                  <th className="pb-2.5 pr-3 font-medium">Category</th>
                  <th className="pb-2.5 pr-3 font-medium">Source</th>
                  <th className="pb-2.5 pr-3 font-medium">Language</th>
                  <th className="pb-2.5 pr-3 font-medium">SMS Text</th>
                  <th className="pb-2.5 pr-3 font-medium">Analyzed</th>
                  <th className="pb-2.5 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {items.map((row) => {
                  const st = VERDICT_STYLES[row.verdict] || VERDICT_STYLES.Safe;
                  return (
                    <tr key={row.id} className="hover:bg-slate-800/30">
                      <td className="py-3 pr-3 font-mono text-slate-400">#{row.id}</td>
                      <td className="py-3 pr-3">
                        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${st.badge}`}>
                          {row.verdict}
                        </span>
                      </td>
                      <td className={`py-3 pr-3 font-mono font-bold ${st.text}`}>
                        {Math.round(row.risk_score)}
                      </td>
                      <td className="py-3 pr-3 text-slate-200">{row.scam_category}</td>
                      <td className="py-3 pr-3 uppercase text-slate-400">{row.input_source}</td>
                      <td className="py-3 pr-3 text-slate-300">{row.detected_language}</td>
                      <td className="tamil-text max-w-xs truncate py-3 pr-3 text-slate-300">
                        {row.cleaned_text}
                      </td>
                      <td className="whitespace-nowrap py-3 pr-3 text-slate-400">
                        {formatDateTime(row.created_at)}
                      </td>
                      <td className="py-3 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            onClick={() => handleViewDetail(row.id)}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-slate-300 hover:border-cyan-500/50 hover:text-cyan-300"
                          >
                            <Eye className="h-3.5 w-3.5" />
                            Inspect
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDelete(row.id)}
                            className="rounded-lg border border-slate-800 p-1 text-slate-400 hover:border-rose-500/40 hover:text-rose-400"
                            title="Delete record"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        <div className="mt-4 flex items-center justify-between border-t border-slate-800 pt-4 text-xs text-slate-400">
          <span>
            Showing page <strong className="text-slate-200">{page}</strong> of{" "}
            <strong className="text-slate-200">{totalPages}</strong> ({total} total)
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
            >
              <ChevronLeft className="h-3.5 w-3.5" /> Prev
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
            >
              Next <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {selectedRecord && (
        <DetailModal result={selectedRecord} onClose={() => setSelectedRecord(null)} />
      )}
    </div>
  );
}
