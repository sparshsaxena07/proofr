import { Link, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/layout/AppLayout";
import { DiscoverPage } from "./pages/DiscoverPage";
import { EmailsPage } from "./pages/EmailsPage";
import { FounderProfilePage } from "./pages/FounderProfilePage";
import { FoundersPage } from "./pages/FoundersPage";
import { ImportPage } from "./pages/ImportPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProfilePage } from "./pages/ProfilePage";
import { SettingsPage } from "./pages/SettingsPage";
import { StartupDetailPage } from "./pages/StartupDetailPage";
import { StartupsPage } from "./pages/StartupsPage";
import { GuidedWorkflowPage } from "./pages/GuidedWorkflowPage";

function NotFoundPage() {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
      <h1 className="text-lg font-semibold text-slate-900">Page Not Found</h1>
      <p className="mt-1 text-sm text-slate-500">
        The requested route does not exist.
      </p>
      <Link
        to="/"
        className="mt-4 inline-block text-sm font-medium text-slate-900 underline"
      >
        Return to Overview
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<GuidedWorkflowPage />} />
        <Route path="/overview" element={<OverviewPage />} />
        <Route path="/discover" element={<DiscoverPage />} />
        <Route path="/startups" element={<StartupsPage />} />
        <Route path="/startups/:startupId" element={<StartupDetailPage />} />
        <Route path="/founders" element={<FoundersPage />} />
        <Route path="/founders/:founderId" element={<FounderProfilePage />} />
        <Route path="/emails" element={<EmailsPage />} />
        <Route path="/import" element={<ImportPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
