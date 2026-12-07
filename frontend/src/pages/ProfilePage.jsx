import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Plus, Save, Trash2 } from "lucide-react";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardHeader } from "../components/ui/Card";
import { ExtractionReviewPanel } from "../features/profile/ExtractionReviewPanel";
import { ResumeUploadCard } from "../features/profile/ResumeUploadCard";
import { extractApiError } from "../services/apiClient";
import {
  createProfile,
  extractResume,
  getProfile,
  updateProfile,
  uploadResume,
} from "../services/profileService";
import {
  cleanNullableString,
  isValidEmail,
  isValidHttpUrl,
} from "../utils/formatters";

const EMPTY_FORM = {
  full_name: "",
  email: "",
  phone: "",
  headline: "",
  bio: "",
  education: [],
  experience: [],
  skills: "",
  projects: [],
  certifications: "",
  interests: "",
  career_goals: "",
  target_industries: "",
  target_roles: "",
  target_locations: "",
  linkedin_url: "",
  portfolio_url: "",
  github_url: "",
  leetcode_url: "",
  codeforces_url: "",
  other_links: "",
};

function profileToForm(profile) {
  if (!profile) return { ...EMPTY_FORM };
  return {
    full_name: profile.full_name || "",
    email: profile.email || "",
    phone: profile.phone || "",
    headline: profile.headline || "",
    bio: profile.bio || "",
    education: (profile.education || []).map((e) => ({
      institution: e.institution || "",
      degree: e.degree || "",
      graduation_year: e.graduation_year || "",
    })),
    experience: (profile.experience || []).map((e) => ({
      company: e.company || "",
      role: e.role || "",
      duration: e.duration || "",
      description: e.description || "",
    })),
    skills: Array.isArray(profile.skills) ? profile.skills.join(", ") : "",
    projects: (profile.projects || []).map((p) => ({
      name: p.name || "",
      description: p.description || "",
      url: p.url || "",
      technologies: Array.isArray(p.technologies)
        ? p.technologies.join(", ")
        : "",
    })),
    certifications: Array.isArray(profile.certifications)
      ? profile.certifications.join(", ")
      : "",
    interests: Array.isArray(profile.interests)
      ? profile.interests.join(", ")
      : "",
    career_goals: profile.career_goals || "",
    target_industries: Array.isArray(profile.target_industries)
      ? profile.target_industries.join(", ")
      : "",
    target_roles: Array.isArray(profile.target_roles)
      ? profile.target_roles.join(", ")
      : "",
    target_locations: Array.isArray(profile.target_locations)
      ? profile.target_locations.join(", ")
      : "",
    linkedin_url: profile.linkedin_url || "",
    portfolio_url: profile.portfolio_url || "",
    github_url: profile.github_url || "",
    leetcode_url: profile.leetcode_url || "",
    codeforces_url: profile.codeforces_url || "",
    other_links: Array.isArray(profile.other_links)
      ? profile.other_links.join(", ")
      : "",
  };
}

