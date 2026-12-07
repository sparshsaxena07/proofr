import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { Modal } from "../../components/common/Modal";
import { Button } from "../../components/ui/Button";
import { extractApiError } from "../../services/apiClient";
import { createFounder, updateFounder } from "../../services/foundersService";
import {
  cleanNullableString,
  isValidHttpUrl,
  RESEARCH_STATUSES,
} from "../../utils/formatters";

function toEducationRows(items) {
  if (!Array.isArray(items)) return [];
  return items.map((item) =>
    typeof item === "string"
      ? { institution: item, degree: "", year: "" }
      : {
          institution: item?.institution || "",
          degree: item?.degree || "",
          year: item?.year || "",
        }
  );
}

function toExperienceRows(items) {
  if (!Array.isArray(items)) return [];
  return items.map((item) =>
    typeof item === "string"
      ? { company: item, role: "", duration: "" }
      : {
          company: item?.company || "",
          role: item?.role || "",
          duration: item?.duration || "",
        }
  );
}

export function FounderFormModal({
  isOpen,
  onClose,
  initialData = null,
  startups = [],
  defaultStartupId = "",
  onSuccess,
}) {
  const isEdit = Boolean(initialData);

  const [form, setForm] = useState(() => ({
    startup_id: initialData?.startup_id || defaultStartupId || startups[0]?.id || "",
    name: initialData?.name || "",
    designation: initialData?.designation || "",
    linkedin_url: initialData?.linkedin_url || "",
    bio: initialData?.bio || "",
    skills: Array.isArray(initialData?.skills)
      ? initialData.skills.join(", ")
      : "",
    source_urls: Array.isArray(initialData?.source_urls)
      ? initialData.source_urls.join("\n")
      : "",
    research_status: initialData?.research_status || "pending",
  }));

  const [educationRows, setEducationRows] = useState(() =>
    toEducationRows(initialData?.education)
  );
  const [experienceRows, setExperienceRows] = useState(() =>
    toExperienceRows(initialData?.experience)
  );

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleChange = (field) => (event) => {
    setForm((prev) => ({ ...prev, [field]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError(null);

    if (!isEdit && !form.startup_id) {
      setError("Please select a startup for this founder.");
      return;
    }
    if (!form.name.trim()) {
      setError("Founder name is required.");
      return;
    }
    if (!isValidHttpUrl(form.linkedin_url)) {
      setError("LinkedIn URL must be a valid http:// or https:// URL.");
      return;
    }
    if (
      form.linkedin_url.trim() &&
      !form.linkedin_url.toLowerCase().includes("linkedin.com")
    ) {
      setError("Founder LinkedIn URL must point to a linkedin.com domain.");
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

    const parsedSkills = form.skills
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

    const cleanedEducation = educationRows
      .map((row) => ({
        institution: row.institution.trim(),
        degree: row.degree.trim(),
        year: row.year.trim(),
      }))
      .filter((row) => row.institution || row.degree || row.year);

    const cleanedExperience = experienceRows
      .map((row) => ({
        company: row.company.trim(),
        role: row.role.trim(),
        duration: row.duration.trim(),
      }))
      .filter((row) => row.company || row.role || row.duration);

    const sharedPayload = {
      name: form.name.trim(),
      designation: cleanNullableString(form.designation),
      linkedin_url: cleanNullableString(form.linkedin_url),
      bio: cleanNullableString(form.bio),
      education: cleanedEducation,
      experience: cleanedExperience,
      skills: parsedSkills,
      source_urls: parsedSources,
      research_status: form.research_status,
    };

    setSubmitting(true);
    try {
      const saved = isEdit
        ? await updateFounder(initialData.id, sharedPayload)
        : await createFounder({
            ...sharedPayload,
            startup_id: form.startup_id,
          });
      onSuccess(saved);
      onClose();
    } catch (err) {
      setError(extractApiError(err, "Failed to save founder."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={isEdit ? `Edit ${initialData.name}` : "Add Founder"}
      subtitle={
        isEdit
          ? "Enrich founder profile, background, and research status."
          : "Associate a new founder or leadership contact with a startup."
      }
      size="xl"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <ErrorBanner message={error} />

        <div className="grid gap-4 sm:grid-cols-2">
          {!isEdit && (
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-slate-700">
                Startup <span className="text-rose-600">*</span>
              </label>
              <select
                required
                value={form.startup_id}
                onChange={handleChange("startup_id")}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              >
                <option value="">Select startup...</option>
                {startups.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Full Name <span className="text-rose-600">*</span>
            </label>
            <input
              type="text"
              required
              value={form.name}
              onChange={handleChange("name")}
              placeholder="e.g., Harshil Mathur"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Designation
            </label>
            <input
              type="text"
              value={form.designation}
              onChange={handleChange("designation")}
              placeholder="e.g., Co-Founder & CEO"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Founder LinkedIn URL
            </label>
            <input
              type="url"
              value={form.linkedin_url}
              onChange={handleChange("linkedin_url")}
              placeholder="https://www.linkedin.com/in/..."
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
              Biography
            </label>
            <textarea
              rows={3}
              value={form.bio}
              onChange={handleChange("bio")}
              placeholder="Short background and key accomplishments..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Skills (comma-separated)
            </label>
            <input
              type="text"
              value={form.skills}
              onChange={handleChange("skills")}
              placeholder="Payments, B2B SaaS, Product Strategy"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div className="sm:col-span-2 space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-medium text-slate-700">
                Education
              </label>
              <Button
                variant="secondary"
                size="sm"
                onClick={() =>
                  setEducationRows((prev) => [
                    ...prev,
                    { institution: "", degree: "", year: "" },
                  ])
                }
              >
                <Plus className="h-3.5 w-3.5" />
                Add Education
              </Button>
            </div>
            {educationRows.map((row, idx) => (
              <div key={idx} className="grid gap-2 sm:grid-cols-7">
                <input
                  type="text"
                  placeholder="Institution"
                  value={row.institution}
                  onChange={(e) =>
                    setEducationRows((prev) =>
                      prev.map((item, i) =>
                        i === idx ? { ...item, institution: e.target.value } : item
                      )
                    )
                  }
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm sm:col-span-3"
                />
                <input
                  type="text"
                  placeholder="Degree / Field"
                  value={row.degree}
                  onChange={(e) =>
                    setEducationRows((prev) =>
                      prev.map((item, i) =>
                        i === idx ? { ...item, degree: e.target.value } : item
                      )
                    )
                  }
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm sm:col-span-2"
                />
                <input
                  type="text"
                  placeholder="Year"
                  value={row.year}
                  onChange={(e) =>
                    setEducationRows((prev) =>
                      prev.map((item, i) =>
                        i === idx ? { ...item, year: e.target.value } : item
                      )
                    )
                  }
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm sm:col-span-1"
                />
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label="Remove education row"
                  onClick={() =>
                    setEducationRows((prev) => prev.filter((_, i) => i !== idx))
                  }
                  className="text-rose-600"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            ))}
          </div>

          <div className="sm:col-span-2 space-y-2">
            <div className="flex items-center justify-between">
              <label className="text-xs font-medium text-slate-700">
                Previous Experience
              </label>
              <Button
                variant="secondary"
                size="sm"
                onClick={() =>
                  setExperienceRows((prev) => [
                    ...prev,
                    { company: "", role: "", duration: "" },
                  ])
                }
              >
                <Plus className="h-3.5 w-3.5" />
                Add Experience
              </Button>
            </div>
            {experienceRows.map((row, idx) => (
              <div key={idx} className="grid gap-2 sm:grid-cols-7">
                <input
                  type="text"
                  placeholder="Company"
                  value={row.company}
                  onChange={(e) =>
                    setExperienceRows((prev) =>
                      prev.map((item, i) =>
                        i === idx ? { ...item, company: e.target.value } : item
                      )
                    )
                  }
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm sm:col-span-3"
                />
                <input
                  type="text"
                  placeholder="Role"
                  value={row.role}
                  onChange={(e) =>
                    setExperienceRows((prev) =>
                      prev.map((item, i) =>
                        i === idx ? { ...item, role: e.target.value } : item
                      )
                    )
                  }
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm sm:col-span-2"
                />
                <input
                  type="text"
                  placeholder="Duration"
                  value={row.duration}
                  onChange={(e) =>
                    setExperienceRows((prev) =>
                      prev.map((item, i) =>
                        i === idx ? { ...item, duration: e.target.value } : item
                      )
                    )
                  }
                  className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm sm:col-span-1"
                />
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label="Remove experience row"
                  onClick={() =>
                    setExperienceRows((prev) => prev.filter((_, i) => i !== idx))
                  }
                  className="text-rose-600"
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            ))}
          </div>

          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs font-medium text-slate-700">
              Source URLs (one per line or comma-separated)
            </label>
            <textarea
              rows={2}
              value={form.source_urls}
              onChange={handleChange("source_urls")}
              placeholder="https://example.com/team"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
            />
          </div>
        </div>

        <div className="flex justify-end gap-2.5 border-t border-slate-100 pt-4">
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" loading={submitting}>
            {isEdit ? "Save Changes" : "Create Founder"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
