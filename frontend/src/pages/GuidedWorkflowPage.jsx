import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowRight, Check, ChevronRight, Mail, Sparkles, Users } from "lucide-react";
import { Link } from "react-router-dom";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { LoadingSpinner } from "../components/common/LoadingSpinner";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { GeneratedEmailModal } from "../features/emails/GeneratedEmailModal";
import { OutreachHistory } from "../features/emails/OutreachHistory";
import { extractApiError } from "../services/apiClient";
import { getFounder } from "../services/foundersService";
import { listMatches, updateMatchStatus } from "../services/matchesService";
import { getGmailHistory } from "../services/gmailService";
import { getProfile } from "../services/profileService";

const STEPS = [
  ["Profile", "Tell Proofr about you"],
  ["Discover", "Find relevant founders"],
  ["Draft", "Personalize your message"],
  ["Gmail", "Open a reviewable compose draft"],
];

function isProfileReady(profile) {
  return Boolean(profile?.full_name && profile?.email && ((profile.skills || []).length > 0 || (profile.experience || []).length > 0) && ((profile.target_industries || []).length > 0 || profile.career_goals));
}

function Progress({ active }) {
  return <div className="grid grid-cols-4 gap-2" aria-label="Proofr progress">{STEPS.map(([label, description], index) => {
    const complete = index < active;
    const current = index === active;
    return <div key={label} className="min-w-0"><div className={`mb-2 h-1.5 rounded-full ${complete || current ? "bg-slate-900" : "bg-slate-200"}`} /><div className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">{complete && <Check className="h-3.5 w-3.5 text-emerald-600" />}<span>{label}</span></div><p className="mt-0.5 hidden text-[11px] text-slate-500 sm:block">{description}</p></div>;
  })}</div>;
}

