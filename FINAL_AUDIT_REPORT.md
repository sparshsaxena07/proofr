# Proofr Final End-to-End Audit

## A. Working correctly

- **Resume upload/parsing:** PDF-only upload, size/type validation, safe generated filenames, local extraction, and review-before-save flow work through [profile_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/profile_service.py:181), [ResumeUploadCard.jsx](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/features/profile/ResumeUploadCard.jsx:1), and [ExtractionReviewPanel.jsx](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/features/profile/ExtractionReviewPanel.jsx:1).
- **Profile persistence:** A single profile is enforced; duplicate profile creation and duplicate profile emails are rejected by [profile_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/profile_service.py:97).
- **Founder/startup data quality:** Names are normalized for duplicate detection, source URLs require HTTP(S), LinkedIn URLs are validated, and source URLs are deduplicated through [normalization.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/normalization.py:42).
- **Founder matching:** Matching is deterministic and explainable, with score breakdowns, evidence coverage, matched skills/interests, and limited-data warnings in [matching_engine.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/matching_engine.py:118).
- **Shortlisting:** The guided page loads saved matches, displays founder/startup information, and supports dismissing matches through [GuidedWorkflowPage.jsx](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/pages/GuidedWorkflowPage.jsx:54).
- **Email generation:** Generated emails use stored profile, founder, startup, and match data. The Groq prompt explicitly prohibits inventing relationships, hiring opportunities, achievements, or founder facts in [groq_email_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/groq_email_service.py:91).
- **Editing and approval:** Drafts can be edited before approval and approval is persisted separately from sending through [GeneratedEmailModal.jsx](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/features/emails/GeneratedEmailModal.jsx:74) and [generated_emails.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/api/routes/generated_emails.py:28).
- **Gmail Compose:** The compose URL uses `URLSearchParams`, so recipient, subject, body, and newlines are encoded correctly in [gmailService.js](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/services/gmailService.js:1).
- **No false sent claim:** Opening Gmail records `queued` / “Gmail compose opened”; it does not claim delivery or reply. The outreach model permits separate `queued`, `sent`, `failed`, `delivered`, and `replied` states in [outreach.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/models/outreach.py:48).
- **Duplicate-send protection:** Existing outreach records and the unique generated-email index prevent repeated compose tracking or repeated API sends in [gmail_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/gmail_service.py:287).
- **Email verification provenance:** Discovery metadata is separate from verification metadata, and MX validation cannot be treated as mailbox verification in [founder.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/schemas/founder.py:25).
- **Security configuration:** Environment files are listed in [.gitignore](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/.gitignore). OAuth tokens remain backend-only and Fernet-encrypted in [gmail_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/gmail_service.py:65). The OAuth implementation is isolated from the primary Compose workflow.

## B. Genuine issues

### 1. High — Demo mode may make the primary journey impossible

- **Files:** [gmail_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/gmail_service.py:53), [GeneratedEmailModal.jsx](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/features/emails/GeneratedEmailModal.jsx:141)
- **Problem:** Demo mode only allows a founder email record whose address exactly equals `OUTREACH_DEMO_RECIPIENT_EMAIL`. The guided UI only offers existing founder email records; it does not provide a way to explicitly select the configured test inbox.
- **Why it matters:** If the configured test inbox is not already attached to the selected founder, the safe demo journey stops before Gmail Compose. The backend correctly refuses real-founder addresses, but there may be no usable test path.
- **Minimal fix:** Ensure the demo dataset contains the configured test recipient as an explicitly labeled test email record, or add an explicit “Use configured test inbox” choice that never silently replaces the founder address.

### 2. Medium — Initial outreach-history failures are silently converted to an empty history

- **File:** [GuidedWorkflowPage.jsx](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/pages/GuidedWorkflowPage.jsx:55)
- **Problem:** `getGmailHistory().catch(() => [])` hides history API failures during initial page load.
- **Why it matters:** Users cannot distinguish “no outreach yet” from “history failed to load.” The page may show an inaccurate empty state.
- **Minimal fix:** Store a separate history error and display it while still allowing the rest of the journey to load.

### 3. Medium — Compose-based outreach cannot independently transition to `sent`

- **Files:** [gmail_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/gmail_service.py:275), [OutreachHistory.jsx](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/frontend/src/features/emails/OutreachHistory.jsx:1)
- **Problem:** The Compose flow records `queued`, but there is no independent provider confirmation that transitions that record to `sent`.
- **Why it matters:** This is safe and avoids false claims, but Compose-created records can remain queued permanently. The current implementation cannot verify that the user actually clicked Send in Gmail.
- **Minimal fix:** Document `queued` as the terminal state for unverified Compose handoffs, or add a genuinely provider-backed confirmation mechanism. Do not add a self-reported “sent” button that claims provider evidence.

### 4. Medium — Unverified founder emails are not blocked when OAuth/API sending is enabled

