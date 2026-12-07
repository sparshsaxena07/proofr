import { Sparkles, X } from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader } from "../../components/ui/Card";

export function ExtractionReviewPanel({
  extracted,
  savedProfile,
  onUseField,
  onApplyAllExtracted,
  onDismiss,
}) {
  if (!extracted) return null;

  const comparisons = [
    {
      key: "full_name",
      label: "Full Name",
      savedValue: savedProfile?.full_name,
      extractedValue: extracted.full_name,
    },
    {
      key: "email",
      label: "Email",
      savedValue: savedProfile?.email,
      extractedValue: extracted.email,
    },
    {
      key: "phone",
      label: "Phone",
      savedValue: savedProfile?.phone,
      extractedValue: extracted.phone,
    },
    {
      key: "linkedin_url",
      label: "LinkedIn URL",
      savedValue: savedProfile?.linkedin_url,
      extractedValue: extracted.linkedin_url,
    },
    {
      key: "portfolio_url",
      label: "Portfolio / GitHub URL",
      savedValue: savedProfile?.portfolio_url,
      extractedValue: extracted.portfolio_url,
    },
    ...[
      ["github_url", "GitHub Profile URL"],
      ["leetcode_url", "LeetCode Profile URL"],
      ["codeforces_url", "Codeforces Profile URL"],
    ].map(([key, label]) => ({
      key,
      label,
      savedValue: savedProfile?.[key],
      extractedValue: extracted[key],
    })),
    {
      key: "other_links",
      label: "Other Resume Links",
      savedValue: savedProfile?.other_links?.join(", "),
      extractedValue: extracted.other_links?.join(", "),
    },
  ].filter((item) => Boolean(item.extractedValue));

  const listComparisons = [
    {
      key: "education",
      label: "Education",
      savedCount: savedProfile?.education?.length || 0,
      extractedCount: extracted.education?.length || 0,
      summary: extracted.education
        ?.map((e) => [e.institution, e.degree, e.graduation_year].filter(Boolean).join(" — "))
        .join("; "),
    },
    {
      key: "experience",
      label: "Work Experience",
      savedCount: savedProfile?.experience?.length || 0,
      extractedCount: extracted.experience?.length || 0,
      summary: extracted.experience
        ?.map((e) => [e.role, e.company, e.duration].filter(Boolean).join(" · "))
        .join("; "),
    },
    {
      key: "skills",
      label: "Technical Skills",
      savedCount: savedProfile?.skills?.length || 0,
      extractedCount: extracted.skills?.length || 0,
      summary: extracted.skills?.join(", "),
    },
    {
      key: "projects",
      label: "Projects",
      savedCount: savedProfile?.projects?.length || 0,
      extractedCount: extracted.projects?.length || 0,
      summary: extracted.projects?.map((p) => p.name).filter(Boolean).join(", "),
    },
    {
      key: "certifications",
      label: "Certifications",
      savedCount: savedProfile?.certifications?.length || 0,
      extractedCount: extracted.certifications?.length || 0,
      summary: extracted.certifications?.join(", "),
    },
  ].filter((item) => item.extractedCount > 0);

  return (
    <Card className="border-blue-200 bg-blue-50/40">
      <CardHeader
        title={
          <span className="inline-flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-blue-700" />
            Review Extracted Resume Data
          </span>
        }
        description={
          savedProfile
            ? "Empty profile fields were prefilled automatically. Existing saved fields were preserved—choose any extracted values you want to apply before saving."
            : "Extracted fields have been prefilled into the form below. Review and edit them, then click Save Profile."
        }
        action={
          <div className="flex flex-wrap items-center gap-2">
            {savedProfile && (
              <Button
                variant="secondary"
                size="sm"
                onClick={onApplyAllExtracted}
              >
                Overwrite Form with All Extracted
              </Button>
            )}
            <Button variant="ghost" size="sm" onClick={onDismiss}>
              <X className="h-4 w-4" />
              Dismiss
            </Button>
          </div>
        }
      />

      {extracted.previous_companies?.length > 0 && (
        <div className="mb-4 flex flex-wrap items-center gap-2 text-xs">
          <span className="font-medium text-slate-700">
            Detected previous companies:
          </span>
          {extracted.previous_companies.map((company) => (
            <Badge key={company} color="blue">
              {company}
            </Badge>
          ))}
        </div>
      )}

      {savedProfile ? (
        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Field</th>
                <th className="px-4 py-2.5">Saved Profile</th>
                <th className="px-4 py-2.5">Newly Extracted</th>
                <th className="px-4 py-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {comparisons.map((row) => (
                <tr key={row.key}>
                  <td className="px-4 py-2.5 font-medium text-slate-900">
                    {row.label}
                  </td>
                  <td className="px-4 py-2.5 text-slate-600">
                    {row.savedValue || <span className="italic text-slate-400">Empty</span>}
                  </td>
                  <td className="px-4 py-2.5 text-blue-900">
                    {row.extractedValue}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => onUseField(row.key)}
                    >
                      Use Extracted
                    </Button>
                  </td>
                </tr>
              ))}
              {listComparisons.map((row) => (
                <tr key={row.key}>
                  <td className="px-4 py-2.5 font-medium text-slate-900">
                    {row.label}
                  </td>
                  <td className="px-4 py-2.5 text-slate-600">
                    {row.savedCount > 0 ? (
                      `${row.savedCount} saved item(s)`
                    ) : (
                      <span className="italic text-slate-400">Empty</span>
                    )}
                  </td>
                  <td className="max-w-md truncate px-4 py-2.5 text-blue-900">
                    {row.extractedCount} extracted: {row.summary}
                  </td>
                  <td className="px-4 py-2.5 text-right">
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => onUseField(row.key)}
                    >
                      Use Extracted
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="flex flex-wrap gap-2 text-xs text-blue-900">
          <Badge color="blue">
            {comparisons.length + listComparisons.length} sections extracted
          </Badge>
          {extracted.university && (
            <Badge color="slate">University: {extracted.university}</Badge>
          )}
          {extracted.degree && (
            <Badge color="slate">Degree: {extracted.degree}</Badge>
          )}
          {extracted.graduation_year && (
            <Badge color="slate">Grad Year: {extracted.graduation_year}</Badge>
          )}
        </div>
      )}
    </Card>
  );
}
