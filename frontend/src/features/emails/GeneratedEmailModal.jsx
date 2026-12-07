import { useEffect, useState } from "react";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { Modal } from "../../components/common/Modal";
import { Button } from "../../components/ui/Button";
import { extractApiError } from "../../services/apiClient";
import {
  approveEmail,
  generateEmail,
  regenerateEmail,
  updateGeneratedEmail,
} from "../../services/generatedEmailsService";
import {
  buildGmailComposeUrl,
  getSendPreview,
  recordGmailComposeOpened,
} from "../../services/gmailService";

const TONES = ["professional", "friendly", "direct", "curious"];
const GOALS = [
  ["career_guidance", "Career guidance"],
  ["short_conversation", "Short conversation"],
  ["startup_interest", "Startup interest"],
  ["opportunity_exploration", "Explore opportunities"],
];

export function GeneratedEmailModal({
  isOpen,
  onClose,
  founderId,
  founderName = "Founder",
  startupName = "Startup",
  founderEmails = [],
  matchId = null,
  onApproved,
  onComposeOpened,
}) {
  const [draft, setDraft] = useState(null);
  const [tone, setTone] = useState("professional");
  const [goal, setGoal] = useState("short_conversation");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [selectedEmailId, setSelectedEmailId] = useState("");
  const [recipientMode, setRecipientMode] = useState("founder");
  const [composePreview, setComposePreview] = useState(null);
  const [composeBusy, setComposeBusy] = useState(false);
  const [composeResult, setComposeResult] = useState(null);
  const isApproved = draft?.status === "approved";

  useEffect(() => {
    if (!selectedEmailId && founderEmails.length === 1) setSelectedEmailId(founderEmails[0].id);
  }, [founderEmails, selectedEmailId]);

  useEffect(() => {
    if (!isApproved || !selectedEmailId) return undefined;
    let active = true;
    setComposePreview(null);
    getSendPreview(draft.id, selectedEmailId, {
      useDemoRecipient: recipientMode === "demo",
    })
      .then((preview) => { if (active) setComposePreview(preview); })
      .catch((err) => { if (active) setError(extractApiError(err, "Unable to prepare the Gmail draft.")); });
    return () => { active = false; };
  }, [draft?.id, isApproved, recipientMode, selectedEmailId]);

  const run = async (action) => {
    setBusy(true);
    setError(null);
    try {
      setDraft(await action());
    } catch (err) {
      setError(extractApiError(err, "Email generation failed."));
    } finally {
      setBusy(false);
    }
  };

  const generate = () => run(() => (
    draft ? regenerateEmail(draft.id, { tone, goal }) : generateEmail({ founder_id: founderId, match_id: matchId, tone, goal })
  ));

  const save = () => draft && run(() => updateGeneratedEmail(draft.id, { subject: draft.subject, body: draft.body }));

  const approve = () => draft && run(async () => {
    const next = await approveEmail(draft.id);
    onApproved?.(next);
    return next;
  });

  const openCompose = async () => {
    if (!draft || !selectedEmailId) {
      setError("Select an existing founder email before opening Gmail.");
      return;
    }
    setComposeBusy(true);
    setError(null);
    try {
      const preview = composePreview || await getSendPreview(draft.id, selectedEmailId, {
        useDemoRecipient: recipientMode === "demo",
      });
      setComposePreview(preview);
      if (preview.send_allowed === false) {
        setError(preview.restriction_message || "Demo mode blocks this recipient.");
        return;
      }
      const composeWindow = window.open(buildGmailComposeUrl(preview), "_blank", "noopener,noreferrer");
      if (!composeWindow) {
        setError("Gmail could not be opened. Allow pop-ups and try again.");
        return;
      }
      setComposeResult({ status: "queued" });
      try {
        const result = await recordGmailComposeOpened(draft.id, selectedEmailId, {
          useDemoRecipient: recipientMode === "demo",
        });
        setComposeResult(result);
        onComposeOpened?.(result);
      } catch (err) {
        setError(extractApiError(err, "Gmail opened, but Proofr could not update outreach tracking."));
      }
    } catch (err) {
      setError(extractApiError(err, "Unable to open this draft in Gmail."));
    } finally {
      setComposeBusy(false);
    }
  };

  const selectedEmail = founderEmails.find((item) => item.id === selectedEmailId);
  const displayRecipient = composePreview?.recipient || selectedEmail?.email;
  const demoRecipientConfigured = Boolean(composePreview?.demo_recipient_email);

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Personalized Email Draft" size="xl">
      <div className="space-y-4">
        <ErrorBanner message={error} />
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
          Gmail Compose opens a reviewable draft in your own account. Proofr never stores Gmail credentials and does not claim the email was sent.
        </div>
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="text-sm text-slate-700">Tone<select value={tone} onChange={(e) => setTone(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2">{TONES.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
          <label className="text-sm text-slate-700">Goal<select value={goal} onChange={(e) => setGoal(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2">{GOALS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
        </div>
        {!draft ? (
          <div className="rounded-lg border border-blue-200 bg-blue-50 p-4 text-sm text-blue-900">Groq will use the saved profile, founder, startup, and match evidence. Review the draft before approving it.</div>
        ) : (
          <>
            <label className="block text-sm font-medium text-slate-700">Subject<input value={draft.subject} disabled={isApproved} onChange={(e) => setDraft({ ...draft, subject: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 disabled:bg-slate-100" /></label>
            <label className="block text-sm font-medium text-slate-700">Body<textarea rows={9} value={draft.body} disabled={isApproved} onChange={(e) => setDraft({ ...draft, body: e.target.value })} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 disabled:bg-slate-100" /></label>
            <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm"><p className="font-semibold text-slate-800">Draft status</p><p className="mt-1 text-slate-600">Draft generated</p>{isApproved && <p className="text-emerald-700">Draft approved</p>}{composeResult && <p className="text-blue-700">Gmail compose opened — review and send from Gmail</p>}</div>
            <div className="rounded-lg border border-slate-200 bg-white p-3 text-sm"><p className="font-semibold text-slate-800">Gmail draft</p><p className="mt-1 text-slate-600">Founder identity: {founderName} at {startupName}</p><p className="mt-1 text-slate-600">Actual recipient: {displayRecipient || "Select an email"}</p><p className="mt-2 font-medium text-slate-800">{draft.subject}</p><p className="mt-1 whitespace-pre-wrap text-slate-600">{draft.body}</p></div>
            <label className="block text-sm font-medium text-slate-700">Founder email record<select value={selectedEmailId} onChange={(e) => { setSelectedEmailId(e.target.value); setRecipientMode("founder"); }} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"><option value="">Select an existing founder email</option>{founderEmails.map((item) => <option key={item.id} value={item.id}>{item.email}</option>)}</select></label>
            {composePreview?.demo_mode && <label className="block text-sm font-medium text-slate-700">Delivery recipient<select value={recipientMode} onChange={(e) => setRecipientMode(e.target.value)} disabled={!selectedEmailId} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2"><option value="founder">Use selected founder email ({selectedEmail?.email || "select an email"})</option><option value="demo" disabled={!demoRecipientConfigured}>Use configured test inbox{composePreview.demo_recipient_email ? ` (${composePreview.demo_recipient_email})` : " (not configured)"}</option></select></label>}
            {composePreview?.demo_mode && <p className="rounded-md bg-amber-50 px-3 py-2 text-xs leading-5 text-amber-900">Demo mode is on. The founder identity remains {founderName}, while the actual recipient must be the explicitly selected configured test inbox. Real founder addresses are blocked, and Proofr will never replace the recipient silently.{!demoRecipientConfigured && " Configure OUTREACH_DEMO_RECIPIENT_EMAIL before using the test inbox."}</p>}
            {isApproved && <Button variant="secondary" onClick={openCompose} loading={composeBusy} disabled={!selectedEmailId || Boolean(composeResult)}>{composeResult ? "Gmail draft opened" : "Open draft in Gmail"}</Button>}
          </>
        )}
        <div className="flex flex-wrap justify-end gap-2 border-t border-slate-100 pt-4"><Button variant="secondary" onClick={onClose} disabled={busy || composeBusy}>Close</Button>{draft && <Button variant="secondary" onClick={save} loading={busy} disabled={isApproved}>Save Draft</Button>}{draft && <Button variant="secondary" onClick={approve} loading={busy} disabled={draft.status === "approved"}>Approve</Button>}<Button onClick={generate} loading={busy}>{draft ? "Regenerate" : "Generate Draft"}</Button></div>
      </div>
    </Modal>
  );
}
