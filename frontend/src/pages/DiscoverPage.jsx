import { useCallback, useEffect, useState } from "react";
import {
  Building2,
  Compass,
  Search,
  Sparkles,
  Trophy,
  Users,
} from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Pagination } from "../components/common/Pagination";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { MetricCard } from "../features/dashboard/DashboardCards";
import { MatchCard } from "../features/matches/MatchCard";
import { MatchDetailModal } from "../features/matches/MatchDetailModal";
import { useDebouncedValue } from "../hooks/useDebounce";
import { extractApiError } from "../services/apiClient";
import {
  listMatches,
  runMatches,
  updateMatchStatus,
} from "../services/matchesService";
import { RESEARCH_STATUSES } from "../utils/formatters";

const MATCH_STATUS_FILTERS = [
  { value: "", label: "All match statuses" },
  { value: "suggested", label: "Suggested" },
  { value: "saved", label: "Saved" },
  { value: "dismissed", label: "Dismissed" },
  { value: "pending", label: "Pending" },
];

export function DiscoverPage() {
  const [page, setPage] = useState(1);
  const [limit] = useState(20);

  const [founderName, setFounderName] = useState("");
  const [industry, setIndustry] = useState("");
  const [batch, setBatch] = useState("");
  const [location, setLocation] = useState("");
  const [minScore, setMinScore] = useState("");
  const [maxScore, setMaxScore] = useState("");
  const [researchStatus, setResearchStatus] = useState("");
  const [status, setStatus] = useState("");
  const [sortOption, setSortOption] = useState("score:desc");

  const debouncedFounder = useDebouncedValue(founderName);
  const debouncedIndustry = useDebouncedValue(industry);
  const debouncedBatch = useDebouncedValue(batch);
  const debouncedLocation = useDebouncedValue(location);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [running, setRunning] = useState(false);
  const [runError, setRunError] = useState(null);
  const [missingProfilePrompt, setMissingProfilePrompt] = useState(false);
  const [runSummary, setRunSummary] = useState(null);

  const [updatingId, setUpdatingId] = useState(null);
  const [selectedMatch, setSelectedMatch] = useState(null);

  const [sortBy, sortOrder] = sortOption.split(":");

  const loadMatches = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listMatches({
        page,
        limit,
        founder_name: debouncedFounder,
        industry: debouncedIndustry,
        batch: debouncedBatch,
        location: debouncedLocation,
        min_score: minScore,
        max_score: maxScore,
        research_status: researchStatus,
        status,
        sort_by: sortBy,
        sort_order: sortOrder,
      });
      setData(res);
    } catch (err) {
      setError(extractApiError(err, "Failed to load founder matches."));
    } finally {
      setLoading(false);
    }
  }, [
    page,
    limit,
    debouncedFounder,
    debouncedIndustry,
    debouncedBatch,
    debouncedLocation,
    minScore,
    maxScore,
    researchStatus,
    status,
    sortBy,
    sortOrder,
  ]);

  useEffect(() => {
    loadMatches();
  }, [loadMatches]);

  const handleFindMyMatches = async () => {
    setRunning(true);
    setRunError(null);
    setMissingProfilePrompt(false);
    setRunSummary(null);
    try {
      const result = await runMatches();
      setRunSummary(result);
      setPage(1);
      await loadMatches();
    } catch (err) {
      if (err.response?.status === 404) {
        setMissingProfilePrompt(true);
      } else {
        setRunError(extractApiError(err, "Failed to run matching engine."));
      }
    } finally {
      setRunning(false);
    }
  };

  const handleUpdateStatus = async (matchId, nextStatus) => {
    setUpdatingId(matchId);
    setError(null);
    try {
      await updateMatchStatus(matchId, nextStatus);
      await loadMatches();
    } catch (err) {
      setError(extractApiError(err, "Failed to update match status."));
    } finally {
      setUpdatingId(null);
    }
  };

  const resetFilters = () => {
    setFounderName("");
    setIndustry("");
    setBatch("");
    setLocation("");
    setMinScore("");
    setMaxScore("");
    setResearchStatus("");
    setStatus("");
    setSortOption("score:desc");
    setPage(1);
  };

  const summary = data?.summary;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Find Founders
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Discover and rank relevant Indian startups and founders from your
            saved profile.
          </p>
        </div>

        <Button
          size="lg"
          loading={running}
          onClick={handleFindMyMatches}
        >
          <Sparkles className="h-4 w-4" />
          Find My Matches
        </Button>
      </div>

      {missingProfilePrompt && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900"
        >
          <span>
            You need a saved user profile before running founder discovery
            matching.
          </span>
          <Link to="/profile">
            <Button size="sm">Create My Profile</Button>
          </Link>
        </div>
      )}

      <ErrorBanner message={runError} />
      <ErrorBanner message={error} onRetry={loadMatches} />

      {runSummary && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          Evaluated <strong>{runSummary.total_matches_evaluated}</strong>{" "}
          founder/startup matches ({runSummary.matches_created} created,{" "}
          {runSummary.matches_updated} updated) using{" "}
          <strong>
            {runSummary.semantic_used
              ? `Hybrid (${runSummary.semantic_model} + rules)`
              : "Rule-based scoring"}
          </strong>
          .
        </div>
      )}

      {/* Discovery Overview Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          label="Available Startups"
          value={summary ? summary.total_available_startups : "—"}
          icon={Building2}
          tone="slate"
        />
        <MetricCard
          label="Available Founders"
          value={summary ? summary.total_available_founders : "—"}
          icon={Users}
          tone="blue"
        />
        <MetricCard
          label="Generated Matches"
          value={summary ? summary.total_generated_matches : "—"}
          hint={
            summary
              ? `${summary.saved_count} saved · ${summary.dismissed_count} dismissed`
              : undefined
          }
          icon={Compass}
          tone="slate"
        />
        <MetricCard
          label="Highest Match Score"
          value={
            summary && summary.highest_match_score !== null
              ? `${Math.round(summary.highest_match_score)} / 100`
              : "—"
          }
          icon={Trophy}
          tone="emerald"
        />
      </div>

      {/* Filters & Sorting */}
      <Card padding="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={founderName}
              onChange={(e) => {
                setFounderName(e.target.value);
                setPage(1);
              }}
              placeholder="Founder name..."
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
            value={batch}
            onChange={(e) => {
              setBatch(e.target.value);
              setPage(1);
            }}
            placeholder="Accelerator batch..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />

          <input
            type="text"
            value={location}
            onChange={(e) => {
              setLocation(e.target.value);
              setPage(1);
            }}
            placeholder="Startup location..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />

          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              min="0"
              max="100"
              value={minScore}
              onChange={(e) => {
                setMinScore(e.target.value);
                setPage(1);
              }}
              placeholder="Min score"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
            <input
              type="number"
              min="0"
              max="100"
              value={maxScore}
              onChange={(e) => {
                setMaxScore(e.target.value);
                setPage(1);
              }}
              placeholder="Max score"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <select
            value={researchStatus}
            onChange={(e) => {
              setResearchStatus(e.target.value);
              setPage(1);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="">All research statuses</option>
            {RESEARCH_STATUSES.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>

          <select
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          >
            {MATCH_STATUS_FILTERS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>

          <select
            value={sortOption}
            onChange={(e) => {
              setSortOption(e.target.value);
              setPage(1);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="score:desc">Sort: Highest Match Score</option>
            <option value="score:asc">Sort: Lowest Match Score</option>
            <option value="updated_at:desc">Sort: Recently Updated</option>
            <option value="created_at:desc">Sort: Newest First</option>
          </select>
        </div>

        {(founderName ||
          industry ||
          batch ||
          location ||
          minScore ||
          maxScore ||
          researchStatus ||
          status) && (
          <div className="mt-3 flex justify-end">
            <Button variant="ghost" size="sm" onClick={resetFilters}>
              Clear filters
            </Button>
          </div>
        )}
      </Card>

      {/* Ranked Results */}
      {loading && !data ? (
        <LoadingSpinner label="Loading discovered matches..." />
      ) : !data || data.items.length === 0 ? (
        <EmptyState
          icon={Compass}
          title="No matches to display"
          description="Save your profile and click 'Find My Matches' to evaluate startups and founders in PostgreSQL."
          action={
            <Button onClick={handleFindMyMatches} loading={running}>
              <Sparkles className="h-4 w-4" />
              Find My Matches
            </Button>
          }
        />
      ) : (
        <div className="space-y-4">
          {data.items.map((match) => (
            <MatchCard
              key={match.id}
              match={match}
              updatingId={updatingId}
              onUpdateStatus={handleUpdateStatus}
              onViewDetails={setSelectedMatch}
            />
          ))}

          <Card padding="p-0" className="overflow-hidden">
            <Pagination
              page={data.page}
              limit={data.limit}
              total={data.total}
              pages={data.pages}
              onPageChange={setPage}
            />
          </Card>
        </div>
      )}

      <MatchDetailModal
        isOpen={Boolean(selectedMatch)}
        onClose={() => setSelectedMatch(null)}
        match={selectedMatch}
      />
    </div>
  );
}
