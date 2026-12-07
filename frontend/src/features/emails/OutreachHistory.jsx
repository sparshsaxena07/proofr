import { Clock3, MailCheck, MessageCircleReply, XCircle } from "lucide-react";
import { EmptyState } from "../../components/common/EmptyState";
import { Badge } from "../../components/ui/Badge";

const STATUS_META = {
  pending: { label: "Pending", color: "amber", icon: Clock3 },
  queued: { label: "Gmail compose opened", color: "blue", icon: MailCheck },
  sent: { label: "Sent", color: "blue", icon: MailCheck },
  replied: { label: "Replied", color: "emerald", icon: MessageCircleReply },
  failed: { label: "Failed", color: "rose", icon: XCircle },
};

function formatDate(value) {
  if (!value) return "—";
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}

export function OutreachHistory({ history = [] }) {
  return (
    <section className="space-y-3">
      <div>
        <p className="text-sm font-medium text-slate-500">Outreach tracking</p>
        <h2 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">Your outreach history</h2>
        <p className="mt-1 text-sm text-slate-500">Sent means Gmail accepted the message for sending. Proofr does not claim delivery or a reply without provider evidence.</p>
      </div>
      {history.length === 0 ? (
        <EmptyState icon={MailCheck} title="No outreach yet" description="Approve a draft in the guided journey to preview and send your first safe demo message." />
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
          <div className="divide-y divide-slate-100">
            {history.map((item) => {
              const meta = STATUS_META[item.status] || STATUS_META.pending;
              const Icon = meta.icon;
              return (
                <article key={item.id} className="grid gap-3 p-4 sm:grid-cols-[1fr_auto] sm:items-start">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2"><h3 className="font-semibold text-slate-900">{item.founder_name || "Founder"}</h3><span className="text-sm text-slate-500">at {item.startup_name || "Startup"}</span></div>
                    <p className="mt-1 truncate text-sm text-slate-600">{item.to_email}</p>
                    <p className="mt-2 text-sm font-medium text-slate-800">{item.subject_snapshot}</p>
                    <p className="mt-1 text-xs text-slate-500">{formatDate(item.sent_at || item.created_at)}</p>
                    {item.status === "failed" && item.error_message && <p className="mt-2 text-sm text-rose-700">{item.error_message}</p>}
                  </div>
                  <Badge color={meta.color}><Icon className="mr-1 inline h-3.5 w-3.5" />{meta.label}</Badge>
                </article>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
