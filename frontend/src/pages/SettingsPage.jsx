import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardHeader } from "../components/ui/Card";
import { API_BASE_URL, extractApiError } from "../services/apiClient";
import { getHealthStatus } from "../services/dashboardService";

export function SettingsPage() {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const checkHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await getHealthStatus();
      setHealth(result);
    } catch (err) {
      setError(extractApiError(err, "Backend health check failed."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Settings
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Environment configuration and live backend connectivity diagnostics.
          </p>
        </div>
        <Button variant="secondary" onClick={checkHealth} loading={loading}>
          <RefreshCw className="h-4 w-4" />
          Recheck Health
        </Button>
      </div>

      <ErrorBanner message={error} onRetry={checkHealth} />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader
            title="API & Database Connectivity"
            description="Configured via VITE_API_BASE_URL in frontend/.env"
          />

          {loading && !health ? (
            <LoadingSpinner label="Checking /health..." />
          ) : (
            <dl className="space-y-3 text-sm">
              <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
                <dt className="text-slate-500">Configured API Base URL</dt>
                <dd className="font-mono text-xs text-slate-900">
                  {API_BASE_URL}
                </dd>
              </div>
              <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
                <dt className="text-slate-500">API Service</dt>
                <dd>
                  {health?.status === "ok" ? (
                    <Badge color="emerald">Connected ({health.app})</Badge>
                  ) : (
                    <Badge color="rose">Unavailable</Badge>
                  )}
                </dd>
              </div>
              <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
                <dt className="text-slate-500">PostgreSQL 16</dt>
                <dd>
                  {health?.database === "connected" ? (
                    <Badge color="emerald">Connected</Badge>
                  ) : (
                    <Badge color="rose">Disconnected</Badge>
                  )}
                </dd>
              </div>
              <div className="flex items-center justify-between">
                <dt className="text-slate-500">Backend Version</dt>
                <dd className="font-mono text-xs text-slate-700">
                  {health?.version || "—"}
                </dd>
              </div>
            </dl>
          )}
        </Card>

        <Card>
          <CardHeader
            title="Data & Verification Guardrails"
            description="Active platform policies enforced by backend and frontend"
          />
          <ul className="space-y-2.5 text-sm text-slate-600">
            <li>
              • Seed and CSV imports initialize startups and founders with{" "}
              <code>research_status = pending</code>.
            </li>
            <li>
              • Accelerator <code>batch</code> is tracked separately from funding
              stages.
            </li>
            <li>
              • Email discovery provenance and verification states are stored
              independently.
            </li>
            <li>
              • DNS/MX checks (<code>domain_mx_valid</code>) never mark{" "}
              <code>mailbox_verified</code> as true.
            </li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
