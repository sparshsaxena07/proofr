export function CompletenessBar({ score = 0, showLabel = true }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const barColor =
    clamped >= 80
      ? "bg-emerald-500"
      : clamped >= 40
      ? "bg-amber-500"
      : "bg-slate-400";

  return (
    <div className="flex items-center gap-2.5">
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full transition-all ${barColor}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
      {showLabel && (
        <span className="text-xs font-medium tabular-nums text-slate-600">
          {Math.round(clamped)}%
        </span>
      )}
    </div>
  );
}
