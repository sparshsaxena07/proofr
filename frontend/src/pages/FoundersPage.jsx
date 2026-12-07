import { useCallback, useEffect, useMemo, useState } from "react";
import { ExternalLink, Pencil, Plus, Search, Trash2, Users } from "lucide-react";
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
import { FounderFormModal } from "../features/founders/FounderFormModal";
import { useDebouncedValue } from "../hooks/useDebounce";
import { extractApiError } from "../services/apiClient";
import { deleteFounder, listFounders } from "../services/foundersService";
import { listStartups } from "../services/startupsService";
import { RESEARCH_STATUSES } from "../utils/formatters";

export function FoundersPage() {
  const [page, setPage] = useState(1);
  const [limit] = useState(20);
  const [search, setSearch] = useState("");
  const [startupId, setStartupId] = useState("");
  const [designation, setDesignation] = useState("");
  const [researchStatus, setResearchStatus] = useState("");

  const debouncedSearch = useDebouncedValue(search);
  const debouncedDesignation = useDebouncedValue(designation);

  const [data, setData] = useState(null);
  const [startups, setStartups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingFounder, setEditingFounder] = useState(null);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(null);

  const startupMap = useMemo(() => {
    const map = new Map();
    for (const item of startups) {
      map.set(item.id, item);
    }
    return map;
  }, [startups]);

  useEffect(() => {
    listStartups({ page: 1, limit: 100 })
      .then((res) => setStartups(res.items || []))
      .catch(() => {
        // Non-fatal: startup filter dropdown degrades gracefully if unavailable
      });
  }, []);

  const loadFounders = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await listFounders({
        page,
        limit,
        search: debouncedSearch,
        startup_id: startupId,
        designation: debouncedDesignation,
        research_status: researchStatus,
      });
      setData(result);
    } catch (err) {
      setError(extractApiError(err, "Failed to load founders."));
    } finally {
      setLoading(false);
    }
  }, [
    page,
    limit,
    debouncedSearch,
    startupId,
    debouncedDesignation,
    researchStatus,
  ]);

  useEffect(() => {
    loadFounders();
  }, [loadFounders]);

  const resetFilters = () => {
    setSearch("");
    setStartupId("");
    setDesignation("");
    setResearchStatus("");
    setPage(1);
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteFounder(deleteTarget.id);
      setDeleteTarget(null);
      await loadFounders();
    } catch (err) {
      setDeleteError(extractApiError(err, "Failed to delete founder."));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Founders
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Browse, filter, enrich, and manage founder-associated records.
          </p>
        </div>
        <Button
          onClick={() => {
            setEditingFounder(null);
            setModalOpen(true);
          }}
        >
          <Plus className="h-4 w-4" />
          Add Founder
        </Button>
      </div>

      <Card padding="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <div className="relative lg:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search founder name..."
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <select
            value={startupId}
            onChange={(e) => {
              setStartupId(e.target.value);
              setPage(1);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="">All startups</option>
            {startups.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>

          <input
            type="text"
            value={designation}
            onChange={(e) => {
              setDesignation(e.target.value);
              setPage(1);
            }}
            placeholder="Designation..."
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

        {(search || startupId || designation || researchStatus) && (
          <div className="mt-3 flex justify-end">
            <Button variant="ghost" size="sm" onClick={resetFilters}>
              Clear filters
            </Button>
          </div>
        )}
      </Card>

      <ErrorBanner message={error} onRetry={loadFounders} />

      <Card padding="p-0" className="overflow-hidden">
        {loading && !data ? (
          <LoadingSpinner label="Loading founders..." />
        ) : !data || data.items.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Users}
              title="No matching founders found"
              description="Adjust your filters, add a founder manually, or import a CSV dataset."
              action={
                <Button
                  onClick={() => {
                    setEditingFounder(null);
                    setModalOpen(true);
                  }}
                >
                  <Plus className="h-4 w-4" />
                  Add Founder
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
                    <th className="px-4 py-3">Founder</th>
                    <th className="px-4 py-3">Startup</th>
                    <th className="px-4 py-3">Designation</th>
                    <th className="px-4 py-3">LinkedIn</th>
                    <th className="px-4 py-3">Emails</th>
                    <th className="px-4 py-3">Research Status</th>
                    <th className="px-4 py-3">Completeness</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {data.items.map((founder) => {
                    const startup = startupMap.get(founder.startup_id);
                    return (
                      <tr key={founder.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3.5 font-medium text-slate-900">
                          <Link
                            to={`/founders/${founder.id}`}
                            className="hover:underline"
                          >
                            {founder.name}
                          </Link>
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">
                          <Link
                            to={`/startups/${founder.startup_id}`}
                            className="hover:text-slate-900 hover:underline"
                          >
                            {startup?.name || `${founder.startup_id.slice(0, 8)}…`}
                          </Link>
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">
                          {founder.designation || "—"}
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">
                          {founder.linkedin_url ? (
                            <a
                              href={founder.linkedin_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 hover:text-slate-900 hover:underline"
                            >
                              LinkedIn
                              <ExternalLink className="h-3 w-3" />
                            </a>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="px-4 py-3.5 text-slate-500">
                          <Link
                            to={`/founders/${founder.id}`}
                            title="Email count is available on the founder detail endpoint"
                            className="text-xs font-medium text-slate-600 hover:text-slate-900 hover:underline"
                          >
                            {typeof founder.email_count === "number"
                              ? founder.email_count
                              : "View profile →"}
                          </Link>
                        </td>
                        <td className="px-4 py-3.5">
                          <ResearchStatusBadge status={founder.research_status} />
                        </td>
                        <td className="px-4 py-3.5">
                          <CompletenessBar score={founder.completeness_score} />
                        </td>
                        <td className="px-4 py-3.5 text-right">
                          <div className="inline-flex items-center gap-1">
                            <Button
                              variant="ghost"
                              size="sm"
                              aria-label={`Edit ${founder.name}`}
                              onClick={() => {
                                setEditingFounder(founder);
                                setModalOpen(true);
                              }}
                            >
                              <Pencil className="h-3.5 w-3.5" />
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              aria-label={`Delete ${founder.name}`}
                              className="text-rose-600 hover:bg-rose-50 hover:text-rose-700"
                              onClick={() => {
                                setDeleteError(null);
                                setDeleteTarget(founder);
                              }}
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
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
        <FounderFormModal
          isOpen={modalOpen}
          onClose={() => setModalOpen(false)}
          initialData={editingFounder}
          startups={startups}
          onSuccess={loadFounders}
        />
      )}

      <ConfirmDialog
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
        title="Delete Founder"
        message={
          deleteTarget
            ? `Are you sure you want to delete "${deleteTarget.name}"? Founders referenced by outreach history are protected and cannot be deleted.`
            : ""
        }
        loading={deleting}
        error={deleteError}
      />
    </div>
  );
}
