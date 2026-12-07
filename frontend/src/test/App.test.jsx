import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as dashboardService from "../services/dashboardService";
import * as foundersService from "../services/foundersService";
import * as startupsService from "../services/startupsService";

vi.mock("../services/dashboardService");
vi.mock("../services/startupsService");
vi.mock("../services/foundersService");

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

beforeEach(() => {
  dashboardService.getDashboardSummary.mockResolvedValue({
    total_startups: 2,
    total_founders: 3,
    total_founder_emails: 2,
    startups_pending_research: 1,
    startups_in_progress: 0,
    startups_completed: 1,
    startups_needs_review: 0,
    founders_pending_research: 2,
    founders_in_progress: 0,
    founders_completed: 1,
    founders_needs_review: 0,
    emails_verified: 1,
    emails_unverified: 1,
    emails_domain_mx_checked: 1,
    records_needing_review: 0,
    research_completion_rate: 40.0,
    missing_data_summary: {
      startups_missing_website: 1,
      startups_missing_linkedin: 1,
      startups_missing_description: 1,
      founders_missing_linkedin: 1,
      founders_missing_designation: 1,
      founders_without_emails: 1,
    },
  });

  dashboardService.getHealthStatus.mockResolvedValue({
    status: "ok",
    database: "connected",
    app: "Proofr API",
    version: "0.1.0",
  });

  startupsService.listStartups.mockResolvedValue({
    items: [
      {
        id: "11111111-1111-1111-1111-111111111111",
        name: "AlphaPay",
        normalized_name: "alphapay",
        website: "https://alphapay.in",
        normalized_domain: "alphapay.in",
        company_linkedin_url: "https://www.linkedin.com/company/alphapay/",
        industry: "Fintech",
        description: "Treasury tools",
        location: "Bengaluru",
        batch: "YC W24",
        source_urls: ["https://alphapay.in"],
        research_status: "completed",
        missing_fields: [],
        completeness_score: 100,
        created_at: "2026-12-06T10:00:00Z",
        updated_at: "2026-12-06T10:00:00Z",
      },
    ],
    total: 25,
    page: 1,
    limit: 20,
    pages: 2,
  });

  startupsService.getStartup.mockResolvedValue({
    id: "11111111-1111-1111-1111-111111111111",
    name: "AlphaPay",
    normalized_name: "alphapay",
    website: "https://alphapay.in",
    normalized_domain: "alphapay.in",
    company_linkedin_url: "https://www.linkedin.com/company/alphapay/",
    industry: "Fintech",
    description: "Treasury tools",
    location: "Bengaluru",
    batch: "YC W24",
    source_urls: ["https://alphapay.in"],
    research_status: "completed",
    missing_fields: [],
    completeness_score: 100,
    created_at: "2026-12-06T10:00:00Z",
    updated_at: "2026-12-06T10:00:00Z",
    founders: [],
  });

  foundersService.listFounders.mockResolvedValue({
    items: [
      {
        id: "22222222-2222-2222-2222-222222222222",
        startup_id: "11111111-1111-1111-1111-111111111111",
        name: "Aarav Mehta",
        normalized_name: "aarav mehta",
        designation: "CEO",
        linkedin_url: "https://www.linkedin.com/in/aaravmehta/",
        bio: "Founder bio",
        education: [{ institution: "IIT Bombay", degree: "B.Tech", year: "2018" }],
        experience: [{ company: "FinCorp", role: "PM", duration: "2y" }],
        skills: ["Payments"],
        source_urls: ["https://alphapay.in/team"],
        research_status: "pending",
        missing_fields: [],
        completeness_score: 100,
        created_at: "2026-12-06T10:00:00Z",
        updated_at: "2026-12-06T10:00:00Z",
      },
    ],
    total: 1,
    page: 1,
    limit: 20,
    pages: 1,
  });

  foundersService.getFounder.mockResolvedValue({
    id: "22222222-2222-2222-2222-222222222222",
    startup_id: "11111111-1111-1111-1111-111111111111",
    name: "Aarav Mehta",
    normalized_name: "aarav mehta",
    designation: "CEO",
    linkedin_url: "https://www.linkedin.com/in/aaravmehta/",
    bio: "Founder bio",
    education: [{ institution: "IIT Bombay", degree: "B.Tech", year: "2018" }],
    experience: [{ company: "FinCorp", role: "PM", duration: "2y" }],
    skills: ["Payments"],
    source_urls: ["https://alphapay.in/team"],
    research_status: "pending",
    missing_fields: ["emails"],
    completeness_score: 87.5,
    created_at: "2026-12-06T10:00:00Z",
    updated_at: "2026-12-06T10:00:00Z",
    startup: {
      id: "11111111-1111-1111-1111-111111111111",
      name: "AlphaPay",
      website: "https://alphapay.in",
      normalized_domain: "alphapay.in",
      company_linkedin_url: "https://www.linkedin.com/company/alphapay/",
      industry: "Fintech",
      location: "Bengaluru",
      batch: "YC W24",
      research_status: "completed",
    },
    emails: [],
  });

  foundersService.listFounderEmails.mockResolvedValue([
    {
      id: "33333333-3333-3333-3333-333333333333",
      founder_id: "22222222-2222-2222-2222-222222222222",
      email: "aarav@alphapay.in",
      discovery: {
        method: "manual_research",
        source_url: "https://alphapay.in/team",
        discovered_at: "2026-12-06T10:00:00Z",
      },
      verification: {
        status: "domain_mx_valid",
        domain_mx_checked: true,
        has_mx_records: true,
        mailbox_verified: false,
        is_catch_all: null,
        verified_at: "2026-12-06T10:05:00Z",
        notes: "MX checked only",
      },
      created_at: "2026-12-06T10:00:00Z",
      updated_at: "2026-12-06T10:05:00Z",
    },
  ]);
});

