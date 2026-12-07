import {
  formatEmailVerificationStatus,
  formatResearchStatus,
} from "../../utils/formatters";

const COLOR_MAP = {
  slate: "bg-slate-100 text-slate-700 ring-slate-200",
  amber: "bg-amber-50 text-amber-700 ring-amber-200",
  blue: "bg-blue-50 text-blue-700 ring-blue-200",
  sky: "bg-sky-50 text-sky-700 ring-sky-200",
  emerald: "bg-emerald-50 text-emerald-700 ring-emerald-200",
  rose: "bg-rose-50 text-rose-700 ring-rose-200",
  purple: "bg-purple-50 text-purple-700 ring-purple-200",
};

export function Badge({ color = "slate", children, className = "" }) {
  const palette = COLOR_MAP[color] || COLOR_MAP.slate;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${palette} ${className}`}
    >
      {children}
    </span>
  );
}

export function ResearchStatusBadge({ status }) {
  const meta = formatResearchStatus(status);
  return <Badge color={meta.color}>{meta.label}</Badge>;
}

export function EmailVerificationBadge({ status }) {
  const meta = formatEmailVerificationStatus(status);
  return <Badge color={meta.color}>{meta.label}</Badge>;
}
