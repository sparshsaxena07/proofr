import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ExternalLink,
  Info,
  Mail,
  Plus,
  Search,
  ShieldCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Pagination } from "../components/common/Pagination";
import { Badge, EmailVerificationBadge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmailFormModal } from "../features/emails/EmailFormModal";
import { EmailVerifyModal } from "../features/emails/EmailVerifyModal";
import { extractApiError } from "../services/apiClient";
import { listFounderEmails, listFounders } from "../services/foundersService";
import { listStartups } from "../services/startupsService";
import { EMAIL_VERIFICATION_STATUSES } from "../utils/formatters";

export function EmailsPage() {
  const [founderPage, setFounderPage] = useState(1);
  const [founderMeta, setFounderMeta] = useState({
    total: 0,
    pages: 0,
    limit: 20,
  });
  const [founders, setFounders] = useState([]);
  const [allFounders, setAllFounders] = useState([]);
  const [startups, setStartups] = useState([]);
  const [emailRows, setEmailRows] = useState([]);

  const [selectedFounderId, setSelectedFounderId] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [addModalOpen, setAddModalOpen] = useState(false);
  const [verifyingEmail, setVerifyingEmail] = useState(null);

  const startupMap = useMemo(() => {
    const map = new Map();
    for (const s of startups) map.set(s.id, s);
    return map;
  }, [startups]);

  const founderMap = useMemo(() => {
    const map = new Map();
    for (const f of [...allFounders, ...founders]) map.set(f.id, f);
    return map;
  }, [allFounders, founders]);

  const loadEmails = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [startupsRes, allFoundersRes, pagedFoundersRes] = await Promise.all([
        listStartups({ page: 1, limit: 100 }),
        listFounders({ page: 1, limit: 100 }),
        selectedFounderId
          ? Promise.resolve(null)
          : listFounders({ page: founderPage, limit: 20 }),
      ]);

      setStartups(startupsRes.items || []);
      setAllFounders(allFoundersRes.items || []);

      const targetFounders = selectedFounderId
        ? (allFoundersRes.items || []).filter((f) => f.id === selectedFounderId)
        : pagedFoundersRes?.items || [];

      setFounders(targetFounders);
      if (pagedFoundersRes) {
        setFounderMeta({
          total: pagedFoundersRes.total,
          pages: pagedFoundersRes.pages,
          limit: pagedFoundersRes.limit,
        });
      } else {
        setFounderMeta({ total: targetFounders.length, pages: 1, limit: 20 });
      }

      const emailLists = await Promise.all(
        targetFounders.map(async (f) => {
          const items = await listFounderEmails(f.id);
          return items.map((email) => ({ ...email, founder: f }));
        })
      );
      setEmailRows(emailLists.flat());
    } catch (err) {
      setError(extractApiError(err, "Failed to load founder email records."));
    } finally {
      setLoading(false);
    }
  }, [founderPage, selectedFounderId]);

  useEffect(() => {
    loadEmails();
  }, [loadEmails]);

  const filteredRows = useMemo(() => {
    return emailRows.filter((row) => {
      if (statusFilter && row.verification?.status !== statusFilter) {
        return false;
      }
      if (search.trim()) {
        const term = search.trim().toLowerCase();
        const founderName = (row.founder?.name || "").toLowerCase();
        const startupName = (
          startupMap.get(row.founder?.startup_id)?.name || ""
        ).toLowerCase();
        if (
          !row.email.toLowerCase().includes(term) &&
          !founderName.includes(term) &&
          !startupName.includes(term)
        ) {
          return false;
        }
      }
      return true;
    });
  }, [emailRows, statusFilter, search, startupMap]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Email Database
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Manage discovered founder emails and track MX checks separately from mailbox verification.
          </p>
        </div>
        <Button
          onClick={() => setAddModalOpen(true)}
          disabled={allFounders.length === 0}
        >
          <Plus className="h-4 w-4" />
          Add Email
        </Button>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-900">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue-700" />
        <p>
          <strong>Verification Policy:</strong> Domain MX checks confirm only that
          a domain has mail-exchange DNS records. Proofr never treats{" "}
          <code>domain_mx_valid</code> as proof of individual mailbox existence.
        </p>
      </div>

      <Card padding="p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter email, founder, or startup..."
              className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <select
            value={selectedFounderId}
            onChange={(e) => {
              setSelectedFounderId(e.target.value);
              setFounderPage(1);
            }}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="">All founders (paged)</option>
            {allFounders.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          >
            <option value="">All verification statuses</option>
            {EMAIL_VERIFICATION_STATUSES.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </Card>

      <ErrorBanner message={error} onRetry={loadEmails} />

      <Card padding="p-0" className="overflow-hidden">
        {loading && emailRows.length === 0 ? (
          <LoadingSpinner label="Loading founder email records..." />
        ) : filteredRows.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Mail}
              title="No email records found"
              description={
                allFounders.length === 0
                  ? "Import or create founders first before adding email addresses."
                  : "Add a founder email manually or adjust your filters."
              }
              action={
                allFounders.length > 0 && (
                  <Button onClick={() => setAddModalOpen(true)}>
                    <Plus className="h-4 w-4" />
                    Add Email
                  </Button>
                )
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
                    <th className="px-4 py-3">Email Address</th>
                    <th className="px-4 py-3">Discovery Method</th>
                    <th className="px-4 py-3">Discovery Source</th>
                    <th className="px-4 py-3">Verification Status</th>
                    <th className="px-4 py-3">MX Check</th>
                    <th className="px-4 py-3">Mailbox Verified</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {filteredRows.map((row) => {
                    const founder = row.founder || founderMap.get(row.founder_id);
                    const startup = founder
                      ? startupMap.get(founder.startup_id)
                      : null;

                    return (
                      <tr key={row.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3.5 font-medium text-slate-900">
                          <Link
                            to={`/founders/${row.founder_id}`}
                            className="hover:underline"
                          >
                            {founder?.name || "Founder"}
                          </Link>
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">
                          {founder?.startup_id ? (
                            <Link
                              to={`/startups/${founder.startup_id}`}
                              className="hover:text-slate-900 hover:underline"
                            >
                              {startup?.name ||
                                `${founder.startup_id.slice(0, 8)}…`}
                            </Link>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="px-4 py-3.5 font-mono text-xs text-slate-900">
                          {row.email}
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">
                          {row.discovery?.method || "—"}
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">
                          {row.discovery?.source_url ? (
                            <a
                              href={row.discovery.source_url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-xs hover:underline"
                            >
                              Source
                              <ExternalLink className="h-3 w-3" />
                            </a>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td className="px-4 py-3.5">
                          <EmailVerificationBadge
                            status={row.verification?.status}
                          />
                        </td>
                        <td className="px-4 py-3.5 text-xs text-slate-600">
                          {row.verification?.domain_mx_checked
                            ? row.verification?.has_mx_records
                              ? "Checked (MX found)"
                              : "Checked (No MX)"
                            : "Not checked"}
                        </td>
                        <td className="px-4 py-3.5">
                          {row.verification?.mailbox_verified ? (
                            <Badge color="emerald">Verified</Badge>
                          ) : (
                            <Badge color="slate">Not Verified</Badge>
                          )}
                        </td>
                        <td className="px-4 py-3.5 text-right">
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => setVerifyingEmail(row)}
                          >
                            <ShieldCheck className="h-3.5 w-3.5" />
                            Verify
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            {!selectedFounderId && (
              <Pagination
                page={founderPage}
                limit={founderMeta.limit}
                total={founderMeta.total}
                pages={founderMeta.pages}
                onPageChange={setFounderPage}
              />
            )}
          </>
        )}
      </Card>

      {addModalOpen && (
        <EmailFormModal
          isOpen={addModalOpen}
          onClose={() => setAddModalOpen(false)}
          founders={allFounders}
          defaultFounderId={selectedFounderId}
          onSuccess={loadEmails}
        />
      )}

      {verifyingEmail && (
        <EmailVerifyModal
          isOpen={Boolean(verifyingEmail)}
          onClose={() => setVerifyingEmail(null)}
          emailRecord={verifyingEmail}
          onSuccess={loadEmails}
        />
      )}
    </div>
  );
}
