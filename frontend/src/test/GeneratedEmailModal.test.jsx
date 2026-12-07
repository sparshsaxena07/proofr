import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { GeneratedEmailModal } from "../features/emails/GeneratedEmailModal";
import * as generatedEmailService from "../services/generatedEmailsService";
import * as gmailService from "../services/gmailService";

vi.mock("../services/generatedEmailsService");
vi.mock("../services/gmailService");

gmailService.getGmailStatus.mockResolvedValue({ connected: false });
gmailService.getGmailHistory.mockResolvedValue([]);

describe("GeneratedEmailModal", () => {
  it("generates, edits, saves, regenerates, and approves a draft", async () => {
    const draft = {
      id: "draft-1",
      subject: "Original subject",
      body: "Original body",
      evidence_used: ["profile.skills"],
      status: "draft",
      provider: "groq",
      model: "openai/gpt-oss-120b",
    };
    generatedEmailService.generateEmail.mockResolvedValueOnce(draft);
    generatedEmailService.updateGeneratedEmail.mockResolvedValueOnce(draft);
    generatedEmailService.regenerateEmail.mockResolvedValueOnce({ ...draft, subject: "Regenerated" });
    generatedEmailService.approveEmail.mockResolvedValueOnce({ ...draft, status: "approved" });

    render(<GeneratedEmailModal isOpen founderId="founder-1" onClose={vi.fn()} />);

    fireEvent.click(screen.getByRole("button", { name: "Generate Draft" }));
    expect(await screen.findByDisplayValue("Original subject")).toBeInTheDocument();

    fireEvent.change(screen.getByDisplayValue("Original subject"), { target: { value: "Edited subject" } });
    fireEvent.click(screen.getByRole("button", { name: "Save Draft" }));
    await waitFor(() => expect(generatedEmailService.updateGeneratedEmail).toHaveBeenCalled());

    fireEvent.click(screen.getByRole("button", { name: "Regenerate" }));
    await waitFor(() => expect(generatedEmailService.regenerateEmail).toHaveBeenCalled());

    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(generatedEmailService.approveEmail).toHaveBeenCalledWith("draft-1"));
  });

  it("opens an approved draft in Gmail without claiming it was sent", async () => {
    const draft = {
      id: "draft-2",
      subject: "Approved subject",
      body: "Approved body",
      evidence_used: [],
      status: "approved",
    };
    generatedEmailService.generateEmail.mockResolvedValueOnce(draft);
    gmailService.getSendPreview.mockResolvedValueOnce({
      recipient: "demo@example.com",
      subject: draft.subject,
      body: draft.body,
      send_allowed: true,
      demo_mode: true,
      demo_recipient_email: "demo@example.com",
    });
    gmailService.buildGmailComposeUrl.mockReturnValueOnce("https://mail.google.com/mail/?view=cm");
    gmailService.recordGmailComposeOpened.mockResolvedValueOnce({ status: "queued" });
    vi.spyOn(window, "open").mockReturnValue({});
    render(
      <GeneratedEmailModal
        isOpen
        founderId="founder-1"
        founderEmails={[{ id: "email-1", email: "demo@example.com" }]}
        onClose={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Generate Draft" }));
    await screen.findByDisplayValue("Approved subject");
    fireEvent.click(await screen.findByRole("button", { name: "Open draft in Gmail" }));
    await waitFor(() => expect(gmailService.buildGmailComposeUrl).toHaveBeenCalledWith(expect.objectContaining({ recipient: "demo@example.com" })));
    expect(gmailService.recordGmailComposeOpened).toHaveBeenCalledWith("draft-2", "email-1", { useDemoRecipient: false });
    expect(screen.queryByText(/email accepted by gmail/i)).not.toBeInTheDocument();
  });

  it("blocks a compose handoff when demo mode rejects the founder address", async () => {
    const draft = { id: "draft-3", subject: "Blocked", body: "Body", status: "approved" };
    generatedEmailService.generateEmail.mockResolvedValueOnce(draft);
    gmailService.getSendPreview.mockResolvedValueOnce({
      recipient: "founder@example.com",
      subject: draft.subject,
      body: draft.body,
      send_allowed: false,
      demo_mode: true,
      demo_recipient_email: "demo@example.com",
      restriction_message: "Demo mode only permits sends to demo@example.com.",
    });
    render(<GeneratedEmailModal isOpen founderId="founder-1" founderEmails={[{ id: "email-1", email: "founder@example.com" }]} onClose={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: "Generate Draft" }));
    fireEvent.click(await screen.findByRole("button", { name: "Open draft in Gmail" }));
    expect(await screen.findByText("Demo mode only permits sends to demo@example.com.")).toBeInTheDocument();
    expect(gmailService.recordGmailComposeOpened).not.toHaveBeenCalled();
  });

  it("requires explicit selection of the configured test inbox", async () => {
    const draft = { id: "draft-demo", subject: "Demo", body: "Body", status: "approved" };
    generatedEmailService.generateEmail.mockResolvedValueOnce(draft);
    gmailService.getSendPreview
      .mockResolvedValueOnce({
        recipient: "founder@example.com",
        subject: draft.subject,
        body: draft.body,
        send_allowed: false,
        demo_mode: true,
        demo_recipient_email: "demo@example.com",
        restriction_message: "Demo mode only permits sends to demo@example.com.",
      })
      .mockResolvedValueOnce({
        recipient: "demo@example.com",
        subject: draft.subject,
        body: draft.body,
        send_allowed: true,
        demo_mode: true,
        demo_recipient_email: "demo@example.com",
      });
    gmailService.buildGmailComposeUrl.mockReturnValueOnce("https://mail.google.com/mail/?view=cm");
    gmailService.recordGmailComposeOpened.mockResolvedValueOnce({ status: "queued", to_email: "demo@example.com" });
    vi.spyOn(window, "open").mockReturnValue({});

    render(
      <GeneratedEmailModal
        isOpen
        founderId="founder-1"
        founderName="Real Founder"
        startupName="Real Startup"
        founderEmails={[{ id: "email-1", email: "founder@example.com" }]}
        onClose={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Generate Draft" }));
    await screen.findByDisplayValue("Demo");
    await waitFor(() => expect(screen.getByRole("option", { name: /Use configured test inbox/ })).not.toBeDisabled());
    expect(screen.getByText(/Founder identity: Real Founder/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Delivery recipient"), { target: { value: "demo" } });
    await waitFor(() => expect(gmailService.getSendPreview).toHaveBeenCalledTimes(2));
    fireEvent.click(await screen.findByRole("button", { name: "Open draft in Gmail" }));

    await waitFor(() => expect(gmailService.recordGmailComposeOpened).toHaveBeenCalledWith(
      "draft-demo",
      "email-1",
      { useDemoRecipient: true },
    ));
  });

  it("disables the test inbox option and explains missing configuration", async () => {
    const draft = { id: "draft-missing-demo", subject: "Demo", body: "Body", status: "approved" };
    generatedEmailService.generateEmail.mockResolvedValueOnce(draft);
    gmailService.getSendPreview.mockResolvedValueOnce({
      recipient: "founder@example.com",
      subject: draft.subject,
      body: draft.body,
      send_allowed: false,
      demo_mode: true,
      demo_recipient_email: null,
      restriction_message: "Demo mode is enabled, but OUTREACH_DEMO_RECIPIENT_EMAIL is not configured.",
    });

    render(
      <GeneratedEmailModal
        isOpen
        founderId="founder-1"
        founderEmails={[{ id: "email-1", email: "founder@example.com" }]}
        onClose={vi.fn()}
      />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Generate Draft" }));
    await screen.findByDisplayValue("Demo");
    const option = await screen.findByRole("option", { name: /Use configured test inbox \(not configured\)/ });
    expect(option).toBeDisabled();
    expect(screen.getByText(/Configure OUTREACH_DEMO_RECIPIENT_EMAIL/)).toBeInTheDocument();
  });
});