describe("Proofr Frontend Integration & Pages", () => {
  it("renders Overview page with live dashboard metrics", async () => {
    render(
      <MemoryRouter initialEntries={["/overview"]}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText("Research Completion Overview")).toBeInTheDocument();
    expect(screen.getByText(/Overall completion rate:\s*40%/i)).toBeInTheDocument();
    expect(screen.getByText("AlphaPay")).toBeInTheDocument();
  });

  it("handles API error state on Overview page", async () => {
    dashboardService.getDashboardSummary.mockRejectedValueOnce(
      new Error("Backend unreachable")
    );

    render(
      <MemoryRouter initialEntries={["/overview"]}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /Unable to reach the Proofr API/i
    );
    expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument();
  });

  it("renders Startups page with filters and pagination", async () => {
    render(
      <MemoryRouter initialEntries={["/startups"]}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText("AlphaPay")).toBeInTheDocument();
    expect(screen.getByText("Page 1 of 2")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Next/i }));
    await waitFor(() => {
      expect(startupsService.listStartups).toHaveBeenLastCalledWith(
        expect.objectContaining({ page: 2, limit: 20 })
      );
    });
  });

  it("renders Startup Detail, Founders, Founder Profile, Emails, and Settings pages", async () => {
    const routes = [
      ["/startups/11111111-1111-1111-1111-111111111111", "Startup Information"],
      ["/founders", "Aarav Mehta"],
      ["/founders/22222222-2222-2222-2222-222222222222", "Personal Information & Biography"],
      ["/emails", "aarav@alphapay.in"],
      ["/settings", "API & Database Connectivity"],
    ];

    for (const [route, expectedText] of routes) {
      const { unmount } = render(
        <MemoryRouter initialEntries={[route]}>
          <App />
        </MemoryRouter>
      );
      expect(await screen.findByText(expectedText)).toBeInTheDocument();
      unmount();
    }
  });

  it("validates CSV file type and submits CSV import summary", async () => {
    startupsService.importStartupsCsv.mockResolvedValueOnce({
      total_rows_processed: 3,
      startups_created: 1,
      startups_reused: 2,
      founders_created: 2,
      founders_reused: 1,
      emails_created: 1,
      duplicate_emails_skipped: 1,
      failed_rows: [],
      transaction_mode: "row_level_savepoints",
    });

    const { container } = render(
      <MemoryRouter initialEntries={["/import"]}>
        <App />
      </MemoryRouter>
    );

    const input = container.querySelector('input[type="file"]');
    const badFile = new File(["hello"], "notes.txt", { type: "text/plain" });
    fireEvent.change(input, { target: { files: [badFile] } });
    expect(await screen.findByRole("alert")).toHaveTextContent("Invalid file type");

    const goodFile = new File(["startup_name\nAlphaPay\n"], "seed.csv", {
      type: "text/csv",
    });
    fireEvent.change(input, { target: { files: [goodFile] } });
    fireEvent.click(screen.getByRole("button", { name: "Start Import" }));

    expect(await screen.findByText("Import Summary")).toBeInTheDocument();
    expect(screen.getByText("Duplicate Emails Skipped")).toBeInTheDocument();
  });

  it("prevents marking MX-only email as mailbox verified in modal", async () => {
    render(
      <MemoryRouter initialEntries={["/emails"]}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText("aarav@alphapay.in")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Verify/i }));

    const mailboxCheckbox = await screen.findByLabelText(/Mailbox Verified/i);
    fireEvent.click(mailboxCheckbox);
    fireEvent.click(screen.getByRole("button", { name: "Update Verification" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Domain MX validation never proves mailbox existence"
    );
    expect(foundersService.updateFounderEmail).not.toHaveBeenCalled();
  });
});
