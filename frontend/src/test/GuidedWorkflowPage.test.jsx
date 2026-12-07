import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { GuidedWorkflowPage } from "../pages/GuidedWorkflowPage";
import * as profileService from "../services/profileService";
import * as matchesService from "../services/matchesService";
import * as gmailService from "../services/gmailService";

vi.mock("../services/profileService");
vi.mock("../services/matchesService");
vi.mock("../services/foundersService");
vi.mock("../services/generatedEmailsService");
vi.mock("../services/gmailService", () => ({
  getGmailStatus: vi.fn().mockResolvedValue({ connected: false }),
  getGmailHistory: vi.fn().mockResolvedValue([]),
}));

describe("GuidedWorkflowPage", () => {
  it("guides a first-time user to profile setup", async () => {
    profileService.getProfile.mockResolvedValueOnce(null);
    render(<MemoryRouter><GuidedWorkflowPage /></MemoryRouter>);
    expect(await screen.findByText("Start with your profile")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /set up my profile/i })).toHaveAttribute("href", "/profile");
  });

  it("guides a complete profile to founder discovery", async () => {
    profileService.getProfile.mockResolvedValueOnce({
      full_name: "Ananya",
      email: "ananya@example.com",
      skills: ["Python"],
      experience: [],
      target_industries: ["Fintech"],
      career_goals: "Join an early-stage startup",
    });
    matchesService.listMatches.mockResolvedValueOnce({ items: [] });
    render(<MemoryRouter><GuidedWorkflowPage /></MemoryRouter>);
    await waitFor(() => expect(matchesService.listMatches).toHaveBeenCalledWith(expect.objectContaining({ status: "saved" })));
    expect(await screen.findByText("Your profile is ready")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /discover founders/i })).toHaveAttribute("href", "/discover");
  });

  it("shows an outreach-history error without hiding the rest of the journey", async () => {
    profileService.getProfile.mockResolvedValueOnce({
      full_name: "Ananya",
      email: "ananya@example.com",
      skills: ["Python"],
      experience: [],
      target_industries: ["Fintech"],
      career_goals: "Join an early-stage startup",
    });
    matchesService.listMatches.mockResolvedValueOnce({ items: [] });
    gmailService.getGmailHistory.mockRejectedValueOnce(new Error("history unavailable"));

    render(<MemoryRouter><GuidedWorkflowPage /></MemoryRouter>);

    expect(await screen.findByText("Your profile is ready")).toBeInTheDocument();
    expect(await screen.findByText(/Outreach history could not be loaded/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /discover founders/i })).toBeInTheDocument();

    profileService.getProfile.mockResolvedValueOnce({
      full_name: "Ananya",
      email: "ananya@example.com",
      skills: ["Python"],
      experience: [],
      target_industries: ["Fintech"],
      career_goals: "Join an early-stage startup",
    });
    matchesService.listMatches.mockResolvedValueOnce({ items: [] });
    gmailService.getGmailHistory.mockResolvedValueOnce([]);
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));

    await waitFor(() => expect(gmailService.getGmailHistory).toHaveBeenCalledTimes(2));
    expect(await screen.findByText("No outreach yet")).toBeInTheDocument();
  });

});
