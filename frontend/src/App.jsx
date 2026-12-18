import { useEffect, useState } from "react";
import AnalyzerPage from "./components/AnalyzerPage";
import DashboardPage from "./components/DashboardPage";
import HistoryPage from "./components/HistoryPage";
import Navbar from "./components/Navbar";
import { getHealth } from "./services/api";

export default function App() {
  const [activeTab, setActiveTab] = useState("analyze");
  const [health, setHealth] = useState(null);
  const [refreshCounter, setRefreshCounter] = useState(0);

  useEffect(() => {
    let mounted = true;
    const pollHealth = () => {
      getHealth()
        .then((data) => {
          if (mounted) setHealth(data);
        })
        .catch(() => {
          if (mounted) setHealth(null);
        });
    };
    pollHealth();
    const id = setInterval(pollHealth, 30000);
    return () => {
      mounted = false;
      clearInterval(id);
    };
  }, []);

  const handleAnalysisComplete = () => {
    setRefreshCounter((c) => c + 1);
  };

  return (
    <div className="cyber-grid-bg min-h-screen flex flex-col">
      <Navbar activeTab={activeTab} onTabChange={setActiveTab} health={health} />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6">
        {activeTab === "analyze" && (
          <AnalyzerPage onAnalysisComplete={handleAnalysisComplete} />
        )}
        {activeTab === "dashboard" && (
          <DashboardPage refreshTrigger={refreshCounter} />
        )}
        {activeTab === "history" && (
          <HistoryPage refreshTrigger={refreshCounter} />
        )}
      </main>

      <footer className="border-t border-slate-800/80 bg-[#070B14]/80 py-4 text-center text-xs text-slate-500">
        KavalanSMS · Explainable Financial Scam SMS Detection (LaBSE Embeddings + FAISS Vector Search + EasyOCR) · Report fraud at{" "}
        <span className="font-mono text-cyan-400">1930</span>
      </footer>
    </div>
  );
}
