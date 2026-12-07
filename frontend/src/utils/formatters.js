export const RESEARCH_STATUSES = [
  { value: "pending", label: "Pending", color: "amber" },
  { value: "in_progress", label: "In Progress", color: "blue" },
  { value: "completed", label: "Completed", color: "emerald" },
  { value: "needs_review", label: "Needs Review", color: "rose" },
];

export const EMAIL_VERIFICATION_STATUSES = [
  { value: "unverified", label: "Unverified", color: "slate" },
  { value: "syntax_valid", label: "Syntax Valid", color: "sky" },
  { value: "domain_mx_valid", label: "Domain MX Only", color: "amber" },
  { value: "mailbox_verified", label: "Mailbox Verified", color: "emerald" },
  { value: "catch_all", label: "Catch-All", color: "purple" },
  { value: "bounced", label: "Bounced", color: "rose" },
  { value: "invalid", label: "Invalid", color: "rose" },
];

export const DISCOVERY_METHODS = [
  { value: "manual_research", label: "Manual Research" },
  { value: "company_website", label: "Company Website" },
  { value: "csv_import", label: "CSV Import" },
  { value: "linkedin", label: "LinkedIn" },
  { value: "pattern_guess", label: "Pattern Guess" },
  { value: "other", label: "Other" },
];

export const CSV_SUPPORTED_COLUMNS = [
  { name: "startup_name", required: true, notes: "Official startup name" },
  { name: "batch", required: false, notes: "Accelerator batch (not funding stage)" },
  { name: "company_linkedin_url", required: false, notes: "Company LinkedIn URL" },
  { name: "website", required: false, notes: "Company website URL" },
  { name: "industry", required: false, notes: "Industry / vertical" },
  { name: "description", required: false, notes: "Short startup description" },
  { name: "location", required: false, notes: "City / region" },
  { name: "founder_name", required: false, notes: "Founder full name" },
  { name: "designation", required: false, notes: "Founder role / title" },
  { name: "founder_linkedin_url", required: false, notes: "Founder LinkedIn URL" },
  { name: "source_url", required: false, notes: "Research provenance URL" },
  { name: "email", required: false, notes: "Publicly available email (optional)" },
];

export function formatResearchStatus(status) {
  return (
    RESEARCH_STATUSES.find((item) => item.value === status) || {
      value: status,
      label: status || "Unknown",
      color: "slate",
    }
  );
}

export function formatEmailVerificationStatus(status) {
  return (
    EMAIL_VERIFICATION_STATUSES.find((item) => item.value === status) || {
      value: status,
      label: status || "Unknown",
      color: "slate",
    }
  );
}

export function formatDate(value) {
  if (!value) return "—";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return "—";
  return parsed.toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatDateTime(value) {
  if (!value) return "—";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return "—";
  return parsed.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatFieldLabel(field) {
  return String(field || "")
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
}

export function cleanNullableString(value) {
  if (value === undefined || value === null) return null;
  const trimmed = String(value).trim();
  return trimmed.length > 0 ? trimmed : null;
}

export function isValidHttpUrl(value) {
  if (!value || !String(value).trim()) return true;
  try {
    const parsed = new URL(String(value).trim());
    return parsed.protocol === "http:" || parsed.protocol === "https:";
  } catch {
    return false;
  }
}

export function isValidEmail(value) {
  if (!value || !String(value).trim()) return false;
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value).trim());
}
