import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";

const { apiGet, apiPost } = vi.hoisted(() => ({
  apiGet: vi.fn(),
  apiPost: vi.fn(),
}));

vi.mock("../../admin-dashboard/src/services/api", () => ({
  api: { get: apiGet, post: apiPost, patch: vi.fn() },
}));

import App from "../../admin-dashboard/src/App";
import { getToken } from "../../admin-dashboard/src/services/auth";
import { loginAs } from "../../admin-dashboard/src/test/helpers";

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  localStorage.clear();
  vi.clearAllMocks();
  apiGet.mockImplementation(async (url: string) => {
    if (url.includes("/analytics/overview")) {
      return {
        data: {
          students: 3,
          published_resources: 2,
          pending_uploads: 1,
          open_requests: 4,
          downloads_today: 5,
          open_reports: 0,
        },
      };
    }
    if (url.includes("/moderation/queue") || url.includes("/admin/students") || url.includes("/universities")) {
      return { data: [] };
    }
    if (url.includes("/api/v1/search")) {
      return { data: { resources: [], courses: [] } };
    }
    if (url.includes("/api/v1/settings")) {
      return {
        data: {
          announcement: "Welcome",
          uploads_enabled: true,
          points_per_approval: 5,
          university_id: "uni-1",
        },
      };
    }
    return { data: [] };
  });
  apiPost.mockResolvedValue({ data: {} });
});

describe("dashboard routing and roles", () => {
  it("sends unauthenticated users to login", async () => {
    renderAt("/");
    expect(await screen.findByRole("heading", { level: 1, name: "SCML Admin" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
  });

  it("renders the moderation queue for moderators and hides admin links", async () => {
    loginAs("moderator");
    renderAt("/moderation");
    expect(await screen.findByRole("heading", { level: 1, name: "Moderation queue" })).toBeInTheDocument();
    expect(screen.getByText("Moderation queue", { selector: "a" })).toBeInTheDocument();
    expect(screen.queryByText("Academic structure")).not.toBeInTheDocument();
    expect(screen.queryByText("Settings")).not.toBeInTheDocument();
  });

  it("redirects moderators away from admin-only routes", async () => {
    loginAs("moderator");
    renderAt("/academic");
    expect(await screen.findByRole("heading", { level: 1, name: "SCML Admin" })).toBeInTheDocument();
  });

  it("renders academic structure and settings for university admins", async () => {
    loginAs("university_admin");
    renderAt("/academic");
    expect(await screen.findByRole("heading", { level: 1, name: "Academic structure" })).toBeInTheDocument();
    expect(screen.getByText("Settings", { selector: "a" })).toBeInTheDocument();
  });

  it("renders settings for super admins", async () => {
    loginAs("super_admin");
    renderAt("/settings");
    expect(await screen.findByRole("heading", { level: 1, name: "Settings" })).toBeInTheDocument();
    expect(apiGet).toHaveBeenCalledWith("/api/v1/settings");
  });

  it("clears the token on sign out", async () => {
    loginAs("moderator");
    renderAt("/moderation");
    await screen.findByRole("heading", { level: 1, name: "Moderation queue" });
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(getToken()).toBeNull();
    expect(await screen.findByRole("heading", { level: 1, name: "SCML Admin" })).toBeInTheDocument();
  });
});