export function GuidedWorkflowPage() {
  const [profile, setProfile] = useState(null);
  const [matches, setMatches] = useState([]);
  const [selectedFounder, setSelectedFounder] = useState(null);
  const [selectedMatch, setSelectedMatch] = useState(null);
  const [outreachHistory, setOutreachHistory] = useState([]);
  const [approvedDraft, setApprovedDraft] = useState(false);
  const [composeOpened, setComposeOpened] = useState(false);
  const [loading, setLoading] = useState(true);
  const [updatingId, setUpdatingId] = useState(null);
  const [error, setError] = useState(null);
  const [historyError, setHistoryError] = useState(null);

  const loadJourney = useCallback(async () => {
    setLoading(true);
    setError(null);
    setHistoryError(null);
    try {
      const currentProfile = await getProfile();
      setProfile(currentProfile);
      if (currentProfile && isProfileReady(currentProfile)) {
        const [matchesResult, historyResult] = await Promise.allSettled([
          listMatches({ status: "saved", page: 1, limit: 6, sort_by: "score", sort_order: "desc" }),
          getGmailHistory(),
        ]);
        if (matchesResult.status === "rejected") throw matchesResult.reason;
        setMatches(matchesResult.value.items || []);
        if (historyResult.status === "fulfilled") {
          setOutreachHistory(historyResult.value || []);
        } else {
          setOutreachHistory([]);
          setHistoryError(
            historyResult.reason?.response
              ? extractApiError(historyResult.reason, "Outreach history could not be loaded. Your guided workflow is still available.")
              : "Outreach history could not be loaded. Your guided workflow is still available.",
          );
        }
      } else {
        setMatches([]);
        setOutreachHistory([]);
      }
    } catch (err) {
      setError(extractApiError(err, "We could not load your Proofr journey."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadJourney(); }, [loadJourney]);

  const activeStep = useMemo(() => {
    if (!profile || !isProfileReady(profile)) return 0;
    if (composeOpened || outreachHistory.length > 0) return 4;
    if (approvedDraft) return 3;
    return matches.length > 0 ? 2 : 1;
  }, [approvedDraft, composeOpened, matches.length, outreachHistory.length, profile]);

  const openEmailDraft = async (match) => {
    setUpdatingId(match.id);
    setError(null);
    try {
      setSelectedFounder(await getFounder(match.founder.id));
      setSelectedMatch(match);
    } catch (err) {
      setError(extractApiError(err, "We could not load this founder."));
    } finally {
      setUpdatingId(null);
    }
  };

  const dismiss = async (matchId) => {
    setUpdatingId(matchId);
    try {
      await updateMatchStatus(matchId, "dismissed");
      await loadJourney();
    } catch (err) {
      setError(extractApiError(err, "We could not update this shortlist."));
    } finally {
      setUpdatingId(null);
    }
  };

  if (loading) return <LoadingSpinner label="Loading your Proofr journey..." />;

  return <div className="mx-auto max-w-5xl space-y-8">
    <Progress active={activeStep} />
    <ErrorBanner message={error} onRetry={loadJourney} />
    <section className="rounded-3xl bg-slate-900 px-6 py-10 text-white shadow-sm sm:px-10"><Badge color="blue">Your founder outreach workspace</Badge><h1 className="mt-4 max-w-2xl text-3xl font-semibold tracking-tight sm:text-4xl">Find the right founders, then reach out with a message that sounds like you.</h1><p className="mt-4 max-w-2xl text-sm leading-6 text-slate-300 sm:text-base">Proofr turns your background and goals into a focused shortlist and reviewable, personalized outreach. You stay in control at every step.</p></section>

    {!profile ? <Card className="border-blue-200 bg-blue-50/60" padding="p-6 sm:p-8"><div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between"><div><div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white text-slate-900 shadow-sm"><Sparkles className="h-5 w-5" /></div><h2 className="mt-4 text-xl font-semibold text-slate-900">Start with your profile</h2><p className="mt-2 max-w-xl text-sm leading-6 text-slate-600">Upload your resume, review what Proofr finds, and add the roles or industries you want to explore.</p></div><Link to="/profile"><Button size="lg">Set up my profile <ArrowRight className="h-4 w-4" /></Button></Link></div></Card> : !isProfileReady(profile) ? <Card className="border-amber-200 bg-amber-50/60" padding="p-6 sm:p-8"><h2 className="text-xl font-semibold text-slate-900">Your profile is saved, but discovery needs a little more</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">Add at least one skill or experience item and a career goal or target industry. This keeps matches grounded in your actual background.</p><Link to="/profile" className="mt-5 inline-block"><Button>Complete my profile <ArrowRight className="h-4 w-4" /></Button></Link></Card> : matches.length === 0 ? <Card className="border-emerald-200 bg-emerald-50/60" padding="p-6 sm:p-8"><div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between"><div><div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-white text-emerald-700 shadow-sm"><Users className="h-5 w-5" /></div><h2 className="mt-4 text-xl font-semibold text-slate-900">Your profile is ready</h2><p className="mt-2 max-w-xl text-sm leading-6 text-slate-600">Run discovery to rank founders by the skills, interests, and industries you care about. Save the people you want to contact.</p></div><Link to="/discover"><Button size="lg">Discover founders <ArrowRight className="h-4 w-4" /></Button></Link></div></Card> : <section className="space-y-4"><div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-sm font-medium text-emerald-700">Shortlist ready</p><h2 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">Choose who you want to reach</h2><p className="mt-1 text-sm text-slate-500">These founders are saved from Discovery. Start with one conversation.</p></div><Link to="/discover" className="text-sm font-medium text-slate-700 hover:underline">Adjust discovery <ChevronRight className="inline h-4 w-4" /></Link></div><div className="grid gap-4 md:grid-cols-2">{matches.map((match) => <Card key={match.id} className="flex flex-col justify-between gap-5 transition-shadow hover:shadow-md"><div><div className="flex items-start justify-between gap-3"><div><h3 className="font-semibold text-slate-900">{match.founder?.name || "Founder"}</h3><p className="mt-1 text-sm text-slate-600">{match.founder?.designation || "Founder"} · {match.startup?.name}</p></div><span className="rounded-full bg-emerald-50 px-2.5 py-1 text-sm font-semibold text-emerald-700">{Math.round(match.score)} match</span></div><p className="mt-4 line-clamp-3 text-sm leading-6 text-slate-600">{match.match_reasons?.[0] || "Saved based on your profile preferences."}</p></div><div className="flex flex-wrap gap-2"><Button loading={updatingId === match.id} onClick={() => openEmailDraft(match)}><Mail className="h-4 w-4" /> Generate email</Button><Button variant="ghost" disabled={updatingId === match.id} onClick={() => dismiss(match.id)}>Dismiss</Button></div></Card>)}</div></section>}

    <ErrorBanner message={historyError} onRetry={loadJourney} />
    {selectedFounder && selectedMatch && <GeneratedEmailModal isOpen onClose={() => { setSelectedFounder(null); setSelectedMatch(null); }} founderId={selectedFounder.id} founderName={selectedFounder.name} startupName={selectedMatch.startup?.name} founderEmails={selectedFounder.emails || []} matchId={selectedMatch.id} onApproved={() => setApprovedDraft(true)} onComposeOpened={() => { setComposeOpened(true); setApprovedDraft(false); getGmailHistory().then((history) => { setHistoryError(null); setOutreachHistory(history || []); }).catch((err) => { setHistoryError(err?.response ? extractApiError(err, "Gmail opened, but outreach history could not be refreshed. Retry when the API is available.") : "Gmail opened, but outreach history could not be refreshed. Retry when the API is available."); }); }} />}
    {profile && !historyError && <OutreachHistory history={outreachHistory} />}
  </div>;
}