- **File:** [gmail_service.py](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/backend/app/services/gmail_service.py:248)
- **Problem:** `send_preview` checks that the selected email belongs to the founder and passes demo restrictions, but does not require `mailbox_verified`.
- **Why it matters:** If demo mode is disabled, a syntactically valid but unverified address could be sent through the legacy OAuth endpoint.
- **Minimal fix:** Keep demo mode enabled for submission and require mailbox verification before legacy API sending, or clearly require an explicit warning/confirmation for unverified addresses.

### 5. Medium — README documents the older OAuth-send workflow instead of the primary Compose workflow

- **File:** [README.md](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/README.md:145)
- **Problem:** The README describes “Gmail Sending,” OAuth setup, encrypted Gmail credentials, and `POST /api/gmail/send`, but does not document `POST /api/gmail/compose-opened`, the Compose-only primary path, or the demo recipient configuration.
- **Why it matters:** A reviewer following the README may incorrectly believe Gmail OAuth is required.
- **Minimal fix:** Update the Gmail section to state that Compose is the primary workflow, OAuth is isolated/optional, and add `OUTREACH_DEMO_MODE` plus `OUTREACH_DEMO_RECIPIENT_EMAIL`.

### 6. Low — Repository secret-safety cannot be fully verified from this workspace

- **Evidence:** [.gitignore](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/.gitignore) contains appropriate environment exclusions, but this workspace does not contain usable Git metadata.
- **Why it matters:** The ignore rules are present, but it is not possible here to prove whether secrets were previously committed.
- **Minimal fix:** In the actual submission repository, verify tracked files with `git ls-files`, then scan history if necessary. Do not include `.env` files in the submission archive.

## C. Missing submission requirements

1. Update [README.md](C:/Users/hp/OneDrive/Desktop/proj/cold-email/proofr/README.md) for Gmail Compose rather than OAuth-required sending.
2. Document the exact demo setup:
   - `OUTREACH_DEMO_MODE=true`
   - configured test inbox
   - explicit statement that real-founder sending is disabled.
3. Document the outreach status lifecycle:
   - draft generated
   - draft approved
   - Gmail compose opened / queued
   - sent only with provider evidence.
4. Add a short demo procedure showing how the configured test inbox is selected.
5. Confirm the actual submission repository has no tracked `.env`, OAuth secrets, tokens, or encryption keys.
6. Add screenshots or a short demo recording if the submission rubric expects visual evidence; this is not required by the code itself.

## D. Manual verification checklist

Do not run the full suite, production build, or browser automation.

### Start services

```powershell
Set-Location C:\Users\hp\OneDrive\Desktop\proj\cold-email\proofr
docker compose up -d
docker compose ps
```

```powershell
Set-Location C:\Users\hp\OneDrive\Desktop\proj\cold-email\proofr\backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

```powershell
Set-Location C:\Users\hp\OneDrive\Desktop\proj\cold-email\proofr\frontend
npm run dev
```

### Focused backend tests

```powershell
Set-Location C:\Users\hp\OneDrive\Desktop\proj\cold-email\proofr\backend
.\.venv\Scripts\python.exe -m pytest -q tests/test_gmail_service.py
```

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_profile_api.py tests/test_matches_api.py tests/test_enrichment_and_dashboard.py tests/test_csv_import_api.py
```

### Focused frontend tests

```powershell
Set-Location C:\Users\hp\OneDrive\Desktop\proj\cold-email\proofr\frontend
npm test -- --run src/test/gmailService.test.js src/test/GeneratedEmailModal.test.jsx src/test/GuidedWorkflowPage.test.jsx
```

### Manual journey

1. Open `http://localhost:5173`.
2. Confirm the initial guided page offers profile setup.
3. Upload a non-sensitive test PDF.
4. Confirm extracted fields are reviewable and editable before saving.
5. Save the profile and confirm the guided journey recognizes it.
6. Run founder discovery from the discovery page.
7. Save at least one founder match.
8. Return to the guided journey and confirm the saved founder/startup appears.
9. Generate an email.
10. Verify the draft contains only known profile, founder, startup, and match facts.
11. Edit the subject/body.
12. Approve the draft.
13. Confirm the preview shows recipient, subject, body, and demo restrictions.
14. Confirm the recipient is the configured test inbox, not a real founder address.
15. Open Gmail Compose.
16. Verify the URL contains the correctly encoded recipient, subject, and body.
17. Confirm Proofr displays “Gmail compose opened,” not “sent.”
18. Confirm outreach history shows founder, startup, recipient, subject, date, and `queued`.
19. Confirm repeated clicks do not create duplicate outreach records.
20. Intentionally stop or break the history API and verify whether the UI clearly reports the failure rather than showing an empty history.
21. Verify no `.env` values, OAuth tokens, or credentials appear in frontend network responses or UI.

## E. Final priority order

1. **Guarantee a usable safe demo recipient path** in the primary workflow.
2. **Update README and demo instructions** to describe Gmail Compose accurately.
3. **Expose initial outreach-history failures** instead of silently showing an empty state.
4. **Document the queued/no-independent-send-confirmation behavior.**
5. **Verify the actual submission Git history contains no secrets.**
6. Optionally enforce mailbox verification for the isolated legacy OAuth-send endpoint.

No application files were modified during the audit.
