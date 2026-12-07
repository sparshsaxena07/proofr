import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  Building2,
  CheckCircle2,
  Clock,
  Mail,
  ShieldCheck,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { ResearchStatusBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardHeader } from "../components/ui/Card";
import { CompletenessBar } from "../components/ui/CompletenessBar";
import {
  DataCompletenessCard,
  MetricCard,
  ResearchOverviewCard,
} from "../features/dashboard/DashboardCards";
import { extractApiError } from "../services/apiClient";
import { getDashboardSummary } from "../services/dashboardService";
import { listStartups } from "../services/startupsService";

export function OverviewPage() {
  const [summary, setSummary] = useState(null);
  const [recentStartups, setRecentStartups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [summaryData, startupsPage] = await Promise.all([
        getDashboardSummary(),
        listStartups({ page: 1, limit: 5 }),
      ]);
      setSummary(summaryData);
      setRecentStartups(startupsPage.items || []);
    } catch (err) {
      setError(extractApiError(err, "Failed to load dashboard overview."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Overview
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Live research progress, founder coverage, and email verification metrics.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Link to="/import">
            <Button variant="secondary">Import CSV</Button>
          </Link>
          <Link to="/startups">
            <Button>Manage Startups</Button>
          </Link>
        </div>
      </div>

      <ErrorBanner message={error} onRetry={loadDashboard} />

      {loading && !summary ? (
        <LoadingSpinner label="Loading dashboard summary..." />
      ) : summary ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <MetricCard
              label="Total Startups"
              value={summary.total_startups}
              icon={Building2}
              tone="slate"
            />
            <MetricCard
              label="Total Founders"
              value={summary.total_founders}
              icon={Users}
              tone="blue"
            />
            <MetricCard
              label="Founder Emails"
              value={summary.total_founder_emails}
              icon={Mail}
              tone="slate"
            />
            <MetricCard
              label="Verified Emails"
              value={summary.emails_verified}
              hint="Mailbox verified only"
              icon={ShieldCheck}
              tone="emerald"
            />
            <MetricCard
              label="Needs Review"
              value={summary.records_needing_review}
              hint={`${summary.startups_needs_review} startups · ${summary.founders_needs_review} founders`}
              icon={AlertCircle}
              tone="rose"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <MetricCard
              label="Startups Pending"
              value={summary.startups_pending_research}
              icon={Clock}
              tone="amber"
            />
            <MetricCard
              label="Startups Completed"
              value={summary.startups_completed}
              icon={CheckCircle2}
              tone="emerald"
            />
            <MetricCard
              label="Founders Pending"
              value={summary.founders_pending_research}
              icon={Clock}
              tone="amber"
            />
            <MetricCard
              label="Founders Completed"
              value={summary.founders_completed}
              icon={CheckCircle2}
              tone="emerald"
            />
            <MetricCard
              label="Unverified Emails"
              value={summary.emails_unverified}
              hint={`${summary.emails_domain_mx_checked} MX checked`}
              icon={Mail}
              tone="amber"
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <ResearchOverviewCard summary={summary} />
            <DataCompletenessCard summary={summary} />
          </div>

          <Card padding="p-0" className="overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-4">
              <CardHeader
                title="Recent Startups"
                description="Most recently added or imported startup records"
                action={
                  <Link
                    to="/startups"
                    className="text-sm font-medium text-slate-700 hover:text-slate-900"
                  >
                    View all →
                  </Link>
                }
              />
            </div>

            {recentStartups.length === 0 ? (
              <div className="p-6">
                <EmptyState
                  icon={Building2}
                  title="No startups imported yet"
                  description="Import a CSV dataset or add your first startup manually to begin research."
                  action={
                    <Link to="/import">
                      <Button>Import Startups CSV</Button>
                    </Link>
                  }
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Startup</th>
                      <th className="px-5 py-3">Industry</th>
                      <th className="px-5 py-3">Location</th>
                      <th className="px-5 py-3">Batch</th>
                      <th className="px-5 py-3">Research Status</th>
                      <th className="px-5 py-3">Completeness</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {recentStartups.map((startup) => (
                      <tr key={startup.id} className="hover:bg-slate-50">
                        <td className="px-5 py-3.5 font-medium text-slate-900">
                          <Link
                            to={`/startups/${startup.id}`}
                            className="hover:underline"
                          >
                            {startup.name}
                          </Link>
                        </td>
                        <td className="px-5 py-3.5 text-slate-600">
                          {startup.industry || "—"}
                        </td>
                        <td className="px-5 py-3.5 text-slate-600">
                          {startup.location || "—"}
                        </td>
                        <td className="px-5 py-3.5 text-slate-600">
                          {startup.batch || "—"}
                        </td>
                        <td className="px-5 py-3.5">
                          <ResearchStatusBadge status={startup.research_status} />
                        </td>
                        <td className="px-5 py-3.5">
                          <CompletenessBar score={startup.completeness_score} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      ) : null}
    </div>
  );
}
