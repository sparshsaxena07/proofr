import { Card, CardHeader } from "../../components/ui/Card";

export function MetricCard({ label, value, hint, icon: Icon, tone = "slate" }) {
  const toneClasses = {
    slate: "bg-slate-100 text-slate-700",
    emerald: "bg-emerald-50 text-emerald-700",
    amber: "bg-amber-50 text-amber-700",
    blue: "bg-blue-50 text-blue-700",
    rose: "bg-rose-50 text-rose-700",
  };

  return (
    <Card padding="p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
            {label}
          </p>
          <p className="mt-1.5 text-2xl font-semibold tabular-nums text-slate-900">
            {value}
          </p>
          {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
        </div>
        {Icon && (
          <div className={`rounded-lg p-2.5 ${toneClasses[tone] || toneClasses.slate}`}>
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>
    </Card>
  );
}

function StackedStatusRow({ label, total, segments }) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-sm">
        <span className="font-medium text-slate-800">{label}</span>
        <span className="tabular-nums text-slate-500">{total} total</span>
      </div>
      <div className="flex h-3 w-full overflow-hidden rounded-full bg-slate-100">
        {total === 0 ? (
          <div className="h-full w-full bg-slate-100" />
        ) : (
          segments.map((seg) => {
            const pct = (seg.count / total) * 100;
            if (pct <= 0) return null;
            return (
              <div
                key={seg.key}
                title={`${seg.label}: ${seg.count} (${pct.toFixed(1)}%)`}
                className={seg.barClass}
                style={{ width: `${pct}%` }}
              />
            );
          })
        )}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
        {segments.map((seg) => (
          <span key={seg.key} className="inline-flex items-center gap-1.5">
            <span className={`h-2 w-2 rounded-full ${seg.dotClass}`} />
            {seg.label}: <strong className="font-semibold">{seg.count}</strong>
          </span>
        ))}
      </div>
    </div>
  );
}

export function ResearchOverviewCard({ summary }) {
  const startupSegments = [
    {
      key: "completed",
      label: "Completed",
      count: summary.startups_completed,
      barClass: "bg-emerald-500",
      dotClass: "bg-emerald-500",
    },
    {
      key: "in_progress",
      label: "In Progress",
      count: summary.startups_in_progress,
      barClass: "bg-blue-500",
      dotClass: "bg-blue-500",
    },
    {
      key: "pending",
      label: "Pending",
      count: summary.startups_pending_research,
      barClass: "bg-amber-400",
      dotClass: "bg-amber-400",
    },
    {
      key: "needs_review",
      label: "Needs Review",
      count: summary.startups_needs_review,
      barClass: "bg-rose-500",
      dotClass: "bg-rose-500",
    },
  ];

  const founderSegments = [
    {
      key: "completed",
      label: "Completed",
      count: summary.founders_completed,
      barClass: "bg-emerald-500",
      dotClass: "bg-emerald-500",
    },
    {
      key: "in_progress",
      label: "In Progress",
      count: summary.founders_in_progress,
      barClass: "bg-blue-500",
      dotClass: "bg-blue-500",
    },
    {
      key: "pending",
      label: "Pending",
      count: summary.founders_pending_research,
      barClass: "bg-amber-400",
      dotClass: "bg-amber-400",
    },
    {
      key: "needs_review",
      label: "Needs Review",
      count: summary.founders_needs_review,
      barClass: "bg-rose-500",
      dotClass: "bg-rose-500",
    },
  ];

  return (
    <Card>
      <CardHeader
        title="Research Completion Overview"
        description={`Overall completion rate: ${summary.research_completion_rate}%`}
      />
      <div className="space-y-5">
        <StackedStatusRow
          label="Startups"
          total={summary.total_startups}
          segments={startupSegments}
        />
        <StackedStatusRow
          label="Founders"
          total={summary.total_founders}
          segments={founderSegments}
        />
      </div>
    </Card>
  );
}

export function DataCompletenessCard({ summary }) {
  const m = summary.missing_data_summary;
  const rows = [
    {
      label: "Startups missing website",
      count: m.startups_missing_website,
      total: summary.total_startups,
    },
    {
      label: "Startups missing company LinkedIn",
      count: m.startups_missing_linkedin,
      total: summary.total_startups,
    },
    {
      label: "Startups missing description",
      count: m.startups_missing_description,
      total: summary.total_startups,
    },
    {
      label: "Founders missing LinkedIn URL",
      count: m.founders_missing_linkedin,
      total: summary.total_founders,
    },
    {
      label: "Founders missing designation",
      count: m.founders_missing_designation,
      total: summary.total_founders,
    },
    {
      label: "Founders without any email",
      count: m.founders_without_emails,
      total: summary.total_founders,
    },
  ];

  const totalEmails = summary.total_founder_emails;
  const mxOnlyCount = Math.max(
    0,
    summary.emails_domain_mx_checked - summary.emails_verified
  );

  return (
    <Card>
      <CardHeader
        title="Data Completeness & Verification"
        description="Missing enrichment fields and email verification breakdown"
      />
      <div className="space-y-4">
        <div className="space-y-2.5">
          {rows.map((item) => {
            const pct = item.total > 0 ? (item.count / item.total) * 100 : 0;
            return (
              <div key={item.label} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-600">{item.label}</span>
                  <span className="font-semibold tabular-nums text-slate-900">
                    {item.count} / {item.total}
                  </span>
                </div>
                <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-slate-700"
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>

        <div className="border-t border-slate-100 pt-3">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Email Verification Breakdown ({totalEmails} total)
          </p>
          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="rounded-lg bg-emerald-50 p-2">
              <p className="text-base font-semibold tabular-nums text-emerald-700">
                {summary.emails_verified}
              </p>
              <p className="text-[11px] text-emerald-700">Mailbox Verified</p>
            </div>
            <div className="rounded-lg bg-amber-50 p-2">
              <p className="text-base font-semibold tabular-nums text-amber-700">
                {mxOnlyCount}
              </p>
              <p className="text-[11px] text-amber-700">MX Checked Only</p>
            </div>
            <div className="rounded-lg bg-slate-100 p-2">
              <p className="text-base font-semibold tabular-nums text-slate-700">
                {summary.emails_unverified}
              </p>
              <p className="text-[11px] text-slate-600">Not Mailbox Verified</p>
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}
