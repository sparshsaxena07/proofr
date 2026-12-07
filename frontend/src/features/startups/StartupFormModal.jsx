import { useState } from "react";
import { Modal } from "../../components/common/Modal";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { Button } from "../../components/ui/Button";
import { extractApiError } from "../../services/apiClient";
import { createStartup, updateStartup } from "../../services/startupsService";
import {
  cleanNullableString,
  isValidHttpUrl,
  RESEARCH_STATUSES,
} from "../../utils/formatters";

export function StartupFormModal({ isOpen, onClose, initialData = null, onSuccess }) {
  const isEdit = Boolean(initialData);

  const [form, setForm] = useState(() => ({
    name: initialData?.name || "",
    website: initialData?.website || "",
    company_linkedin_url: initialData?.company_linkedin_url || "",
    industry: initialData?.industry || "",
    location: initialData?.location || "",
    batch: initialData?.batch || "",
    description: initialData?.description || "",
    source_urls: Array.isArray(initialData?.source_urls)
      ? initialData.source_urls.join("\n")
      : "",
    research_status: initialData?.research_status || "pending",
  }));

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleChange = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);

    if (!form.name.trim()) {
      setError("Startup name is required.");
      return;
    }
    if (!isValidHttpUrl(form.website)) {
      setError("Website must be a valid http:// or https:// URL.");
      return;
    }
    if (!isValidHttpUrl(form.company_linkedin_url)) {
      setError("Company LinkedIn URL must be a valid http:// or https:// URL.");
      return;
    }

    const parsedSources = form.source_urls
      .split(/[\n,]+/)
      .map((item) => item.trim())
      .filter(Boolean);

    for (const url of parsedSources) {
      if (!isValidHttpUrl(url)) {
        setError(`Invalid source URL: "${url}". Must start with http:// or https://.`);
        return;
      }
    }

    const payload = {
      name: form.name.trim(),
      website: cleanNullableString(form.website),
      company_linkedin_url: cleanNullableString(form.company_linkedin_url),
      industry: cleanNullableString(form.industry),
      location: cleanNullableString(form.location),
      batch: cleanNullableString(form.batch),
      description: cleanNullableString(form.description),
      source_urls: parsedSources,
      research_status: form.research_status,
    };

    setSubmitting(true);
    try {
      const saved = isEdit
        ? await updateStartup(initialData.id, payload)
        : await createStartup(payload);
      onSuccess(saved);
      onClose();
    } catch (err) {
      setError(extractApiError(err, "Failed to save startup."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? `Edit ${initialData.name}` : "Add Startup"}
      subtitle={
        isEdit
          ? "Update enrichment fields and research status."
          : "Create a new startup record in Proofr."
      }
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <ErrorBanner message={error} />

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Startup Name <span className="text-rose-600">*</span>
            </label>
            <input
              type="text"
              required
              value={form.name}
              onChange={handleChange("name")}
              placeholder="e.g., Razorpay"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Official Website
            </label>
            <input
              type="url"
              value={form.website}
              onChange={handleChange("website")}
              placeholder="https://example.com"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Company LinkedIn URL
            </label>
            <input
              type="url"
              value={form.company_linkedin_url}
              onChange={handleChange("company_linkedin_url")}
              placeholder="https://www.linkedin.com/company/..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Industry
            </label>
            <input
              type="text"
              value={form.industry}
              onChange={handleChange("industry")}
              placeholder="e.g., Fintech, Developer Tools"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Location
            </label>
            <input
              type="text"
              value={form.location}
              onChange={handleChange("location")}
              placeholder="e.g., Bengaluru"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Accelerator Batch
            </label>
            <input
              type="text"
              value={form.batch}
              onChange={handleChange("batch")}
              placeholder="e.g., YC W24, Surge 08"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Research Status
            </label>
            <select
              value={form.research_status}
              onChange={handleChange("research_status")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            >
              {RESEARCH_STATUSES.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Short Description
            </label>
            <textarea
              rows={3}
              value={form.description}
              onChange={handleChange("description")}
              placeholder="Concise summary of what the startup builds..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Source URLs (one per line or comma-separated)
            </label>
            <textarea
              rows={2}
              value={form.source_urls}
              onChange={handleChange("source_urls")}
              placeholder="https://example.com/about"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>
        </div>

        <div className="flex justify-end gap-2.5 border-t border-slate-100 pt-4">
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            {isEdit ? "Save Changes" : "Create Startup"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
