export const VERDICT_STYLES = {
  Scam: {
    badge: "bg-rose-500/15 text-rose-300 border border-rose-500/40",
    banner: "bg-rose-950/40 border-rose-500/40",
    stroke: "#F43F5E",
    text: "text-rose-400",
    bar: "bg-rose-500",
    glow: "shadow-[0_0_25px_-5px_rgba(244,63,94,0.35)]",
    label: "HIGH RISK — SCAM",
  },
  Suspicious: {
    badge: "bg-amber-500/15 text-amber-300 border border-amber-500/40",
    banner: "bg-amber-950/35 border-amber-500/40",
    stroke: "#F59E0B",
    text: "text-amber-400",
    bar: "bg-amber-500",
    glow: "shadow-[0_0_25px_-5px_rgba(245,158,11,0.3)]",
    label: "MEDIUM RISK — SUSPICIOUS",
  },
  Safe: {
    badge: "bg-emerald-500/15 text-emerald-300 border border-emerald-500/40",
    banner: "bg-emerald-950/35 border-emerald-500/40",
    stroke: "#10B981",
    text: "text-emerald-400",
    bar: "bg-emerald-500",
    glow: "shadow-[0_0_25px_-5px_rgba(16,185,129,0.28)]",
    label: "LOW RISK — SAFE",
  },
};

export const EVIDENCE_CATEGORY_META = {
  url: {
    label: "Suspicious URL",
    chip: "bg-rose-500/20 text-rose-200 border-b-2 border-rose-400",
    pill: "bg-rose-500/15 text-rose-300 border border-rose-500/30",
  },
  remote_access: {
    label: "Remote Access App",
    chip: "bg-fuchsia-500/20 text-fuchsia-200 border-b-2 border-fuchsia-400",
    pill: "bg-fuchsia-500/15 text-fuchsia-300 border border-fuchsia-500/30",
  },
  otp_credential: {
    label: "OTP / PIN Request",
    chip: "bg-orange-500/20 text-orange-200 border-b-2 border-orange-400",
    pill: "bg-orange-500/15 text-orange-300 border border-orange-500/30",
  },
  urgency: {
    label: "Urgency / Threat",
    chip: "bg-amber-500/20 text-amber-200 border-b-2 border-amber-400",
    pill: "bg-amber-500/15 text-amber-300 border border-amber-500/30",
  },
  payment_upi: {
    label: "UPI / Fee Demand",
    chip: "bg-violet-500/20 text-violet-200 border-b-2 border-violet-400",
    pill: "bg-violet-500/15 text-violet-300 border border-violet-500/30",
  },
  kyc_impersonation: {
    label: "KYC / Impersonation",
    chip: "bg-cyan-500/20 text-cyan-200 border-b-2 border-cyan-400",
    pill: "bg-cyan-500/15 text-cyan-300 border border-cyan-500/30",
  },
  reward_bait: {
    label: "Prize / Loan / Job Bait",
    chip: "bg-pink-500/20 text-pink-200 border-b-2 border-pink-400",
    pill: "bg-pink-500/15 text-pink-300 border border-pink-500/30",
  },
};

export function formatDateTime(isoStr) {
  if (!isoStr) return "—";
  const d = new Date(isoStr);
  return d.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}
