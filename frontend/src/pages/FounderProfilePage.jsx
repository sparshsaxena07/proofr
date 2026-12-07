import { useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  ExternalLink,
  Mail,
  Pencil,
  Plus,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ConfirmDialog } from "../components/common/ConfirmDialog";
import { EmptyState } from "../components/common/EmptyState";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import {
  Badge,
  EmailVerificationBadge,
  ResearchStatusBadge,
} from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardHeader } from "../components/ui/Card";
import { CompletenessBar } from "../components/ui/CompletenessBar";
import { EmailFormModal } from "../features/emails/EmailFormModal";
import { EmailVerifyModal } from "../features/emails/EmailVerifyModal";
import { GeneratedEmailModal } from "../features/emails/GeneratedEmailModal";
import { FounderFormModal } from "../features/founders/FounderFormModal";
import { extractApiError } from "../services/apiClient";
import { deleteFounder, getFounder } from "../services/foundersService";
import { formatDateTime, formatFieldLabel } from "../utils/formatters";

export function FounderProfilePage() {
  const { founderId } = useParams();
  const navigate = useNavigate();

  const [founder, setFounder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [editOpen, setEditOpen] = useState(false);
  const [addEmailOpen, setAddEmailOpen] = useState(false);
  const [verifyingEmail, setVerifyingEmail] = useState(null);
  const [generateEmailOpen, setGenerateEmailOpen] = useState(false);

  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState(null);

  const loadFounder = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const detail = await getFounder(founderId);
      setFounder(detail);
    } catch (err) {
      setError(extractApiError(err, "Failed to load founder profile."));
    } finally {
      setLoading(false);
    }
  }, [founderId]);

  useEffect(() => {
    loadFounder();
  }, [loadFounder]);

  const handleDelete = async () => {
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteFounder(founderId);
      navigate("/founders");
    } catch (err) {
      setDeleteError(extractApiError(err, "Failed to delete founder."));
    } finally {
      setDeleting(false);
    }
  };

  if (loading && !founder) {
    return <LoadingSpinner label="Loading founder profile..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <Link
          to="/founders"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Founders
        </Link>
      </div>

      <ErrorBanner message={error} onRetry={loadFounder} />

      {founder && (
        <>
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex flex-wrap items-center gap-3">
                <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
                  {founder.name}
                </h1>
                <ResearchStatusBadge status={founder.research_status} />
              </div>
              <p className="mt-1 text-sm text-slate-500">
                {founder.designation || "Designation pending"}
                {founder.startup ? ` at ${founder.startup.name}` : ""}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button onClick={() => setGenerateEmailOpen(true)}>
                <Mail className="h-4 w-4" />
                Generate Email
              </Button>
              <Button variant="secondary" onClick={() => setEditOpen(true)}>
                <Pencil className="h-4 w-4" />
                Edit Profile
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
            {/* Personal Information & Bio */}
            <Card className="lg:col-span-2">
              <CardHeader title="Personal Information & Biography" />
              <dl className="grid gap-4 text-sm sm:grid-cols-2">
                <div>
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Full Name
                  </dt>
                  <dd className="mt-1 font-medium text-slate-900">
                    {founder.name}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Designation
                  </dt>
                  <dd className="mt-1 text-slate-800">
                    {founder.designation || "—"}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    LinkedIn Profile
                  </dt>
                  <dd className="mt-1">
                    {founder.linkedin_url ? (
                      <a
                        href={founder.linkedin_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-slate-900 underline"
                      >
                        {founder.linkedin_url}
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    ) : (
                      <span className="text-slate-500">Not recorded</span>
                    )}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Biography
                  </dt>
                  <dd className="mt-1 whitespace-pre-line text-slate-700">
                    {founder.bio || "No biography recorded yet."}
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Skills
                  </dt>
                  <dd className="mt-1.5 flex flex-wrap gap-1.5">
                    {founder.skills && founder.skills.length > 0 ? (
                      founder.skills.map((skill) => (
                        <Badge key={skill} color="slate">
                          {skill}
                        </Badge>
                      ))
                    ) : (
                      <span className="text-slate-500">None recorded</span>
                    )}
                  </dd>
                </div>
              </dl>
            </Card>

            {/* Startup Info + Missing Information */}
            <div className="space-y-6">
              <Card>
                <CardHeader title="Startup Information" />
                {founder.startup ? (
                  <dl className="space-y-2.5 text-sm">
                    <div>
                      <dt className="text-xs text-slate-400">Company</dt>
                      <dd className="font-medium text-slate-900">
                        <Link
                          to={`/startups/${founder.startup.id}`}
                          className="hover:underline"
                        >
                          {founder.startup.name} →
                        </Link>
                      </dd>
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <dt className="text-xs text-slate-400">Industry</dt>
                        <dd className="text-slate-700">
                          {founder.startup.industry || "—"}
                        </dd>
                      </div>
                      <div>
                        <dt className="text-xs text-slate-400">Batch</dt>
                        <dd className="text-slate-700">
                          {founder.startup.batch || "—"}
                        </dd>
                      </div>
                    </div>
                    <div>
                      <dt className="text-xs text-slate-400">Location</dt>
                      <dd className="text-slate-700">
                        {founder.startup.location || "—"}
                      </dd>
                    </div>
                  </dl>
                ) : (
                  <p className="text-sm text-slate-500">Startup summary unavailable.</p>
                )}
              </Card>

              <Card>
                <CardHeader title="Research & Missing Information" />
                <div className="space-y-3 text-sm">
                  <div>
                    <p className="mb-1 text-xs font-medium uppercase tracking-wider text-slate-400">
                      Completeness
                    </p>
                    <CompletenessBar score={founder.completeness_score} />
                  </div>
                  <div>
                    <p className="mb-1.5 text-xs font-medium uppercase tracking-wider text-slate-400">
                      Missing Information
                    </p>
                    {founder.missing_fields.length === 0 ? (
                      <Badge color="emerald">Profile complete</Badge>
                    ) : (
                      <div className="flex flex-wrap gap-1.5">
                        {founder.missing_fields.map((field) => (
                          <Badge key={field} color="amber">
                            {formatFieldLabel(field)}
                          </Badge>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className="border-t border-slate-100 pt-2.5 text-xs text-slate-500">
                    <p>Updated: {formatDateTime(founder.updated_at)}</p>
                  </div>
                </div>
              </Card>
            </div>
          </div>

          {/* Education, Experience, Source URLs */}
          <div className="grid gap-6 lg:grid-cols-3">
            <Card>
              <CardHeader title="Education" />
              {founder.education && founder.education.length > 0 ? (
                <ul className="space-y-3 text-sm">
                  {founder.education.map((edu, idx) => (
                    <li
                      key={idx}
                      className="rounded-lg border border-slate-100 bg-slate-50 p-3"
                    >
                      {typeof edu === "string" ? (
                        <p className="font-medium text-slate-800">{edu}</p>
                      ) : (
                        <>
                          <p className="font-medium text-slate-900">
                            {edu.institution || "Institution"}
                          </p>
                          <p className="text-xs text-slate-600">
                            {[edu.degree, edu.year].filter(Boolean).join(" · ") ||
                              "—"}
                          </p>
                        </>
                      )}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-slate-500">No education recorded.</p>
              )}
            </Card>

            <Card>
              <CardHeader title="Previous Experience" />
              {founder.experience && founder.experience.length > 0 ? (
                <ul className="space-y-3 text-sm">
                  {founder.experience.map((exp, idx) => (
                    <li
                      key={idx}
                      className="rounded-lg border border-slate-100 bg-slate-50 p-3"
                    >
                      {typeof exp === "string" ? (
                        <p className="font-medium text-slate-800">{exp}</p>
                      ) : (
                        <>
                          <p className="font-medium text-slate-900">
                            {exp.company || "Company"}
                          </p>
                          <p className="text-xs text-slate-600">
                            {[exp.role, exp.duration]
                              .filter(Boolean)
                              .join(" · ") || "—"}
                          </p>
                        </>
                      )}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-slate-500">
                  No previous experience recorded.
                </p>
              )}
            </Card>

            <Card>
              <CardHeader title="Source URLs" />
              {founder.source_urls && founder.source_urls.length > 0 ? (
                <ul className="space-y-2 text-xs">
                  {founder.source_urls.map((url) => (
                    <li key={url}>
                      <a
                        href={url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 break-all text-slate-700 underline hover:text-slate-900"
                      >
                        {url}
                        <ExternalLink className="h-3 w-3 shrink-0" />
                      </a>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-slate-500">No source URLs recorded.</p>
              )}
            </Card>
          </div>

          {/* Email Addresses */}
          <Card padding="p-0" className="overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  Email Addresses ({founder.emails.length})
                </h2>
                <p className="text-sm text-slate-500">
                  Discovery provenance and verification status are tracked separately.
                </p>
              </div>
              <Button size="sm" onClick={() => setAddEmailOpen(true)}>
                <Plus className="h-4 w-4" />
                Add Email
              </Button>
            </div>

            {founder.emails.length === 0 ? (
              <div className="p-6">
                <EmptyState
                  icon={Mail}
                  title="No email addresses recorded"
                  description="Manually add a verified or discovered email address for this founder."
                  action={
                    <Button size="sm" onClick={() => setAddEmailOpen(true)}>
                      Add Email
                    </Button>
                  }
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Email</th>
                      <th className="px-4 py-3">Discovery Method</th>
                      <th className="px-4 py-3">Verification Status</th>
                      <th className="px-4 py-3">MX Check</th>
                      <th className="px-4 py-3">Mailbox Verified</th>
                      <th className="px-4 py-3">Notes</th>
                      <th className="px-4 py-3 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {founder.emails.map((item) => (
                      <tr key={item.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3.5 font-mono text-xs font-medium text-slate-900">
                          {item.email}
                        </td>
                        <td className="px-4 py-3.5 text-slate-600">
                          {item.discovery?.method || "—"}
                        </td>
                        <td className="px-4 py-3.5">
                          <EmailVerificationBadge
                            status={item.verification?.status}
                          />
                        </td>
                        <td className="px-4 py-3.5 text-xs text-slate-600">
                          {item.verification?.domain_mx_checked
                            ? item.verification?.has_mx_records
                              ? "Checked (MX found)"
                              : "Checked (No MX)"
                            : "Not checked"}
                        </td>
                        <td className="px-4 py-3.5">
                          {item.verification?.mailbox_verified ? (
                            <Badge color="emerald">Verified</Badge>
                          ) : (
                            <Badge color="slate">Not Verified</Badge>
                          )}
                        </td>
                        <td className="max-w-xs truncate px-4 py-3.5 text-xs text-slate-500">
                          {item.verification?.notes || "—"}
                        </td>
                        <td className="px-4 py-3.5 text-right">
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => setVerifyingEmail(item)}
                          >
                            <ShieldCheck className="h-3.5 w-3.5" />
                            Verify
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          {editOpen && (
            <FounderFormModal
              isOpen={editOpen}
              onClose={() => setEditOpen(false)}
              initialData={founder}
              onSuccess={loadFounder}
            />
          )}

          {addEmailOpen && (
            <EmailFormModal
              isOpen={addEmailOpen}
              onClose={() => setAddEmailOpen(false)}
              defaultFounderId={founder.id}
              onSuccess={loadFounder}
            />
          )}

          {verifyingEmail && (
            <EmailVerifyModal
              isOpen={Boolean(verifyingEmail)}
              onClose={() => setVerifyingEmail(null)}
              emailRecord={verifyingEmail}
              onSuccess={loadFounder}
            />
          )}

          {generateEmailOpen && (
            <GeneratedEmailModal
              isOpen={generateEmailOpen}
              onClose={() => setGenerateEmailOpen(false)}
              founderId={founder.id}
              founderName={founder.name}
              founderEmails={founder.emails || []}
            />
          )}

          <ConfirmDialog
            isOpen={deleteOpen}
            onClose={() => setDeleteOpen(false)}
            onConfirm={handleDelete}
            title="Delete Founder"
            message={`Delete "${founder.name}"? Founders referenced by outreach history are protected and cannot be deleted.`}
            loading={deleting}
            error={deleteError}
          />
        </>
      )}
    </div>
  );
}
