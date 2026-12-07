import { useCallback, useEffect, useState } from "react";
import {
  Building2,
  ExternalLink,
  Pencil,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import { Link } from "react-router-dom";
import { ConfirmDialog } from "../components/common/ConfirmDialog";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Pagination } from "../components/common/Pagination";
import { ResearchStatusBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { CompletenessBar } from "../components/ui/CompletenessBar";
import { StartupFormModal } from "../features/startups/StartupFormModal";
import { useDebouncedValue } from "../hooks/useDebounce";
import { extractApiError } from "../services/apiClient";
import { deleteStartup, listStartups } from "../services/startupsService";
import { RESEARCH_STATUSES } from "../utils/formatters";

export function StartupsPage() {
  const [page, setPage] = useState(1);
  const [limit] = useState(20);
  const [search, setSearch] = useState("");
  const [industry, setIndustry] = useState("");
  const [location, setLocation] = useState("");
  const [batch, setBatch] = useState("");
  const [researchStatus, setResearchStatus] = useState("");

  const debouncedSearch = useDebouncedValue(search);
  const debouncedIndustry = useDebouncedValue(industry);
  const debouncedLocation = useDebouncedValue(location);
  const debouncedBatch = useDebouncedValue(batch);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingStartup, setEditingStartup] = useState(null);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(null);

  const loadStartups = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await listStartups({
        page,
        limit,
        search: debouncedSearch,
        industry: debouncedIndustry,
        location: debouncedLocation,
        batch: debouncedBatch,
        research_status: researchStatus,
      });
      setData(result);
    } catch (err) {
      setError(extractApiError(err, "Failed to load startups."));
    } finally {
      setLoading(false);
    }
  }, [
    page,
    limit,
    debouncedSearch,
    debouncedIndustry,
    debouncedLocation,
    debouncedBatch,
    researchStatus,
  ]);

  useEffect(() => {
    loadStartups();
  }, [loadStartups]);

  const resetFilters = () => {
    setSearch("");
    setIndustry("");
    setLocation("");
    setBatch("");
    setResearchStatus("");
    setPage(1);
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteStartup(deleteTarget.id);
      setDeleteTarget(null);
      await loadStartups();
    } catch (err) {
      setDeleteError(extractApiError(err, "Failed to delete startup."));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Startups
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Search, filter, enrich, and manage startup research records.
          </p>
        </div>
        <Button
          onClick={() => {
            setEditingStartup(null);
            setModalOpen(true);
          }}
        >
          <Plus className="h-4 w-4" />
          Add Startup
        </Button>
      </div>

      <Card padding="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search startup name..."
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <input
            type="text"
            value={industry}
            onChange={(e) => {
              setIndustry(e.target.value);
              setPage(1);
            }}
            placeholder="Industry..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />

          <input
            type="text"
            value={location}
            onChange={(e) => {
              setLocation(e.target.value);
              setPage(1);
            }}
            placeholder="Location..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />

          <input
            type="text"
            value={batch}
            onChange={(e) => {
              setBatch(e.target.value);
              setPage(1);
            }}
            placeholder="Accelerator batch..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />

          <select
            value={researchStatus}
            onChange={(e) => {
              setResearchStatus(e.target.value);
              setPage(1);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="">All statuses</option>
            {RESEARCH_STATUSES.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>

        {(search || industry || location || batch || researchStatus) && (
          <div className="mt-3 flex justify-end">
            <Button variant="ghost" size="sm" onClick={resetFilters}>
              Clear filters
            </Button>
          </div>
        )}
      </Card>

      <ErrorBanner message={error} onRetry={loadStartups} />

      <Card padding="p-0" className="overflow-hidden">
        {loading && !data ? (
          <LoadingSpinner label="Loading startups..." />
        ) : !data || data.items.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Building2}
              title="No matching startups found"
              description="Adjust your filters, add a startup manually, or import a CSV dataset."
              action={
                <Button
                  onClick={() => {
                    setEditingStartup(null);
                    setModalOpen(true);
                  }}
                >
                  <Plus className="h-4 w-4" />
                  Add Startup
                </Button>
              }
            />
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Startup</th>
                    <th className="px-4 py-3">Website</th>
                    <th className="px-4 py-3">Industry</th>
                    <th className="px-4 py-3">Location</th>
                    <th className="px-4 py-3">Batch</th>
                    <th className="px-4 py-3">Founders</th>
                    <th className="px-4 py-3">Research Status</th>
                    <th className="px-4 py-3">Completeness</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {data.items.map((startup) => (
                    <tr key={startup.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3.5 font-medium text-slate-900">
                        <Link
                          to={`/startups/${startup.id}`}
                          className="hover:underline"
                        >
                          {startup.name}
                        </Link>
                      </td>
                      <td className="px-4 py-3.5 text-slate-600">
                        {startup.website ? (
                          <a
                            href={startup.website}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-slate-700 hover:text-slate-900 hover:underline"
                          >
                            {startup.normalized_domain || startup.website}
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td className="px-4 py-3.5 text-slate-600">
                        {startup.industry || "—"}
                      </td>
                      <td className="px-4 py-3.5 text-slate-600">
                        {startup.location || "—"}
                      </td>
                      <td className="px-4 py-3.5 text-slate-600">
                        {startup.batch || "—"}
                      </td>
                      <td className="px-4 py-3.5 text-slate-500">
                        <Link
                          to={`/startups/${startup.id}`}
                          title="Founder count is returned on the startup detail endpoint"
                          className="text-xs font-medium text-slate-600 hover:text-slate-900 hover:underline"
                        >
                          {typeof startup.founder_count === "number"
                            ? startup.founder_count
                            : "View →"}
                        </Link>
                      </td>
                      <td className="px-4 py-3.5">
                        <ResearchStatusBadge status={startup.research_status} />
                      </td>
                      <td className="px-4 py-3.5">
                        <CompletenessBar score={startup.completeness_score} />
                      </td>
                      <td className="px-4 py-3.5 text-right">
                        <div className="inline-flex items-center gap-1">
                          <Button
                            variant="ghost"
                            size="sm"
                            aria-label={`Edit ${startup.name}`}
                            onClick={() => {
                              setEditingStartup(startup);
                              setModalOpen(true);
                            }}
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            aria-label={`Delete ${startup.name}`}
                            className="text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                            onClick={() => {
                              setDeleteError(null);
                              setDeleteTarget(startup);
                            }}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              page={data.page}
              limit={data.limit}
              total={data.total}
              pages={data.pages}
              onPageChange={setPage}
            />
          </>
        )}
      </Card>

      {modalOpen && (
        <StartupFormModal
          isOpen={modalOpen}
          onClose={() => setModalOpen(false)}
          initialData={editingStartup}
          onSuccess={loadStartups}
        />
      )}

      <ConfirmDialog
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
        title="Delete Startup"
        message={
          deleteTarget
            ? `Are you sure you want to delete "${deleteTarget.name}"? Startups with existing outreach history are protected and cannot be deleted.`
            : ""
        }
        loading={deleting}
        error={deleteError}
      />
    </div>
  );
}
