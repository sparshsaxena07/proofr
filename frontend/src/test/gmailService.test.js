import { describe, expect, it } from "vitest";
import { buildGmailComposeUrl } from "../services/gmailService";

describe("Gmail compose integration", () => {
  it("encodes recipient, subject, body, and newlines in Gmail compose URLs", () => {
    const url = new URL(buildGmailComposeUrl({
      recipient: "demo+proofr@example.com",
      subject: "Hello, Ananya & team",
      body: "Line one\nLine two / review?",
    }));

    expect(url.origin).toBe("https://mail.google.com");
    expect(url.searchParams.get("view")).toBe("cm");
    expect(url.searchParams.get("fs")).toBe("1");
    expect(url.searchParams.get("to")).toBe("demo+proofr@example.com");
    expect(url.searchParams.get("su")).toBe("Hello, Ananya & team");
    expect(url.searchParams.get("body")).toBe("Line one\nLine two / review?");
    expect(url.search).toContain("%2B");
    expect(url.search).toContain("%26");
  });
});
