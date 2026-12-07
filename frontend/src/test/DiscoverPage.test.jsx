import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as matchesService from "../services/matchesService";

vi.mock("../services/matchesService");

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

const SAMPLE_MATCH = {
  id: "99999999-9999-9999-9999-999999999999",
  user_profile_id: "44444444-4444-4444-4444-444444444444",
  startup_id: "11111111-1111-1111-1111-111111111111",
  founder_id: "22222222-2222-2222-2222-222222222222",
  score: 82.5,
  status: "suggested",
  match_reasons: [
    "Your Python, FastAPI skills align with available LedgerFlow and Kabir Nair details.",
    "Your target industry preference (Fintech) aligns with LedgerFlow (Fintech).",
  ],
  score_breakdown: {
    rule_score: 82.5,
    semantic_used: false,
    semantic_score: null,
    evidence_coverage: 1.0,
    insufficient_evidence: false,
    matched_skills: ["Python", "FastAPI"],
    matched_interests: ["Fintech"],
    matched_industries: ["Fintech"],
    shared_institutions: ["IIT Bombay"],
    shared_companies: [],
    factors: {
      industry_interest: {
        label: "Industry & Interest Similarity",
        weight: 0.3,
        score: 100.0,
        weighted_score: 30.0,
      },
    },
  },
  startup: {
    id: "11111111-1111-1111-1111-111111111111",
    name: "LedgerFlow",
    website: "https://ledgerflow.in",
    normalized_domain: "ledgerflow.in",
    industry: "Fintech",
    location: "Bengaluru",
    batch: "YC W24",
    research_status: "completed",
    completeness_score: 100,
  },
  founder: {
    id: "22222222-2222-2222-2222-222222222222",
    name: "Kabir Nair",
    designation: "CEO & Co-Founder",
    linkedin_url: "https://www.linkedin.com/in/kabirnair/",
    research_status: "completed",
    completeness_score: 100,
  },
  created_at: "2026-12-07T00:00:00Z",
  updated_at: "2026-12-07T00:00:00Z",
};

beforeEach(() => {
  matchesService.listMatches.mockResolvedValue({
    items: [SAMPLE_MATCH],
    total: 1,
    page: 1,
    limit: 20,
    pages: 1,
    summary: {
      total_available_startups: 10,
      total_available_founders: 18,
      total_generated_matches: 1,
      highest_match_score: 82.5,
      saved_count: 0,
      dismissed_count: 0,
    },
  });
});

describe("Discover / Find Founders Page", () => {
  it("renders discovery overview stats and ranked match card", async () => {
    render(
      <MemoryRouter initialEntries={["/discover"]}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText("Find Founders")).toBeInTheDocument();
    expect(screen.getByText("10")).toBeInTheDocument();
    expect(screen.getByText("18")).toBeInTheDocument();
    expect(screen.getByText("83 / 100")).toBeInTheDocument();

    expect(screen.getByText("Kabir Nair")).toBeInTheDocument();
    expect(screen.getByText("LedgerFlow")).toBeInTheDocument();
    expect(screen.getByText("Python")).toBeInTheDocument();
    expect(screen.getByText("FastAPI")).toBeInTheDocument();
  });

  it("handles missing user profile gracefully when clicking Find My Matches", async () => {
    matchesService.runMatches.mockRejectedValueOnce({
      response: { status: 404, data: { error: { message: "No saved user profile found." } } },
    });

    render(
      <MemoryRouter initialEntries={["/discover"]}>
        <App />
      </MemoryRouter>
    );

    await screen.findByText("Find Founders");
    fireEvent.click(screen.getByRole("button", { name: /Find My Matches/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      /need a saved user profile/i
    );
    expect(screen.getByRole("button", { name: "Create My Profile" })).toBeInTheDocument();
  });

  it("runs matching, saves match status, and opens detail modal", async () => {
    matchesService.runMatches.mockResolvedValueOnce({
      matches_created: 1,
      matches_updated: 0,
      total_matches_evaluated: 1,
      semantic_used: false,
      semantic_model: null,
      highest_score: 82.5,
      total_startups: 10,
      total_founders: 18,
    });
    matchesService.updateMatchStatus.mockResolvedValueOnce({
      ...SAMPLE_MATCH,
      status: "saved",
    });

    render(
      <MemoryRouter initialEntries={["/discover"]}>
        <App />
      </MemoryRouter>
    );

    await screen.findByText("Kabir Nair");
    fireEvent.click(screen.getByRole("button", { name: /Find My Matches/i }));

    await waitFor(() => {
      expect(matchesService.runMatches).toHaveBeenCalled();
    });
    expect(await screen.findByText(/Rule-based scoring/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Save" }));
    await waitFor(() => {
      expect(matchesService.updateMatchStatus).toHaveBeenCalledWith(
        SAMPLE_MATCH.id,
        "saved"
      );
    });

    fireEvent.click(screen.getByRole("button", { name: "View Details" }));
    expect(
      await screen.findByText("Weighted Signal Breakdown")
    ).toBeInTheDocument();
    expect(screen.getByText("Shared College: IIT Bombay")).toBeInTheDocument();
  });
});
