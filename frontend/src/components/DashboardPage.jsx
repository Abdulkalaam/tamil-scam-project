import { useEffect, useState } from "react";
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";
import { Bar, Doughnut } from "react-chartjs-2";
import {
  Activity,
  AlertTriangle,
  Eye,
  FileImage,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { getDashboardStats, getHistoryDetail } from "../services/api";
import { formatDateTime, VERDICT_STYLES } from "../utils/riskTheme";
import DetailModal from "./DetailModal";

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, Tooltip, Legend);

const CATEGORY_COLORS = [
  "#F43F5E",
  "#22D3EE",
  "#F59E0B",
  "#10B981",
  "#A855F7",
  "#3B82F6",
  "#EC4899",
  "#14B8A6",
];

export default function DashboardPage({ refreshTrigger }) {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedRecord, setSelectedRecord] = useState(null);

  const loadStats = async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getDashboardStats();
      setStats(data);
    } catch (err) {
      setError(err.message || "Failed to load dashboard statistics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, [refreshTrigger]);

  const openDetail = async (id) => {
    try {
      const detail = await getHistoryDetail(id);
      setSelectedRecord(detail);
    } catch (err) {
      setError(err.message || "Failed to load record details.");
    }
  };

  if (loading && !stats) {
    return (
      <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-10 text-center text-sm text-slate-400">
        Loading threat intelligence dashboard...
      </div>
    );
  }

  const categoryChartData = {
    labels: (stats?.category_breakdown || []).map((c) => c.category),
    datasets: [
      {
        data: (stats?.category_breakdown || []).map((c) => c.count),
        backgroundColor: CATEGORY_COLORS,
        borderColor: "#0D1322",
        borderWidth: 2,
      },
    ],
  };

  const trendChartData = {
    labels: (stats?.trend || []).map((t) => t.date),
    datasets: [
      {
        label: "Scam",
        data: (stats?.trend || []).map((t) => t.scam),
        backgroundColor: "rgba(244, 63, 94, 0.8)",
        borderRadius: 6,
      },
      {
        label: "Suspicious",
        data: (stats?.trend || []).map((t) => t.suspicious),
        backgroundColor: "rgba(245, 158, 11, 0.8)",
        borderRadius: 6,
      },
      {
        label: "Safe",
        data: (stats?.trend || []).map((t) => t.safe),
        backgroundColor: "rgba(16, 185, 129, 0.8)",
        borderRadius: 6,
      },
    ],
  };

  const languageChartData = {
    labels: (stats?.language_breakdown || []).map((l) => l.language),
    datasets: [
      {
        label: "Messages",
        data: (stats?.language_breakdown || []).map((l) => l.count),
        backgroundColor: ["#22D3EE", "#A855F7", "#3B82F6", "#F59E0B"],
        borderRadius: 6,
      },
    ],
  };

  const chartOptionsCommon = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: { color: "#CBD5E1", font: { size: 11 } },
      },
    },
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Threat Intelligence Dashboard</h1>
          <p className="text-xs text-slate-400 sm:text-sm">
            Real-time SMS fraud analytics across Tamil, English, and Tanglish detections.
          </p>
        </div>
        <button
          type="button"
          onClick={loadStats}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-[#0D1322] px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Total Analyzed</span>
            <Activity className="h-4 w-4 text-cyan-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-white">
            {stats?.total_analyzed ?? 0}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            Avg Risk: <span className="font-mono text-cyan-300">{stats?.average_risk_score ?? 0}/100</span>
          </p>
        </div>

        <div className="rounded-2xl border border-rose-500/30 bg-[#0D1322] p-4">
          <div className="flex items-center justify-between text-xs text-rose-300">
            <span>Scams Flagged</span>
            <ShieldAlert className="h-4 w-4 text-rose-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-rose-400">
            {stats?.scam_count ?? 0}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">High-risk phishing / fraud</p>
        </div>

        <div className="rounded-2xl border border-amber-500/30 bg-[#0D1322] p-4">
          <div className="flex items-center justify-between text-xs text-amber-300">
            <span>Suspicious</span>
            <AlertTriangle className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-amber-400">
            {stats?.suspicious_count ?? 0}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">Requires manual caution</p>
        </div>

        <div className="rounded-2xl border border-emerald-500/30 bg-[#0D1322] p-4">
          <div className="flex items-center justify-between text-xs text-emerald-300">
            <span>Safe Messages</span>
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-emerald-400">
            {stats?.safe_count ?? 0}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">Verified legitimate alerts</p>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>OCR Screenshots</span>
            <FileImage className="h-4 w-4 text-violet-400" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-violet-300">
            {stats?.ocr_count ?? 0}
          </p>
          <p className="mt-1 text-[11px] text-slate-400">Processed via EasyOCR</p>
        </div>
      </div>

      {/* Charts Grid */}
      <div className="grid gap-5 lg:grid-cols-3">
        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-200">Category Breakdown</h2>
          <div className="h-64">
            {stats?.category_breakdown?.length ? (
              <Doughnut
                data={categoryChartData}
                options={{
                  ...chartOptionsCommon,
                  plugins: {
                    legend: {
                      position: "bottom",
                      labels: { color: "#CBD5E1", boxWidth: 12, font: { size: 11 } },
                    },
                  },
                }}
              />
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                Analyze an SMS to populate category chart.
              </div>
            )}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-200">Daily Detection Trend</h2>
          <div className="h-64">
            {stats?.trend?.length ? (
              <Bar
                data={trendChartData}
                options={{
                  ...chartOptionsCommon,
                  scales: {
                    x: {
                      stacked: true,
                      ticks: { color: "#94A3B8", font: { size: 11 } },
                      grid: { color: "rgba(30,41,59,0.5)" },
                    },
                    y: {
                      stacked: true,
                      beginAtZero: true,
                      ticks: { color: "#94A3B8", stepSize: 1 },
                      grid: { color: "rgba(30,41,59,0.5)" },
                    },
                  },
                }}
              />
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                No trend data recorded yet.
              </div>
            )}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-200">Language Distribution</h2>
          <div className="h-64">
            {stats?.language_breakdown?.length ? (
              <Bar
                data={languageChartData}
                options={{
                  ...chartOptionsCommon,
                  indexAxis: "y",
                  plugins: { legend: { display: false } },
                  scales: {
                    x: {
                      beginAtZero: true,
                      ticks: { color: "#94A3B8", stepSize: 1 },
                      grid: { color: "rgba(30,41,59,0.5)" },
                    },
                    y: {
                      ticks: { color: "#CBD5E1", font: { size: 11 } },
                      grid: { display: false },
                    },
                  },
                }}
              />
            ) : (
              <div className="flex h-full items-center justify-center text-xs text-slate-500">
                No language stats yet.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Analyses Table */}
      <div className="rounded-2xl border border-slate-800 bg-[#0D1322] p-5">
        <h2 className="mb-4 text-sm font-semibold text-slate-200">Recent Analyses</h2>
        {stats?.recent_analyses?.length ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="pb-2.5 pr-4 font-medium">Verdict</th>
                  <th className="pb-2.5 pr-4 font-medium">Risk</th>
                  <th className="pb-2.5 pr-4 font-medium">Category</th>
                  <th className="pb-2.5 pr-4 font-medium">Lang</th>
                  <th className="pb-2.5 pr-4 font-medium">SMS Snippet</th>
                  <th className="pb-2.5 pr-4 font-medium">Time</th>
                  <th className="pb-2.5 text-right font-medium">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {stats.recent_analyses.map((row) => {
                  const st = VERDICT_STYLES[row.verdict] || VERDICT_STYLES.Safe;
                  return (
                    <tr key={row.id} className="hover:bg-slate-800/30">
                      <td className="py-3 pr-4">
                        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${st.badge}`}>
                          {row.verdict}
                        </span>
                      </td>
                      <td className={`py-3 pr-4 font-mono font-bold ${st.text}`}>
                        {Math.round(row.risk_score)}
                      </td>
                      <td className="py-3 pr-4 text-slate-200">{row.scam_category}</td>
                      <td className="py-3 pr-4 text-slate-400">{row.detected_language}</td>
                      <td className="tamil-text max-w-xs truncate py-3 pr-4 text-slate-300">
                        {row.cleaned_text}
                      </td>
                      <td className="whitespace-nowrap py-3 pr-4 text-slate-400">
                        {formatDateTime(row.created_at)}
                      </td>
                      <td className="py-3 text-right">
                        <button
                          type="button"
                          onClick={() => openDetail(row.id)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1 text-slate-300 hover:border-cyan-500/50 hover:text-cyan-300"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          View
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="py-6 text-center text-xs text-slate-500">
            No SMS scans yet. Switch to Analyze SMS to test a message or upload a screenshot.
          </p>
        )}
      </div>

      {selectedRecord && (
        <DetailModal result={selectedRecord} onClose={() => setSelectedRecord(null)} />
      )}
    </div>
  );
}
