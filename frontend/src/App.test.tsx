import { fireEvent, render, screen } from "@testing-library/react";
import { vi } from "vitest";
import App from "./App";

describe("TrustHire AI Frontend", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("renders simplified sign-in page, switches to Create Account tab, and shows demo button", () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(screen.getByText("Sign in to TrustHire AI")).toBeInTheDocument();
    expect(screen.getByText("Launch Interactive Demo Workspace")).toBeInTheDocument();

    const createTab = screen.getByRole("button", { name: "Create Account" });
    fireEvent.click(createTab);
    expect(screen.getByPlaceholderText("Jane Recruiter")).toBeInTheDocument();
  });

  it("renders authenticated sidebar and overview dashboard with live API response", async () => {
    localStorage.setItem("trusthire_token", "mock-jwt-token");
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: 1,
              email: "recruiter@trusthire.ai",
              full_name: "Jane Recruiter",
              role: "recruiter",
              is_active: true,
              created_at: "2026-12-17T00:00:00Z",
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/analysis/overview")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              counts: { candidates: 3, resumes: 3, jobs: 1, evaluations: 3, fairness_runs: 1 },
              embedding_backend: "sentence-transformers/all-MiniLM-L6-v2",
              recent_evaluations: [],
              decision_support_only: true,
            }),
            { status: 200 }
          )
        );
      }
      return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }));
    });

    window.history.pushState({}, "", "/");
    render(<App />);

    expect(await screen.findByText("Recruitment Intelligence Overview")).toBeInTheDocument();
    expect(screen.getByText("Resume Management")).toBeInTheDocument();
    expect(screen.getByText("Evidence Verification")).toBeInTheDocument();
    expect(screen.getByText("CTFS Analysis")).toBeInTheDocument();
    expect(screen.getByText("Fairness Evaluation")).toBeInTheDocument();
    expect(screen.getByText("Skill Gap Analysis")).toBeInTheDocument();
    expect(screen.getByText("Reports")).toBeInTheDocument();
  });

  it("displays corrected non-double-counted JF weights on CTFS Analysis page", async () => {
    localStorage.setItem("trusthire_token", "mock-jwt-token");
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/auth/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: 1,
              email: "recruiter@trusthire.ai",
              full_name: "Jane Recruiter",
              role: "recruiter",
              is_active: true,
              created_at: "2026-12-17T00:00:00Z",
            }),
            { status: 200 }
          )
        );
      }
      if (url.includes("/jobs")) {
        return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }));
      }
      return Promise.resolve(new Response(JSON.stringify([]), { status: 200 }));
    });

    window.history.pushState({}, "", "/ctfs");
    render(<App />);

    expect(await screen.findByText(/Candidate Trust & Fit Score \(CTFS\)/i)).toBeInTheDocument();
    expect(
      screen.getByText(/JF = 0\.55 ReqMatch \+ 0\.29 Semantic \+ 0\.10 TF-IDF \+ 0\.06 Education/i)
    ).toBeInTheDocument();
  });
});
