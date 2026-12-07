import { useState } from "react";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { Modal } from "../../components/common/Modal";
import { Button } from "../../components/ui/Button";
import { extractApiError } from "../../services/apiClient";
import { updateFounderEmail } from "../../services/foundersService";
import {
  cleanNullableString,
  EMAIL_VERIFICATION_STATUSES,
} from "../../utils/formatters";

export function EmailVerifyModal({ isOpen, onClose, emailRecord, onSuccess }) {
  const [form, setForm] = useState(() => ({
    verification_status: emailRecord?.verification?.status || "unverified",
    domain_mx_checked: Boolean(emailRecord?.verification?.domain_mx_checked),
    has_mx_records:
      emailRecord?.verification?.has_mx_records === true
        ? "true"
        : emailRecord?.verification?.has_mx_records === false
        ? "false"
        : "",
    mailbox_verified: Boolean(emailRecord?.verification?.mailbox_verified),
    is_catch_all:
      emailRecord?.verification?.is_catch_all === true
        ? "true"
        : emailRecord?.verification?.is_catch_all === false
        ? "false"
        : "",
    verification_notes: emailRecord?.verification?.notes || "",
  }));

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleChange = (field) => (event) => {
    const value =
      event.target.type === "checkbox"
        ? event.target.checked
        : event.target.value;
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);

    if (form.verification_status === "domain_mx_valid" && form.mailbox_verified) {
      setError(
        "Domain MX validation never proves mailbox existence. Uncheck Mailbox Verified or choose Mailbox Verified status."
      );
      return;
    }

    setSubmitting(true);
    try {
      const updated = await updateFounderEmail(
        emailRecord.founder_id,
        emailRecord.id,
        {
          verification_status: form.verification_status,
          domain_mx_checked: form.domain_mx_checked,
          has_mx_records:
            form.has_mx_records === ""
              ? null
              : form.has_mx_records === "true",
          mailbox_verified: form.mailbox_verified,
          is_catch_all:
            form.is_catch_all === "" ? null : form.is_catch_all === "true",
          verification_notes: cleanNullableString(form.verification_notes),
        }
      );
      onSuccess(updated);
      onClose();
    } catch (err) {
      setError(extractApiError(err, "Failed to update verification status."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Update Email Verification"
      subtitle={emailRecord?.email}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-800">
          MX records only confirm the domain accepts mail. Never mark{" "}
          <strong>Mailbox Verified</strong> based solely on DNS/MX checks.
        </div>

        <ErrorBanner message={error} />

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Verification Status
            </label>
            <select
              value={form.verification_status}
              onChange={handleChange("verification_status")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              {EMAIL_VERIFICATION_STATUSES.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Has MX Records
            </label>
            <select
              value={form.has_mx_records}
              onChange={handleChange("has_mx_records")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              <option value="">Unknown / Not checked</option>
              <option value="true">Yes</option>
              <option value="false">No</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Catch-All Domain
            </label>
            <select
              value={form.is_catch_all}
              onChange={handleChange("is_catch_all")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              <option value="">Unknown</option>
              <option value="true">Yes (Catch-all)</option>
              <option value="false">No</option>
            </select>
          </div>
        </div>

        <div className="flex flex-wrap gap-6 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm">
          <label className="inline-flex items-center gap-2 text-slate-700">
            <input
              type="checkbox"
              checked={form.domain_mx_checked}
              onChange={handleChange("domain_mx_checked")}
              className="h-4 w-4 rounded border-slate-300"
            />
            Domain MX Checked
          </label>
          <label className="inline-flex items-center gap-2 text-slate-700">
            <input
              type="checkbox"
              checked={form.mailbox_verified}
              onChange={handleChange("mailbox_verified")}
              className="h-4 w-4 rounded border-slate-300"
            />
            Mailbox Verified
          </label>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">
            Verification Notes
          </label>
          <textarea
            rows={2}
            value={form.verification_notes}
            onChange={handleChange("verification_notes")}
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />
        </div>

        <div className="flex justify-end gap-2.5 border-t border-slate-100 pt-4">
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            Update Verification
          </Button>
        </div>
      </form>
    </Modal>
  );
}