function splitCommaList(value) {
  return String(value || "")
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

export function ProfilePage() {
  const [savedProfile, setSavedProfile] = useState(null);
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [fieldSources, setFieldSources] = useState({});

  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  const [pendingResume, setPendingResume] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploadError, setUploadError] = useState(null);

  const [extracting, setExtracting] = useState(false);
  const [extractError, setExtractError] = useState(null);
  const [extractedData, setExtractedData] = useState(null);

  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [saveSuccess, setSaveSuccess] = useState(false);

  const loadProfileData = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const profile = await getProfile();
      setSavedProfile(profile);
      setForm(profileToForm(profile));
      const initialSources = {};
      if (profile) {
        for (const key of Object.keys(EMPTY_FORM)) {
          initialSources[key] = "saved";
        }
      }
      setFieldSources(initialSources);
    } catch (err) {
      setLoadError(extractApiError(err, "Failed to load user profile."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadProfileData();
  }, [loadProfileData]);

  const applyExtractedToForm = (extracted, { overwriteExisting = false } = {}) => {
    const nextSources = {};
    setForm((prev) => {
      const next = { ...prev };

      const applyScalar = (key, value) => {
        if (!value) return;
        if (overwriteExisting || !String(prev[key] || "").trim()) {
          next[key] = value;
          nextSources[key] = "extracted";
        }
      };

      applyScalar("full_name", extracted.full_name);
      applyScalar("email", extracted.email);
      applyScalar("phone", extracted.phone);
      applyScalar("linkedin_url", extracted.linkedin_url);
      applyScalar("portfolio_url", extracted.portfolio_url);
      applyScalar("github_url", extracted.github_url);
      applyScalar("leetcode_url", extracted.leetcode_url);
      applyScalar("codeforces_url", extracted.codeforces_url);
      if (extracted.other_links?.length > 0) {
        applyScalar("other_links", extracted.other_links.join(", "));
      }

      if (
        extracted.education?.length > 0 &&
        (overwriteExisting || prev.education.length === 0)
      ) {
        next.education = extracted.education.map((e) => ({
          institution: e.institution || "",
          degree: e.degree || "",
          graduation_year: e.graduation_year || "",
        }));
        nextSources.education = "extracted";
      }

      if (
        extracted.experience?.length > 0 &&
        (overwriteExisting || prev.experience.length === 0)
      ) {
        next.experience = extracted.experience.map((e) => ({
          company: e.company || "",
          role: e.role || "",
          duration: e.duration || "",
          description: e.description || "",
        }));
        nextSources.experience = "extracted";
      }

      if (
        extracted.skills?.length > 0 &&
        (overwriteExisting || !prev.skills.trim())
      ) {
        next.skills = extracted.skills.join(", ");
        nextSources.skills = "extracted";
      }

      if (
        extracted.projects?.length > 0 &&
        (overwriteExisting || prev.projects.length === 0)
      ) {
        next.projects = extracted.projects.map((p) => ({
          name: p.name || "",
          description: p.description || "",
          url: p.url || "",
          technologies: Array.isArray(p.technologies)
            ? p.technologies.join(", ")
            : "",
        }));
        nextSources.projects = "extracted";
      }

      if (
        extracted.certifications?.length > 0 &&
        (overwriteExisting || !prev.certifications.trim())
      ) {
        next.certifications = extracted.certifications.join(", ");
        nextSources.certifications = "extracted";
      }

      return next;
    });

    setFieldSources((prev) => ({ ...prev, ...nextSources }));
  };

  const runExtraction = async (storedFilename) => {
    setExtracting(true);
    setExtractError(null);
    try {
      const extracted = await extractResume(storedFilename);
      setExtractedData(extracted);
      applyExtractedToForm(extracted, { overwriteExisting: !savedProfile });
    } catch (err) {
      setExtractError(extractApiError(err, "Resume extraction failed."));
    } finally {
      setExtracting(false);
    }
  };

  const handleUploadAndExtract = async (file) => {
    setUploading(true);
    setUploadProgress(0);
    setUploadError(null);
    setExtractError(null);
    setSaveSuccess(false);

    try {
      const uploaded = await uploadResume(file, setUploadProgress);
      setPendingResume(uploaded);
      if (savedProfile) {
        setSavedProfile((prev) => (prev ? { ...prev, resume: uploaded } : prev));
      }
      setUploading(false);
      await runExtraction(uploaded.stored_filename);
    } catch (err) {
      setUploading(false);
      setUploadError(extractApiError(err, "Resume upload failed."));
    }
  };

  const handleUseSingleExtractedField = (key) => {
    if (!extractedData) return;
    const partial = { [key]: extractedData[key] };
    applyExtractedToForm(partial, { overwriteExisting: true });
  };

  const updateScalarField = (field) => (event) => {
    const value = event.target.value;
    setSaveSuccess(false);
    setForm((prev) => ({ ...prev, [field]: value }));
    setFieldSources((prev) => ({ ...prev, [field]: "edited" }));
  };

  const renderFieldOriginBadge = (key) => {
    const origin = fieldSources[key];
    if (origin === "extracted") {
      return <Badge color="blue">Extracted (Review)</Badge>;
    }
    if (origin === "edited") {
      return <Badge color="amber">Edited (Unsaved)</Badge>;
    }
    if (origin === "saved" && savedProfile) {
      return <Badge color="emerald">Saved</Badge>;
    }
    return null;
  };

  const handleSaveProfile = async (event) => {
    event.preventDefault();
    setSaveError(null);
    setSaveSuccess(false);

    if (!form.full_name.trim()) {
      setSaveError("Full name is required.");
      return;
    }
    if (!isValidEmail(form.email)) {
      setSaveError("Please enter a valid email address.");
      return;
    }
    if (!isValidHttpUrl(form.linkedin_url)) {
      setSaveError("LinkedIn URL must start with http:// or https://.");
      return;
    }
    if (!isValidHttpUrl(form.portfolio_url)) {
      setSaveError("Portfolio / GitHub URL must start with http:// or https://.");
      return;
    }

    const payload = {
      full_name: form.full_name.trim(),
      email: form.email.trim(),
      phone: cleanNullableString(form.phone),
      headline: cleanNullableString(form.headline),
      bio: cleanNullableString(form.bio),
      education: form.education
        .map((e) => ({
          institution: e.institution.trim(),
          degree: e.degree.trim(),
          graduation_year: e.graduation_year.trim(),
        }))
        .filter((e) => e.institution || e.degree || e.graduation_year),
      experience: form.experience
        .map((e) => ({
          company: e.company.trim(),
          role: e.role.trim(),
          duration: e.duration.trim(),
          description: e.description.trim(),
        }))
        .filter((e) => e.company || e.role || e.duration || e.description),
      skills: splitCommaList(form.skills),
      projects: form.projects
        .map((p) => ({
          name: p.name.trim(),
          description: p.description.trim(),
          url: p.url.trim(),
          technologies: splitCommaList(p.technologies),
        }))
        .filter((p) => p.name || p.description || p.url),
      certifications: splitCommaList(form.certifications),
      interests: splitCommaList(form.interests),
      career_goals: cleanNullableString(form.career_goals),
      target_industries: splitCommaList(form.target_industries),
      target_roles: splitCommaList(form.target_roles),
      target_locations: splitCommaList(form.target_locations),
      linkedin_url: cleanNullableString(form.linkedin_url),
      portfolio_url: cleanNullableString(form.portfolio_url),
      github_url: cleanNullableString(form.github_url),
      leetcode_url: cleanNullableString(form.leetcode_url),
      codeforces_url: cleanNullableString(form.codeforces_url),
      other_links: splitCommaList(form.other_links),
      ...(pendingResume?.stored_filename
        ? {
            resume_stored_filename: pendingResume.stored_filename,
            resume_original_filename: pendingResume.original_filename,
          }
        : {}),
    };

    setSaving(true);
    try {
      const updated = savedProfile
        ? await updateProfile(payload)
        : await createProfile(payload);
      setSavedProfile(updated);
      setForm(profileToForm(updated));
      setPendingResume(null);
      setExtractedData(null);
      const savedSources = {};
      for (const key of Object.keys(EMPTY_FORM)) savedSources[key] = "saved";
      setFieldSources(savedSources);
      setSaveSuccess(true);
    } catch (err) {
      setSaveError(extractApiError(err, "Failed to save user profile."));
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading user profile..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
              Profile & Resume
            </h1>
            {savedProfile ? (
              <Badge color="emerald">Profile Saved</Badge>
            ) : (
              <Badge color="amber">Not Saved Yet</Badge>
            )}
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Upload your PDF resume to prefill fields, review extracted details,
            and save your confirmed background.
          </p>
        </div>
      </div>

      <ErrorBanner message={loadError} onRetry={loadProfileData} />

      <ResumeUploadCard
        savedResume={savedProfile?.resume}
        pendingResume={pendingResume}
        uploading={uploading}
        uploadProgress={uploadProgress}
        extracting={extracting}
        uploadError={uploadError}
        extractError={extractError}
        extractionSuccess={Boolean(extractedData)}
        onUploadAndExtract={handleUploadAndExtract}
        onReExtract={runExtraction}
      />

      <ExtractionReviewPanel
        extracted={extractedData}
        savedProfile={savedProfile}
        onUseField={handleUseSingleExtractedField}
        onApplyAllExtracted={() =>
          applyExtractedToForm(extractedData, { overwriteExisting: true })
        }
        onDismiss={() => setExtractedData(null)}
      />

      <form onSubmit={handleSaveProfile} className="space-y-6">
        <ErrorBanner message={saveError} />

        {saveSuccess && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>Your confirmed profile has been saved to PostgreSQL.</span>
          </div>
        )}

        {/* Basic Information */}
        <Card>
          <CardHeader
            title="Professional Profile"
            description="Confirm your identity, links, and summary."
          />
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Full Name <span className="text-rose-600">*</span>
                </label>
                {renderFieldOriginBadge("full_name")}
              </div>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={updateScalarField("full_name")}
                placeholder="e.g., Ananya Deshmukh"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            {[
              ["github_url", "GitHub Profile URL", "https://github.com/..."],
              ["leetcode_url", "LeetCode Profile URL", "https://leetcode.com/u/..."],
              ["codeforces_url", "Codeforces Profile URL", "https://codeforces.com/profile/..."],
            ].map(([field, label, placeholder]) => (
              <div key={field}>
                <div className="mb-1 flex items-center justify-between">
                  <label className="text-xs font-medium text-slate-700">{label}</label>
                  {renderFieldOriginBadge(field)}
                </div>
                <input
                  type="url"
                  value={form[field]}
                  onChange={updateScalarField(field)}
                  placeholder={placeholder}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
                />
                {form[field] && (
                  <a className="mt-1 block truncate text-xs text-slate-500 underline" href={form[field]} target="_blank" rel="noreferrer">
                    {form[field]}
                  </a>
                )}
              </div>
            ))}

            <div className="sm:col-span-2">
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">Other Resume Links</label>
                {renderFieldOriginBadge("other_links")}
              </div>
              <input
                type="text"
                value={form.other_links}
                onChange={updateScalarField("other_links")}
                placeholder="https://example.com, https://... "
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Email Address <span className="text-rose-600">*</span>
                </label>
                {renderFieldOriginBadge("email")}
              </div>
              <input
                type="email"
                required
                value={form.email}
                onChange={updateScalarField("email")}
                placeholder="you@example.com"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Phone (Optional)
                </label>
                {renderFieldOriginBadge("phone")}
              </div>
              <input
                type="text"
                value={form.phone}
                onChange={updateScalarField("phone")}
                placeholder="+91 98765 43210"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Headline
                </label>
                {renderFieldOriginBadge("headline")}
              </div>
              <input
                type="text"
                value={form.headline}
                onChange={updateScalarField("headline")}
                placeholder="e.g., Full-Stack Engineer · Distributed Systems"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  LinkedIn Profile URL
                </label>
                {renderFieldOriginBadge("linkedin_url")}
              </div>
              <input
                type="url"
                value={form.linkedin_url}
                onChange={updateScalarField("linkedin_url")}
                placeholder="https://www.linkedin.com/in/..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Personal Portfolio / GitHub URL
                </label>
                {renderFieldOriginBadge("portfolio_url")}
              </div>
              <input
                type="url"
                value={form.portfolio_url}
                onChange={updateScalarField("portfolio_url")}
                placeholder="https://github.com/..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Short Biography
                </label>
                {renderFieldOriginBadge("bio")}
              </div>
              <textarea
                rows={3}
                value={form.bio}
                onChange={updateScalarField("bio")}
                placeholder="Brief background on what you have built and your core strengths..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>
        </Card>

        {/* Education */}
        <Card>
          <CardHeader
            title="Education"
            description="College/university, degree, and graduation year."
            action={
              <div className="flex items-center gap-2">
                {renderFieldOriginBadge("education")}
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => {
                    setForm((prev) => ({
                      ...prev,
                      education: [
                        ...prev.education,
                        { institution: "", degree: "", graduation_year: "" },
                      ],
                    }));
                    setFieldSources((prev) => ({ ...prev, education: "edited" }));
                  }}
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Education
                </Button>
              </div>
            }
          />
          {form.education.length === 0 ? (
            <p className="text-sm text-slate-500">
              No education entries yet. Click Add Education or upload a resume.
            </p>
          ) : (
            <div className="space-y-3">
              {form.education.map((edu, idx) => (
                <div
                  key={idx}
                  className="grid gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 sm:grid-cols-12"
                >
                  <input
                    type="text"
                    placeholder="College / University"
                    value={edu.institution}
                    onChange={(e) => {
                      const val = e.target.value;
                      setForm((prev) => ({
                        ...prev,
                        education: prev.education.map((row, i) =>
                          i === idx ? { ...row, institution: val } : row
                        ),
                      }));
                      setFieldSources((prev) => ({ ...prev, education: "edited" }));
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-5"
                  />
                  <input
                    type="text"
                    placeholder="Degree (e.g., B.Tech CS)"
                    value={edu.degree}
                    onChange={(e) => {
                      const val = e.target.value;
                      setForm((prev) => ({
                        ...prev,
                        education: prev.education.map((row, i) =>
                          i === idx ? { ...row, degree: val } : row
                        ),
                      }));
                      setFieldSources((prev) => ({ ...prev, education: "edited" }));
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-4"
                  />
                  <input
                    type="text"
                    placeholder="Graduation Year"
                    value={edu.graduation_year}
                    onChange={(e) => {
                      const val = e.target.value;
                      setForm((prev) => ({
                        ...prev,
                        education: prev.education.map((row, i) =>
                          i === idx ? { ...row, graduation_year: val } : row
                        ),
                      }));
                      setFieldSources((prev) => ({ ...prev, education: "edited" }));
                    }}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-2"
                  />
                  <div className="flex justify-end sm:col-span-1">
                    <Button
                      variant="ghost"
                      size="sm"
                      aria-label="Remove education entry"
                      className="text-rose-600"
                      onClick={() => {
                        setForm((prev) => ({
                          ...prev,
                          education: prev.education.filter((_, i) => i !== idx),
                        }));
                        setFieldSources((prev) => ({ ...prev, education: "edited" }));
                      }}
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Work Experience */}
        <Card>
          <CardHeader
            title="Work Experience"
            description="Previous companies, roles, durations, and impact."
            action={
              <div className="flex items-center gap-2">
                {renderFieldOriginBadge("experience")}
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => {
                    setForm((prev) => ({
                      ...prev,
                      experience: [
                        ...prev.experience,
                        { company: "", role: "", duration: "", description: "" },
                      ],
                    }));
                    setFieldSources((prev) => ({
                      ...prev,
                      experience: "edited",
                    }));
                  }}
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Experience
                </Button>
              </div>
            }
          />
          {form.experience.length === 0 ? (
            <p className="text-sm text-slate-500">
              No work experience entries yet.
            </p>
          ) : (
            <div className="space-y-3">
              {form.experience.map((exp, idx) => (
                <div
                  key={idx}
                  className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3"
                >
                  <div className="grid gap-3 sm:grid-cols-12">
                    <input
                      type="text"
                      placeholder="Previous Company"
                      value={exp.company}
                      onChange={(e) => {
                        const val = e.target.value;
                        setForm((prev) => ({
                          ...prev,
                          experience: prev.experience.map((row, i) =>
                            i === idx ? { ...row, company: val } : row
                          ),
                        }));
                        setFieldSources((prev) => ({
                          ...prev,
                          experience: "edited",
                        }));
                      }}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-4"
                    />
                    <input
                      type="text"
                      placeholder="Role / Title"
                      value={exp.role}
                      onChange={(e) => {
                        const val = e.target.value;
                        setForm((prev) => ({
                          ...prev,
                          experience: prev.experience.map((row, i) =>
                            i === idx ? { ...row, role: val } : row
                          ),
                        }));
                        setFieldSources((prev) => ({
                          ...prev,
                          experience: "edited",
                        }));
                      }}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-4"
                    />
                    <input
                      type="text"
                      placeholder="Duration (e.g., 2022 - 2024)"
                      value={exp.duration}
                      onChange={(e) => {
                        const val = e.target.value;
                        setForm((prev) => ({
                          ...prev,
                          experience: prev.experience.map((row, i) =>
                            i === idx ? { ...row, duration: val } : row
                          ),
                        }));
                        setFieldSources((prev) => ({
                          ...prev,
                          experience: "edited",
                        }));
                      }}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-3"
                    />
                    <div className="flex justify-end sm:col-span-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        aria-label="Remove experience entry"
                        className="text-rose-600"
                        onClick={() => {
                          setForm((prev) => ({
                            ...prev,
                            experience: prev.experience.filter(
                              (_, i) => i !== idx
                            ),
                          }));
                          setFieldSources((prev) => ({
                            ...prev,
                            experience: "edited",
                          }));
                        }}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                  <textarea
                    rows={2}
                    placeholder="Key responsibilities and accomplishments..."
                    value={exp.description}
                    onChange={(e) => {
                      const val = e.target.value;
                      setForm((prev) => ({
                        ...prev,
                        experience: prev.experience.map((row, i) =>
                          i === idx ? { ...row, description: val } : row
                        ),
                      }));
                      setFieldSources((prev) => ({
                        ...prev,
                        experience: "edited",
                      }));
                    }}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Technical Skills & Certifications */}
        <Card>
          <CardHeader
            title="Technical Skills & Certifications"
            description="Comma-separated lists."
          />
          <div className="space-y-4">
            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Technical Skills
                </label>
                {renderFieldOriginBadge("skills")}
              </div>
              <input
                type="text"
                value={form.skills}
                onChange={updateScalarField("skills")}
                placeholder="Python, FastAPI, PostgreSQL, React, Docker"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
              {splitCommaList(form.skills).length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {splitCommaList(form.skills).map((skill) => (
                    <Badge key={skill} color="slate">
                      {skill}
                    </Badge>
                  ))}
                </div>
              )}
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Certifications (Optional)
                </label>
                {renderFieldOriginBadge("certifications")}
              </div>
              <input
                type="text"
                value={form.certifications}
                onChange={updateScalarField("certifications")}
                placeholder="AWS Certified Developer, etc."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>
        </Card>

        {/* Projects */}
        <Card>
          <CardHeader
            title="Projects"
            description="Highlight notable projects and technical work."
            action={
              <div className="flex items-center gap-2">
                {renderFieldOriginBadge("projects")}
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => {
                    setForm((prev) => ({
                      ...prev,
                      projects: [
                        ...prev.projects,
                        { name: "", description: "", url: "", technologies: "" },
                      ],
                    }));
                    setFieldSources((prev) => ({ ...prev, projects: "edited" }));
                  }}
                >
                  <Plus className="h-3.5 w-3.5" />
                  Add Project
                </Button>
              </div>
            }
          />
          {form.projects.length === 0 ? (
            <p className="text-sm text-slate-500">No projects added yet.</p>
          ) : (
            <div className="space-y-3">
              {form.projects.map((proj, idx) => (
                <div
                  key={idx}
                  className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3"
                >
                  <div className="grid gap-3 sm:grid-cols-12">
                    <input
                      type="text"
                      placeholder="Project Name"
                      value={proj.name}
                      onChange={(e) => {
                        const val = e.target.value;
                        setForm((prev) => ({
                          ...prev,
                          projects: prev.projects.map((row, i) =>
                            i === idx ? { ...row, name: val } : row
                          ),
                        }));
                        setFieldSources((prev) => ({
                          ...prev,
                          projects: "edited",
                        }));
                      }}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-4"
                    />
                    <input
                      type="url"
                      placeholder="Project URL"
                      value={proj.url}
                      onChange={(e) => {
                        const val = e.target.value;
                        setForm((prev) => ({
                          ...prev,
                          projects: prev.projects.map((row, i) =>
                            i === idx ? { ...row, url: val } : row
                          ),
                        }));
                        setFieldSources((prev) => ({
                          ...prev,
                          projects: "edited",
                        }));
                      }}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-4"
                    />
                    <input
                      type="text"
                      placeholder="Technologies (comma-separated)"
                      value={proj.technologies}
                      onChange={(e) => {
                        const val = e.target.value;
                        setForm((prev) => ({
                          ...prev,
                          projects: prev.projects.map((row, i) =>
                            i === idx ? { ...row, technologies: val } : row
                          ),
                        }));
                        setFieldSources((prev) => ({
                          ...prev,
                          projects: "edited",
                        }));
                      }}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm sm:col-span-3"
                    />
                    <div className="flex justify-end sm:col-span-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        aria-label="Remove project entry"
                        className="text-rose-600"
                        onClick={() => {
                          setForm((prev) => ({
                            ...prev,
                            projects: prev.projects.filter((_, i) => i !== idx),
                          }));
                          setFieldSources((prev) => ({
                            ...prev,
                            projects: "edited",
                          }));
                        }}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                  <textarea
                    rows={2}
                    placeholder="Project summary..."
                    value={proj.description}
                    onChange={(e) => {
                      const val = e.target.value;
                      setForm((prev) => ({
                        ...prev,
                        projects: prev.projects.map((row, i) =>
                          i === idx ? { ...row, description: val } : row
                        ),
                      }));
                      setFieldSources((prev) => ({
                        ...prev,
                        projects: "edited",
                      }));
                    }}
                    className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* Interests, Career Goals, and Startup Preferences */}
        <Card>
          <CardHeader
            title="Interests, Career Goals & Startup Preferences"
            description="Target industries, preferred startup roles, and locations."
          />
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Interests (comma-separated)
                </label>
                {renderFieldOriginBadge("interests")}
              </div>
              <input
                type="text"
                value={form.interests}
                onChange={updateScalarField("interests")}
                placeholder="Developer Tools, Applied AI, Fintech"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Target Industries (comma-separated)
                </label>
                {renderFieldOriginBadge("target_industries")}
              </div>
              <input
                type="text"
                value={form.target_industries}
                onChange={updateScalarField("target_industries")}
                placeholder="Fintech, B2B SaaS, DevTools"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Preferred Startup Roles (comma-separated)
                </label>
                {renderFieldOriginBadge("target_roles")}
              </div>
              <input
                type="text"
                value={form.target_roles}
                onChange={updateScalarField("target_roles")}
                placeholder="Founding Engineer, Backend Engineer"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Target Locations (comma-separated)
                </label>
                {renderFieldOriginBadge("target_locations")}
              </div>
              <input
                type="text"
                value={form.target_locations}
                onChange={updateScalarField("target_locations")}
                placeholder="Bengaluru, Mumbai, Remote"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>

            <div className="sm:col-span-2">
              <div className="mb-1 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">
                  Career Goals
                </label>
                {renderFieldOriginBadge("career_goals")}
              </div>
              <textarea
                rows={3}
                value={form.career_goals}
                onChange={updateScalarField("career_goals")}
                placeholder="Describe the roles, stage, and problems you want to work on..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
              />
            </div>
          </div>
        </Card>

        <div className="flex justify-end">
          <Button type="submit" size="lg" loading={saving}>
            <Save className="h-4 w-4" />
            Save Profile
          </Button>
        </div>
      </form>
    </div>
  );
}
