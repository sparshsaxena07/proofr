import { useRef, useState } from "react";
import {
  CheckCircle2,
  Download,
  FileSpreadsheet,
  UploadCloud,
  X,
} from "lucide-react";
import { Link } from "react-router-dom";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card, CardHeader } from "../components/ui/Card";
import { extractApiError } from "../services/apiClient";
import { importStartupsCsv } from "../services/startupsService";
import { CSV_SUPPORTED_COLUMNS } from "../utils/formatters";

export function ImportPage() {
  const fileInputRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState(null);

  const handleSelectFile = (file) => {
    setError(null);
    setSummary(null);
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".csv")) {
      setSelectedFile(null);
      setError("Invalid file type. Please select a .csv file.");
      return;
    }
    if (file.size === 0) {
      setSelectedFile(null);
      setError("The selected CSV file is empty.");
      return;
    }

    setSelectedFile(file);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    const droppedFile = event.dataTransfer.files?.[0];
    handleSelectFile(droppedFile);
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setError("Please select a CSV file to import.");
      return;
    }
    setUploading(true);
    setError(null);
    try {
      const result = await importStartupsCsv(selectedFile);
      setSummary(result);
    } catch (err) {
      setError(extractApiError(err, "CSV import failed."));
    } finally {
      setUploading(false);
    }
  };

  const downloadHeaderTemplate = () => {
    const headerLine =
      CSV_SUPPORTED_COLUMNS.map((col) => col.name).join(",") + "\n";
    const blob = new Blob([headerLine], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "proofr_import_template.csv";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Import Data
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Idempotently ingest startup and founder records from a UTF-8 CSV file.
          </p>
        </div>
        <Button variant="secondary" onClick={downloadHeaderTemplate}>
          <Download className="h-4 w-4" />
          Download Header Template
        </Button>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Upload CSV File"
            description="Uses row-level PostgreSQL savepoints; invalid rows never corrupt valid records."
          />

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`cursor-pointer rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors ${
              dragging
                ? "border-slate-900 bg-slate-100"
                : "border-slate-300 bg-slate-50 hover:border-slate-400"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => handleSelectFile(e.target.files?.[0])}
            />
            <UploadCloud className="mx-auto h-9 w-9 text-slate-500" />
            <p className="mt-3 text-sm font-medium text-slate-900">
              Drag and drop your CSV file here, or click to browse
            </p>
            <p className="mt-1 text-xs text-slate-500">
              UTF-8 encoded .csv files only. New records default to research
              status: <code>pending</code>.
            </p>
          </div>

          {selectedFile && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50 px-4 py-3">
              <div className="flex items-center gap-3">
                <FileSpreadsheet className="h-5 w-5 text-slate-700" />
                <div>
                  <p className="text-sm font-medium text-slate-900">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-slate-500">
                    {(selectedFile.size / 1024).toFixed(1)} KB
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setSelectedFile(null);
                    setSummary(null);
                    if (fileInputRef.current) fileInputRef.current.value = "";
                  }}
                  disabled={uploading}
                >
                  <X className="h-4 w-4" />
                  Clear
                </Button>
                <Button onClick={handleUpload} loading={uploading}>
                  Start Import
                </Button>
              </div>
            </div>
          )}

          <div className="mt-4">
            <ErrorBanner message={error} />
          </div>
        </Card>

        <Card>
          <CardHeader
            title="Supported CSV Columns"
            description="Header names are case-insensitive."
          />
          <ul className="space-y-2 text-xs">
            {CSV_SUPPORTED_COLUMNS.map((col) => (
              <li
                key={col.name}
                className="flex items-start justify-between gap-2 border-b border-slate-100 pb-1.5 last:border-0"
              >
                <div>
                  <code className="font-semibold text-slate-800">
                    {col.name}
                  </code>
                  <p className="text-slate-500">{col.notes}</p>
                </div>
                {col.required && <Badge color="rose">Required</Badge>}
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {summary && (
        <Card>
          <CardHeader
            title="Import Summary"
            description={`Transaction mode: ${summary.transaction_mode}`}
            action={
              <div className="flex items-center gap-2">
                <Link to="/startups">
                  <Button variant="secondary" size="sm">
                    View Startups
                  </Button>
                </Link>
                <Link to="/founders">
                  <Button size="sm">View Founders</Button>
                </Link>
              </div>
            }
          />

          <div className="mb-5 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>
              Processed <strong>{summary.total_rows_processed}</strong> rows.
            </span>
          </div>

          <div className="grid gap-3 sm:grid-cols-4 lg:grid-cols-7">
            <div className="rounded-lg border border-slate-200 p-3">
              <p className="text-xs text-slate-500">Rows Processed</p>
              <p className="mt-1 text-xl font-semibold tabular-nums text-slate-900">
                {summary.total_rows_processed}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <p className="text-xs text-slate-500">Startups Created</p>
              <p className="mt-1 text-xl font-semibold tabular-nums text-emerald-700">
                {summary.startups_created}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <p className="text-xs text-slate-500">Startups Reused</p>
              <p className="mt-1 text-xl font-semibold tabular-nums text-slate-700">
                {summary.startups_reused}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <p className="text-xs text-slate-500">Founders Created</p>
              <p className="mt-1 text-xl font-semibold tabular-nums text-emerald-700">
                {summary.founders_created}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <p className="text-xs text-slate-500">Founders Reused</p>
              <p className="mt-1 text-xl font-semibold tabular-nums text-slate-700">
                {summary.founders_reused}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <p className="text-xs text-slate-500">Emails Created</p>
              <p className="mt-1 text-xl font-semibold tabular-nums text-emerald-700">
                {summary.emails_created}
              </p>
            </div>
            <div className="rounded-lg border border-slate-200 p-3">
              <p className="text-xs text-slate-500">Duplicate Emails Skipped</p>
              <p className="mt-1 text-xl font-semibold tabular-nums text-amber-700">
                {summary.duplicate_emails_skipped}
              </p>
            </div>
          </div>

          {summary.failed_rows && summary.failed_rows.length > 0 && (
            <div className="mt-6">
              <h3 className="mb-2 text-sm font-semibold text-rose-700">
                Failed Rows ({summary.failed_rows.length})
              </h3>
              <div className="overflow-x-auto rounded-lg border border-rose-200">
                <table className="min-w-full divide-y divide-rose-100 text-left text-xs">
                  <thead className="bg-rose-50 font-semibold uppercase text-rose-800">
                    <tr>
                      <th className="px-4 py-2.5">Row #</th>
                      <th className="px-4 py-2.5">Startup</th>
                      <th className="px-4 py-2.5">Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-rose-100 bg-white">
                    {summary.failed_rows.map((item) => (
                      <tr key={item.row_number}>
                        <td className="px-4 py-2.5 font-mono font-medium text-slate-900">
                          {item.row_number}
                        </td>
                        <td className="px-4 py-2.5 text-slate-700">
                          {item.raw_data?.startup_name || "—"}
                        </td>
                        <td className="px-4 py-2.5 text-rose-700">
                          {item.reason}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
