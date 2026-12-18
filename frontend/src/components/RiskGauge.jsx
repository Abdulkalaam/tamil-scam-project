import { VERDICT_STYLES } from "../utils/riskTheme";

export default function RiskGauge({ score = 0, verdict = "Safe" }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const style = VERDICT_STYLES[verdict] || VERDICT_STYLES.Safe;

  const radius = 48;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  return (
    <div className="relative flex flex-col items-center justify-center">
      <svg className="h-32 w-32 -rotate-90 transform" viewBox="0 0 120 120">
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="transparent"
          stroke="#1E293B"
          strokeWidth="10"
        />
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="transparent"
          stroke={style.stroke}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          className="transition-all duration-700 ease-out"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className={`font-mono text-2xl font-extrabold ${style.text}`}>
          {Math.round(clamped)}
        </span>
        <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
          Risk / 100
        </span>
      </div>
    </div>
  );
}
