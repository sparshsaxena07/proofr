import { Link } from "react-router-dom";
import { Modal } from "../../components/common/Modal";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";

export function MatchDetailModal({ isOpen, onClose, match }) {
  if (!match) return null;

  const breakdown = match.score_breakdown || {};
  const factors = Object.values(breakdown.factors || {});

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={
        match.founder
          ? `${match.founder.name} · ${match.startup.name}`
          : match.startup.name
      }
      subtitle={`Hybrid match score: ${match.score.toFixed(1)} / 100`}
      size="xl"
    >
      <div className="space-y-5 text-sm">
        <div className="grid gap-3 sm:grid-cols-4">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="text-xs text-slate-500">Final Score</p>
            <p className="mt-0.5 text-lg font-semibold tabular-nums text-slate-900">
              {match.score.toFixed(1)}
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="text-xs text-slate-500">Rule-Based Score</p>
            <p className="mt-0.5 text-lg font-semibold tabular-nums text-slate-900">
              {typeof breakdown.rule_score === "number"
                ? breakdown.rule_score.toFixed(1)
                : "—"}
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="text-xs text-slate-500">Semantic Similarity</p>
            <p className="mt-0.5 text-lg font-semibold tabular-nums text-slate-900">
              {breakdown.semantic_used && typeof breakdown.semantic_score === "number"
                ? `${breakdown.semantic_score.toFixed(1)}%`
                : "Fallback"}
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <p className="text-xs text-slate-500">Evidence Coverage</p>
            <p className="mt-0.5 text-lg font-semibold tabular-nums text-slate-900">
              {typeof breakdown.evidence_coverage === "number"
                ? `${Math.round(breakdown.evidence_coverage * 100)}%`
                : "—"}
            </p>
          </div>
        </div>

        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Weighted Signal Breakdown
          </h4>
          <div className="space-y-2.5 rounded-lg border border-slate-200 p-4">
            {factors.length > 0 ? (
              factors.map((factor) => (
                <div key={factor.label} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">
                      {factor.label} ({Math.round(factor.weight * 100)}%)
                    </span>
                    <span className="tabular-nums text-slate-600">
                      {factor.score.toFixed(0)}/100 →{" "}
                      <strong>+{factor.weighted_score.toFixed(1)}</strong>
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-slate-900"
                      style={{ width: `${Math.min(100, factor.score)}%` }}
                    />
                  </div>
                </div>
              ))
            ) : (
              <p className="text-xs text-slate-500">
                No factor breakdown recorded.
              </p>
            )}
          </div>
        </div>

        <div>
          <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
            Explanations
          </h4>
          <ul className="space-y-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-sm text-slate-700">
            {(match.match_reasons || []).map((reason, idx) => (
              <li key={idx}>• {reason}</li>
            ))}
          </ul>
        </div>

        {(breakdown.shared_institutions?.length > 0 ||
          breakdown.shared_companies?.length > 0) && (
          <div className="flex flex-wrap gap-2">
            {breakdown.shared_institutions?.map((inst) => (
              <Badge key={inst} color="emerald">
                Shared College: {inst}
              </Badge>
            ))}
            {breakdown.shared_companies?.map((comp) => (
              <Badge key={comp} color="emerald">
                Shared Company: {comp}
              </Badge>
            ))}
          </div>
        )}

        <div className="flex flex-wrap justify-between gap-2 border-t border-slate-100 pt-4">
          <div className="flex flex-wrap gap-2">
            {match.founder && (
              <Link to={`/founders/${match.founder.id}`} onClick={onClose}>
                <Button variant="secondary" size="sm">
                  Open Founder Profile
                </Button>
              </Link>
            )}
            <Link to={`/startups/${match.startup.id}`} onClick={onClose}>
              <Button variant="secondary" size="sm">
                Open Startup Details
              </Button>
            </Link>
          </div>
          <Button onClick={onClose} size="sm">
            Close
          </Button>
        </div>
      </div>
    </Modal>
  );
}
