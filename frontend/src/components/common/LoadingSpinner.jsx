import { Loader2 } from "lucide-react";

export function LoadingSpinner({ label = "Loading..." }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-slate-500">
      <Loader2 className="h-6 w-6 animate-spin text-slate-700" />
      <p className="mt-2.5 text-sm">{label}</p>
    </div>
  );
}
