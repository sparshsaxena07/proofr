import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import * as profileService from "../services/profileService";

vi.mock("../services/profileService");

afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

beforeEach(() => {
  profileService.getProfile.mockResolvedValue(null);
});

describe("Profile & Resume Upload Workflow", () => {
  it("renders Profile page and validates invalid and oversized resume uploads", async () => {
    const { container } = render(
      <MemoryRouter initialEntries={["/profile"]}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText("Profile & Resume")).toBeInTheDocument();
    expect(screen.getByText("Not Saved Yet")).toBeInTheDocument();

    const fileInput = container.querySelector('input[type="file"]');

    // Reject non-PDF file
    const txtFile = new File(["hello"], "resume.txt", { type: "text/plain" });
    fireEvent.change(fileInput, { target: { files: [txtFile] } });
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Invalid file type. Only PDF (.pdf) resumes are supported."
    );

    // Reject > 5 MB PDF
    const bigBytes = new Uint8Array(5 * 1024 * 1024 + 10);
    const bigPdf = new File([bigBytes], "huge.pdf", { type: "application/pdf" });
    fireEvent.change(fileInput, { target: { files: [bigPdf] } });
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "File exceeds the 5 MB maximum upload limit."
    );
    expect(profileService.uploadResume).not.toHaveBeenCalled();
  });

  it("uploads PDF, shows extraction loading & success, allows editing, and saves profile", async () => {
    profileService.uploadResume.mockImplementationOnce(async (_file, onProgress) => {
      if (onProgress) onProgress(100);
      return {
        original_filename: "ananya_cv.pdf",
        stored_filename: "a".repeat(32) + ".pdf",
        content_type: "application/pdf",
        size_bytes: 2048,
        page_count: 1,
        uploaded_at: "2026-12-06T12:00:00Z",
      };
    });

    let resolveExtract;
    profileService.extractResume.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveExtract = resolve;
        })
    );

    profileService.createProfile.mockResolvedValueOnce({
      id: "44444444-4444-4444-4444-444444444444",
      full_name: "Ananya Deshmukh (Confirmed)",
      email: "ananya@example.org",
      phone: "+91 98765 43210",
      headline: "Backend Engineer",
      bio: null,
      education: [
        {
          institution: "IIT Delhi",
          degree: "B.Tech CS",
          graduation_year: "2022",
        },
      ],
      experience: [
        {
          company: "Razorpay",
          role: "Software Engineer",
          duration: "2022 - Present",
          description: "",
        },
      ],
      skills: ["Python", "FastAPI"],
      projects: [],
      certifications: [],
      interests: ["Fintech"],
      career_goals: "Join an early-stage startup",
      target_industries: ["Fintech"],
      target_roles: ["Founding Engineer"],
      target_locations: ["Bengaluru"],
      portfolio_url: "https://github.com/ananyad",
      linkedin_url: "https://www.linkedin.com/in/ananyadeshmukh",
      resume: {
        original_filename: "ananya_cv.pdf",
        stored_filename: "a".repeat(32) + ".pdf",
        content_type: "application/pdf",
        size_bytes: 2048,
        uploaded_at: "2026-12-06T12:00:00Z",
      },
      created_at: "2026-12-06T12:00:00Z",
      updated_at: "2026-12-06T12:00:00Z",
    });

    const { container } = render(
      <MemoryRouter initialEntries={["/profile"]}>
        <App />
      </MemoryRouter>
    );

    await screen.findByText("Profile & Resume");
    const fileInput = container.querySelector('input[type="file"]');
    const validPdf = new File(["%PDF-1.4 sample"], "ananya_cv.pdf", {
      type: "application/pdf",
    });

    fireEvent.change(fileInput, { target: { files: [validPdf] } });

    // Extraction loading state appears
    expect(
      await screen.findByText(/Extracting structured resume information locally/i)
    ).toBeInTheDocument();

    // Resolve extraction
    resolveExtract({
      stored_filename: "a".repeat(32) + ".pdf",
      full_name: "Ananya Deshmukh",
      email: "ananya@example.org",
      phone: "+91 98765 43210",
      linkedin_url: "https://www.linkedin.com/in/ananyadeshmukh",
      portfolio_url: "https://github.com/ananyad",
      education: [
        {
          institution: "IIT Delhi",
          degree: "B.Tech CS",
          graduation_year: "2022",
        },
      ],
      university: "IIT Delhi",
      degree: "B.Tech CS",
      graduation_year: "2022",
      experience: [
        {
          company: "Razorpay",
          role: "Software Engineer",
          duration: "2022 - Present",
          description: "",
        },
      ],
      previous_companies: ["Razorpay"],
      skills: ["Python", "FastAPI"],
      projects: [],
      certifications: [],
      extraction_notes: [],
    });

    expect(
      await screen.findByText("Review Extracted Resume Data")
    ).toBeInTheDocument();
    expect(screen.getByDisplayValue("Ananya Deshmukh")).toBeInTheDocument();

    // Edit extracted field before saving
    const nameInput = screen.getByPlaceholderText("e.g., Ananya Deshmukh");
    fireEvent.change(nameInput, {
      target: { value: "Ananya Deshmukh (Confirmed)" },
    });

    const headlineInput = screen.getByPlaceholderText(/Full-Stack Engineer/i);
    fireEvent.change(headlineInput, {
      target: { value: "Backend Engineer" },
    });

    fireEvent.click(screen.getByRole("button", { name: "Save Profile" }));

    await waitFor(() => {
      expect(profileService.createProfile).toHaveBeenCalledWith(
        expect.objectContaining({
          full_name: "Ananya Deshmukh (Confirmed)",
          email: "ananya@example.org",
          headline: "Backend Engineer",
          resume_stored_filename: "a".repeat(32) + ".pdf",
          resume_original_filename: "ananya_cv.pdf",
        })
      );
    });

    expect(
      await screen.findByText(/Your confirmed profile has been saved to PostgreSQL/i)
    ).toBeInTheDocument();
  });

  it("does not silently overwrite existing saved profile data on extraction and handles API errors", async () => {
    profileService.getProfile.mockResolvedValueOnce({
      id: "44444444-4444-4444-4444-444444444444",
      full_name: "Existing Saved Name",
      email: "existing@example.com",
      phone: null,
      headline: "Existing Headline",
      bio: null,
      education: [],
      experience: [],
      skills: ["Go"],
      projects: [],
      certifications: [],
      interests: [],
      career_goals: null,
      target_industries: [],
      target_locations: [],
      target_roles: [],
      portfolio_url: null,
      linkedin_url: null,
      resume: {},
      created_at: "2026-12-06T10:00:00Z",
      updated_at: "2026-12-06T10:00:00Z",
    });

    profileService.uploadResume.mockResolvedValueOnce({
      original_filename: "new.pdf",
      stored_filename: "b".repeat(32) + ".pdf",
      content_type: "application/pdf",
      size_bytes: 1500,
      page_count: 1,
      uploaded_at: "2026-12-06T12:00:00Z",
    });

    profileService.extractResume.mockResolvedValueOnce({
      stored_filename: "b".repeat(32) + ".pdf",
      full_name: "Extracted Name",
      email: "extracted@example.com",
      phone: "+91 90000 11111",
      linkedin_url: null,
      portfolio_url: null,
      education: [],
      experience: [],
      previous_companies: [],
      skills: ["Python"],
      projects: [],
      certifications: [],
      extraction_notes: [],
    });

    profileService.updateProfile.mockRejectedValueOnce(
      new Error("Server error saving profile")
    );

    const { container } = render(
      <MemoryRouter initialEntries={["/profile"]}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByDisplayValue("Existing Saved Name")).toBeInTheDocument();

    const fileInput = container.querySelector('input[type="file"]');
    fireEvent.change(fileInput, {
      target: {
        files: [new File(["%PDF-1.4"], "new.pdf", { type: "application/pdf" })],
      },
    });

    expect(
      await screen.findByText("Review Extracted Resume Data")
    ).toBeInTheDocument();

    // Existing saved values must NOT be overwritten automatically!
    expect(screen.getByDisplayValue("Existing Saved Name")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Go")).toBeInTheDocument();
    // Previously empty phone WAS prefilled
    expect(screen.getByDisplayValue("+91 90000 11111")).toBeInTheDocument();

    // Clicking Save Profile handles API error cleanly
    fireEvent.click(screen.getByRole("button", { name: "Save Profile" }));
    expect(await screen.findByRole("alert")).toBeInTheDocument();
  });
});
