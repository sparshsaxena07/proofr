import {
  Bookmark,
  Building2,
  Eye,
  MapPin,
  Sparkles,
  XCircle,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Badge, ResearchStatusBadge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { CompletenessBar } from "../../components/ui/CompletenessBar";

const MATCH_STATUS_META = {
  saved: { label: "Saved", color: "emerald" },
  dismissed: { label: "Dismissed", color: "slate" },
  suggested: { label: "Suggested", color: "blue" },
  pending: { label: "Pending", color: "amber" },
  contacted: { label: "Contacted", color: "purple" },
};

export function MatchCard({ match, updatingId, onUpdateStatus, onViewDetails }) {
  const { startup, founder, score, status, match_reasons, score_breakdown } = match;
  const matchedSkills = score_breakdown?.matched_skills || [];
  const matchedInterests = [
    ...(score_breakdown?.matched_interests || []),
    ...(score_breakdown?.matched_industries || []),
  ];
  const uniqueOverlaps = [...new Set([...matchedSkills, ...matchedInterests])];
  const insufficientEvidence = Boolean(score_breakdown?.insufficient_evidence);

  const activeResearchStatus =
    founder?.research_status || startup.research_status;
  const activeCompleteness =
    founder?.completeness_score ?? startup.completeness_score;

  const statusMeta = MATCH_STATUS_META[status] || {
    label: status,
    color: "slate",
  };

  const scoreTone =
    score >= 70
      ? "bg-emerald-50 text-emerald-700 ring-emerald-200"
      : score >= 40
      ? "bg-blue-50 text-blue-700 ring-blue-200"
      : "bg-slate-100 text-slate-700 ring-slate-200";

  const isBusy = updatingId === match.id;

  return (
    <Card className="transition-shadow hover:shadow-md">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0 flex-1 space-y-3">
          {/* Header: Founder & Startup */}
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex flex-wrap items-center gap-2.5">
                {founder ? (
                  <Link
                    to={`/founders/${founder.id}`}
                    className="text-base font-semibold text-slate-900 hover:underline"
                  >
                    {founder.name}
                  </Link>
                ) : (
                  <Link
                    to={`/startups/${startup.id}`}
                    className="text-base font-semibold text-slate-900 hover:underline"
                  >
                    {startup.name} (Startup Record)
                  </Link>
                )}
                <Badge color={statusMeta.color}>{statusMeta.label}</Badge>
                <ResearchStatusBadge status={activeResearchStatus} />
                {activeResearchStatus !== "completed" && (
                  <Badge color="amber">Unverified Research</Badge>
                )}
              </div>

              <p className="mt-1 text-sm text-slate-600">
                {founder?.designation || (founder ? "Designation pending" : "No founder linked yet")}
                {" · "}
                <Link
                  to={`/startups/${startup.id}`}
                  className="inline-flex items-center gap-1 font-medium text-slate-800 hover:underline"
                >
                  <Building2 className="h-3.5 w-3.5 text-slate-400" />
                  {startup.name}
                </Link>
              </p>
            </div>

            {/* Score Pill */}
            <div
              className={`inline-flex items-center gap-2 rounded-xl px-3.5 py-2 ring-1 ring-inset ${scoreTone}`}
            >
              <Sparkles className="h-4 w-4" />
              <div className="text-right">
                <span className="block text-lg font-bold leading-none tabular-nums">
                  {Math.round(score)}
                </span>
                <span className="text-[10px] font-medium uppercase tracking-wider">
                  Match
                </span>
              </div>
            </div>
          </div>

          {/* Startup Metadata & Completeness */}
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-slate-600">
            <span>
              <strong>Industry:</strong> {startup.industry || "—"}
            </span>
            <span className="inline-flex items-center gap-1">
              <MapPin className="h-3.5 w-3.5 text-slate-400" />
              {startup.location || "Location pending"}
            </span>
            {startup.batch && (
              <span>
                <strong>Batch:</strong> {startup.batch}
              </span>
            )}
            <div className="inline-flex items-center gap-2">
              <span className="text-slate-500">Completeness:</span>
              <CompletenessBar score={activeCompleteness} />
            </div>
          </div>

          {/* Overlapping Skills & Interests */}
          {uniqueOverlaps.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="mr-1 text-xs font-medium text-slate-500">
                Overlaps:
              </span>
              {uniqueOverlaps.map((term) => (
                <Badge key={term} color="blue">
                  {term}
                </Badge>
              ))}
            </div>
          )}

          {/* Match Reasons */}
          <div className="rounded-lg border border-slate-100 bg-slate-50 px-3.5 py-2.5">
            <p className="mb-1 text-xs font-semibold uppercase tracking-wider text-slate-500">
              Why this matches
            </p>
            {match_reasons && match_reasons.length > 0 ? (
              <ul className="space-y-1 text-sm text-slate-700">
                {match_reasons.map((reason, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-slate-400" />
                    <span>{reason}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">
                No match explanation recorded.
              </p>
            )}
            {insufficientEvidence && (
              <p className="mt-1.5 text-xs text-amber-700">
                Low evidence coverage — enrich startup or founder details for higher confidence.
              </p>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex shrink-0 flex-wrap gap-2 lg:flex-col lg:items-stretch">
          <Button
            variant={status === "saved" ? "primary" : "secondary"}
            size="sm"
            loading={isBusy}
            disabled={status === "saved"}
            onClick={() => onUpdateStatus(match.id, "saved")}
          >
            <Bookmark className="h-3.5 w-3.5" />
            {status === "saved" ? "Saved" : "Save"}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            loading={isBusy}
            disabled={status === "dismissed"}
            onClick={() => onUpdateStatus(match.id, "dismissed")}
          >
            <XCircle className="h-3.5 w-3.5" />
            {status === "dismissed" ? "Dismissed" : "Dismiss"}
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => onViewDetails(match)}
          >
            <Eye className="h-3.5 w-3.5" />
            View Details
          </Button>
        </div>
      </div>
    </Card>
  );
}
