import { useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  ExternalLink,
  Pencil,
  Plus,
  Trash2,
  Users,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ConfirmDialog } from "../components/common/ConfirmDialog";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Badge, ResearchStatusBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardHeader } from "../components/ui/Card";
import { CompletenessBar } from "../components/ui/CompletenessBar";
import { FounderFormModal } from "../features/founders/FounderFormModal";
import { StartupFormModal } from "../features/startups/StartupFormModal";
import { extractApiError } from "../services/apiClient";
import { deleteStartup, getStartup } from "../services/startupsService";
import { formatDateTime, formatFieldLabel } from "../utils/formatters";

export function StartupDetailPage() {
  const { startupId } = useParams();
  const navigate = useNavigate();

  const [startup, setStartup] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [editOpen, setEditOpen] = useState(false);
  const [addFounderOpen, setAddFounderOpen] = useState(false);

  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(null);

  const loadStartup = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const detail = await getStartup(startupId);
      setStartup(detail);
    } catch (err) {
      setError(extractApiError(err, "Failed to load startup details."));
    } finally {
      setLoading(false);
    }
  }, [startupId]);

  useEffect(() => {
    loadStartup();
  }, [loadStartup]);

  const handleDelete = async () => {
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteStartup(startupId);
      navigate("/startups");
    } catch (err) {
      setDeleteError(extractApiError(err, "Failed to delete startup."));
    } finally {
      setDeleting(false);
    }
  };

  if (loading && !startup) {
    return <LoadingSpinner label="Loading startup details..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <Link
          to="/startups"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Startups
        </Link>
      </div>

      <ErrorBanner message={error} onRetry={loadStartup} />

      {startup && (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex flex-wrap items-center gap-3">
                <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
                  {startup.name}
                </h1>
                <ResearchStatusBadge status={startup.research_status} />
              </div>
              <p className="mt-1 text-sm text-slate-500">
                {startup.industry || "Industry pending"} ·{" "}
                {startup.location || "Location pending"}
                {startup.batch ? ` · Batch: ${startup.batch}` : ""}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button variant="secondary" onClick={() => setEditOpen(true)}>
                <Pencil className="h-4 w-4" />
                Enrich / Edit
              </Button>
              <Button
                variant="danger"
                onClick={() => {
                  setDeleteError(null);
                  setDeleteOpen(true);
                }}
              >
                <Trash2 className="h-4 w-4" />
                Delete
              </Button>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader title="Startup Information" />
              <dl className="grid gap-4 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Website
                  </dt>
                  <dd className="mt-1 text-slate-900">
                    {startup.website ? (
                      <a
                        href={startup.website}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-slate-900 underline"
                      >
                        {startup.website}
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    ) : (
                      "—"
                    )}
                  </dd>
                </div>

                <div>
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Company LinkedIn
                  </dt>
                  <dd className="mt-1 text-slate-900">
                    {startup.company_linkedin_url ? (
                      <a
                        href={startup.company_linkedin_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-slate-900 underline"
                      >
                        LinkedIn Profile
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    ) : (
                      "—"
                    )}
                  </dd>
                </div>

                <div>
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Accelerator Batch
                  </dt>
                  <dd className="mt-1 text-slate-900">{startup.batch || "—"}</dd>
                </div>

                <div>
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Normalized Domain
                  </dt>
                  <dd className="mt-1 font-mono text-xs text-slate-700">
                    {startup.normalized_domain || "—"}
                  </dd>
                </div>

                <div className="sm:col-span-2">
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Description
                  </dt>
                  <dd className="mt-1 whitespace-pre-line text-slate-700">
                    {startup.description || "No description recorded yet."}
                  </dd>
                </div>

                <div className="sm:col-span-2">
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Source URLs
                  </dt>
                  <dd className="mt-1.5 flex flex-wrap gap-2">
                    {startup.source_urls && startup.source_urls.length > 0 ? (
                      startup.source_urls.map((url) => (
                        <a
                          key={url}
                          href={url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs text-slate-700 hover:bg-slate-100"
                        >
                          {url}
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      ))
                    ) : (
                      <span className="text-slate-500">None recorded</span>
                    )}
                  </dd>
                </div>
              </dl>
            </Card>

            <Card>
              <CardHeader title="Data Quality" />
              <div className="space-y-4 text-sm">
                <div>
                  <p className="mb-1.5 text-xs font-medium uppercase tracking-wider text-slate-400">
                    Completeness Score
                  </p>
                  <CompletenessBar score={startup.completeness_score} />
                </div>

                <div>
                  <p className="mb-1.5 text-xs font-medium uppercase tracking-wider text-slate-400">
                    Missing Fields
                  </p>
                  {startup.missing_fields.length === 0 ? (
                    <Badge color="emerald">All tracked fields complete</Badge>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {startup.missing_fields.map((field) => (
                        <Badge key={field} color="amber">
                          {formatFieldLabel(field)}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>

                <div className="border-t border-slate-100 pt-3 text-xs text-slate-500">
                  <p>Created: {formatDateTime(startup.created_at)}</p>
                  <p className="mt-1">Updated: {formatDateTime(startup.updated_at)}</p>
                </div>
              </div>
            </Card>
          </div>

          <Card padding="p-0" className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Associated Founders ({startup.founders.length})
                </h2>
                <p className="text-sm text-slate-500">
                  Founder and leadership records linked to this startup.
                </p>
              </div>
              <Button size="sm" onClick={() => setAddFounderOpen(true)}>
                <Plus className="h-4 w-4" />
                Add Founder
              </Button>
            </div>

            {startup.founders.length === 0 ? (
              <div className="p-6">
                <EmptyState
                  icon={Users}
                  title="No founders linked yet"
                  description="Add a founder record manually or import a CSV containing founder rows."
                  action={
                    <Button size="sm" onClick={() => setAddFounderOpen(true)}>
                      Add Founder
                    </Button>
                  }
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-5 py-3">Founder</th>
                      <th className="px-5 py-3">Designation</th>
                      <th className="px-5 py-3">LinkedIn</th>
                      <th className="px-5 py-3">Research Status</th>
                      <th className="px-5 py-3">Completeness</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {startup.founders.map((founder) => (
                      <tr key={founder.id} className="hover:bg-slate-50">
                        <td className="px-5 py-3.5 font-medium text-slate-900">
                          <Link
                            to={`/founders/${founder.id}`}
                            className="hover:underline"
                          >
                            {founder.name}
                          </Link>
                        </td>
                        <td className="px-5 py-3.5 text-slate-600">
                          {founder.designation || "—"}
                        </td>
                        <td className="px-5 py-3.5 text-slate-600">
                          {founder.linkedin_url ? (
                            <a
                              href={founder.linkedin_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 hover:underline"
                            >
                              Profile <ExternalLink className="h-3 w-3" />
                            </a>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="px-5 py-3.5">
                          <ResearchStatusBadge status={founder.research_status} />
                        </td>
                        <td className="px-5 py-3.5">
                          <CompletenessBar score={founder.completeness_score} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          {editOpen && (
            <StartupFormModal
              isOpen={editOpen}
              onClose={() => setEditOpen(false)}
              initialData={startup}
              onSuccess={loadStartup}
            />
          )}

          {addFounderOpen && (
            <FounderFormModal
              isOpen={addFounderOpen}
              onClose={() => setAddFounderOpen(false)}
              defaultStartupId={startup.id}
              startups={[startup]}
              onSuccess={loadStartup}
            />
          )}

          <ConfirmDialog
            isOpen={deleteOpen}
            onClose={() => setDeleteOpen(false)}
            onConfirm={handleDelete}
            title="Delete Startup"
            message={`Delete "${startup.name}" and its associated founders? Startups referenced by outreach history cannot be deleted.`}
            loading={deleting}
            error={deleteError}
          />
        </>
      )}
    </div>
  );
}
