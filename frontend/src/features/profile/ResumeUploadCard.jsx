import { useRef, useState } from "react";
import {
  CheckCircle2,
  FileText,
  Sparkles,
  UploadCloud,
} from "lucide-react";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card, CardHeader } from "../../components/ui/Card";
import { formatDateTime } from "../../utils/formatters";

const MAX_PDF_BYTES = 5 * 1024 * 1024;

export function ResumeUploadCard({
  savedResume,
  pendingResume,
  uploading,
  uploadProgress,
  extracting,
  uploadError,
  extractError,
  extractionSuccess,
  onUploadAndExtract,
  onReExtract,
}) {
  const fileInputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [validationError, setValidationError] = useState(null);

  const activeResume = pendingResume || savedResume;
  const hasStoredResume = Boolean(activeResume?.stored_filename);

  const handleFileSelected = (file) => {
    setValidationError(null);
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setValidationError("Invalid file type. Only PDF (.pdf) resumes are supported.");
      return;
    }
    if (file.size === 0) {
      setValidationError("The selected PDF file is empty.");
      return;
    }
    if (file.size > MAX_PDF_BYTES) {
      setValidationError("File exceeds the 5 MB maximum upload limit.");
      return;
    }

    onUploadAndExtract(file);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    const file = event.dataTransfer.files?.[0];
    handleFileSelected(file);
  };

  return (
    <Card>
      <CardHeader
        title="Resume Upload & Local Extraction"
        description="Upload a text-based PDF (max 5 MB). Extraction runs locally via PyMuPDF and never overwrites saved data automatically."
        action={
          hasStoredResume && (
            <Button
              variant="secondary"
              size="sm"
              loading={extracting}
              disabled={uploading}
              onClick={() => onReExtract(activeResume.stored_filename)}
            >
              <Sparkles className="h-3.5 w-3.5" />
              Re-extract Info
            </Button>
          )
        }
      />

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && !extracting && fileInputRef.current?.click()}
        className={`cursor-pointer rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors ${
          dragging
            ? "border-slate-900 bg-slate-100"
            : "border-slate-300 bg-slate-50 hover:border-slate-400"
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,application/pdf"
          className="hidden"
          onChange={(e) => {
            handleFileSelected(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <UploadCloud className="mx-auto h-8 w-8 text-slate-500" />
        <p className="mt-2.5 text-sm font-medium text-slate-900">
          Drag and drop your PDF resume here
        </p>
        <p className="mt-1 text-xs text-slate-500">
          PDF only · Max 5 MB · Stored safely outside public directories
        </p>
        <div className="mt-3">
          <Button
            variant="secondary"
            size="sm"
            disabled={uploading || extracting}
            onClick={(e) => {
              e.stopPropagation();
              fileInputRef.current?.click();
            }}
          >
            Browse Files
          </Button>
        </div>
      </div>

      {uploading && (
        <div className="mt-4 space-y-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="flex items-center justify-between text-xs font-medium text-slate-700">
            <span>Uploading PDF resume...</span>
            <span className="tabular-nums">{uploadProgress}%</span>
          </div>
          <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
            <div
              className="h-full rounded-full bg-slate-900 transition-all"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
        </div>
      )}

      {extracting && (
        <div className="mt-4 flex items-center gap-2.5 rounded-lg border border-blue-200 bg-blue-50 px-3.5 py-2.5 text-sm text-blue-800">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-blue-700 border-t-transparent" />
          <span>Extracting structured resume information locally...</span>
        </div>
      )}

      {hasStoredResume && !uploading && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3 text-sm">
          <div className="flex items-center gap-3">
            <FileText className="h-5 w-5 text-slate-700" />
            <div>
              <p className="font-medium text-slate-900">
                {activeResume.original_filename || "resume.pdf"}
              </p>
              <p className="text-xs text-slate-500">
                {activeResume.size_bytes
                  ? `${(activeResume.size_bytes / 1024).toFixed(1)} KB`
                  : "PDF"}
                {activeResume.uploaded_at
                  ? ` · Uploaded ${formatDateTime(activeResume.uploaded_at)}`
                  : ""}
              </p>
            </div>
          </div>
          <Badge color="emerald">Uploaded</Badge>
        </div>
      )}

      {extractionSuccess && !extracting && (
        <div className="mt-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>
            Resume parsed successfully. Review the extracted fields below and
            click <strong>Save Profile</strong> to confirm.
          </span>
        </div>
      )}

      <div className="mt-4 space-y-2">
        <ErrorBanner message={validationError} />
        <ErrorBanner message={uploadError} />
        <ErrorBanner message={extractError} />
      </div>
    </Card>
  );
}
