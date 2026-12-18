import { Activity, History, ShieldAlert, ShieldCheck, ScanSearch } from "lucide-react";

const NAV_ITEMS = [
  { id: "analyze", label: "Analyze SMS", icon: ScanSearch },
  { id: "dashboard", label: "Dashboard", icon: Activity },
  { id: "history", label: "History", icon: History },
];

export default function Navbar({ activeTab, onTabChange, health }) {
  const isOnline = health?.status === "ok" && health?.model_loaded;

  return (
    <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-[#070B14]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-500/40 bg-cyan-500/10 text-cyan-300 shadow-[0_0_20px_-4px_rgba(34,211,238,0.45)]">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-base font-bold tracking-tight text-white sm:text-lg">
                KavalanSMS
              </span>
              <span className="tamil-text rounded bg-cyan-500/10 px-2 py-0.5 text-xs font-medium text-cyan-300 border border-cyan-500/20">
                காவலன்
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Explainable Tamil · English · Tanglish Scam Detection
            </p>
          </div>
        </div>

        <nav className="flex items-center gap-1 rounded-xl border border-slate-800 bg-[#0D1322] p-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onTabChange(item.id)}
                className={`flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm font-medium transition-all ${
                  active
                    ? "bg-cyan-500/15 text-cyan-300 border border-cyan-500/40 shadow-sm"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/50 border border-transparent"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2 rounded-full border border-slate-800 bg-[#0D1322] px-3 py-1.5 text-xs md:flex">
          <span
            className={`h-2 w-2 rounded-full ${
              isOnline ? "bg-emerald-400 animate-pulse" : "bg-amber-400"
            }`}
          />
          {isOnline ? (
            <span className="flex items-center gap-1.5 text-slate-300">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
              FAISS ({health.faiss_index_size} vectors) · LaBSE Ready
            </span>
          ) : (
            <span className="text-amber-300">Connecting to AI Engine...</span>
          )}
        </div>
      </div>
    </header>
  );
}
