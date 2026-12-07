import { useState } from "react";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { Modal } from "../../components/common/Modal";
import { Button } from "../../components/ui/Button";
import { extractApiError } from "../../services/apiClient";
import { addFounderEmail } from "../../services/foundersService";
import {
  cleanNullableString,
  DISCOVERY_METHODS,
  EMAIL_VERIFICATION_STATUSES,
  isValidEmail,
  isValidHttpUrl,
} from "../../utils/formatters";

export function EmailFormModal({
  isOpen,
  onClose,
  founders = [],
  defaultFounderId = "",
  onSuccess,
}) {
  const [form, setForm] = useState(() => ({
    founder_id: defaultFounderId || founders[0]?.id || "",
    email: "",
    discovery_method: "manual_research",
    discovery_source_url: "",
    verification_status: "unverified",
    domain_mx_checked: false,
    has_mx_records: "",
    mailbox_verified: false,
    is_catch_all: "",
    verification_notes: "",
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

    if (!form.founder_id) {
      setError("Please select a founder.");
      return;
    }
    if (!isValidEmail(form.email)) {
      setError("Please enter a valid email address.");
      return;
    }
    if (!isValidHttpUrl(form.discovery_source_url)) {
      setError("Discovery source URL must start with http:// or https://.");
      return;
    }
    if (form.verification_status === "domain_mx_valid" && form.mailbox_verified) {
      setError(
        "DNS/MX validation does not prove mailbox existence. Mailbox Verified must remain unchecked for Domain MX Only."
      );
      return;
    }

    const payload = {
      email: form.email.trim(),
      discovery_method: form.discovery_method,
      discovery_source_url: cleanNullableString(form.discovery_source_url),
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
    };

    setSubmitting(true);
    try {
      const created = await addFounderEmail(form.founder_id, payload);
      onSuccess(created);
      onClose();
    } catch (err) {
      setError(extractApiError(err, "Failed to add founder email."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Add Founder Email"
      subtitle="Discovery provenance and verification state are tracked separately."
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <ErrorBanner message={error} />

        {!defaultFounderId && (
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Founder <span className="text-rose-600">*</span>
            </label>
            <select
              required
              value={form.founder_id}
              onChange={handleChange("founder_id")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              <option value="">Select founder...</option>
              {founders.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.name}
                </option>
              ))}
            </select>
          </div>
        )}

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-700">
            Email Address <span className="text-rose-600">*</span>
          </label>
          <input
            type="email"
            required
            value={form.email}
            onChange={handleChange("email")}
            placeholder="founder@company.com"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Discovery Method
            </label>
            <select
              value={form.discovery_method}
              onChange={handleChange("discovery_method")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              {DISCOVERY_METHODS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Discovery Source URL
            </label>
            <input
              type="url"
              value={form.discovery_source_url}
              onChange={handleChange("discovery_source_url")}
              placeholder="https://company.com/team"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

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
              MX Records Found
            </label>
            <select
              value={form.has_mx_records}
              onChange={handleChange("has_mx_records")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              <option value="">Not checked</option>
              <option value="true">Yes (MX records exist)</option>
              <option value="false">No MX records</option>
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
            Mailbox Verified (not MX-only)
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
            placeholder="Notes on how the address was found or checked..."
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
          />
        </div>

        <div className="flex justify-end gap-2.5 border-t border-slate-100 pt-4">
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            Save Email
          </Button>
        </div>
      </form>
    </Modal>
  );
}
