import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import AcademicStructure from "../../admin-dashboard/src/pages/AcademicStructure";
import Login from "../../admin-dashboard/src/pages/Login";
import Overview from "../../admin-dashboard/src/pages/Overview";
import Resources from "../../admin-dashboard/src/pages/Resources";
import Settings from "../../admin-dashboard/src/pages/Settings";

const { apiGet, apiPost, apiPatch } = vi.hoisted(() => ({
  apiGet: vi.fn(),
  apiPost: vi.fn(),
  apiPatch: vi.fn(),
}));

vi.mock("../../admin-dashboard/src/services/api", () => ({
  api: { get: apiGet, post: apiPost, patch: apiPatch },
}));

vi.mock("../../admin-dashboard/src/services/auth", async () => {
  const actual = await vi.importActual<typeof import("../../admin-dashboard/src/services/auth")>(
    "../../admin-dashboard/src/services/auth",
  );
  return {
    ...actual,
    currentUser: () => ({ id: "admin-1", email: "admin@scml.local", full_name: "Admin", role: "super_admin", university_id: null }),
  };
});

beforeEach(() => {
  localStorage.clear();
  vi.clearAllMocks();
  apiGet.mockResolvedValue({ data: [] });
  apiPost.mockResolvedValue({ data: {} });
  apiPatch.mockResolvedValue({ data: {} });
});

describe("overview page", () => {
  it("renders analytics cards", async () => {
    apiGet.mockResolvedValueOnce({
      data: {
        students: 12,
        published_resources: 7,
        pending_uploads: 3,
        open_requests: 4,
        downloads_today: 9,
        open_reports: 1,
      },
    });
    render(<Overview />);
    expect(await screen.findByText("12")).toBeInTheDocument();
    expect(screen.getByText("Published resources")).toBeInTheDocument();
    expect(screen.getByText("7")).toBeInTheDocument();
    expect(apiGet).toHaveBeenCalledWith("/api/v1/analytics/overview");
  });

  it("shows a load error", async () => {
    apiGet.mockRejectedValueOnce(new Error("offline"));
    render(<Overview />);
    expect(await screen.findByText("Could not load data.")).toBeInTheDocument();
  });
});

describe("settings page", () => {
  it("loads, edits, and saves settings", async () => {
    apiGet.mockResolvedValueOnce({
      data: {
        announcement: "Welcome",
        uploads_enabled: true,
        points_per_approval: 5,
        university_id: "uni-1",
      },
    });
    apiPatch.mockResolvedValueOnce({
      data: {
        announcement: "Updated",
        uploads_enabled: false,
        points_per_approval: 8,
        university_id: "uni-1",
      },
    });
    const { container } = render(<Settings />);
    await screen.findByText("Settings");
    const announcement = container.querySelector("textarea") as HTMLTextAreaElement;
    expect(announcement.value).toBe("Welcome");

    fireEvent.change(announcement, { target: { value: "Updated" } });
    fireEvent.click(screen.getByLabelText("Uploads enabled"));
    fireEvent.change(screen.getByRole("spinbutton"), { target: { value: "8" } });
    fireEvent.click(screen.getByRole("button", { name: "Save" }));

    await waitFor(() =>
      expect(apiPatch).toHaveBeenCalledWith("/api/v1/settings", {
        announcement: "Updated",
        uploads_enabled: false,
        points_per_approval: 8,
        university_id: "uni-1",
      }),
    );
    expect(await screen.findByText("Saved.")).toBeInTheDocument();
  });
});

describe("academic structure page", () => {
  it("creates a university and refreshes the list", async () => {
    apiGet
      .mockResolvedValueOnce({ data: [] })
      .mockResolvedValueOnce({
        data: [
          {
            id: "u1",
            name: "Arba Minch University",
            short_name: "AMU",
            slug: "amu",
            city: "Arba Minch",
            country: "Ethiopia",
            is_active: true,
          },
        ],
      });
    render(<AcademicStructure />);
    await screen.findByText("Academic structure");

    fireEvent.change(screen.getByPlaceholderText("Name"), {
      target: { value: "Arba Minch University" },
    });
    fireEvent.change(screen.getByPlaceholderText("Short name"), { target: { value: "AMU" } });
    fireEvent.click(screen.getByRole("button", { name: "Create" }));

    await waitFor(() =>
      expect(apiPost).toHaveBeenCalledWith("/api/v1/universities", {
        name: "Arba Minch University",
        short_name: "AMU",
        country: "Ethiopia",
        city: "",
      }),
    );
    expect((await screen.findAllByText("Arba Minch University")).length).toBeGreaterThan(0);
    expect(apiGet).toHaveBeenCalledTimes(2);
  });
});

describe("resources page", () => {
  it("archives a resource and reloads the search results", async () => {
    const resource = {
      id: "res-1",
      title: "Trees notes",
      university_name: "AMU",
      course_code: "CS101",
      category_name: "Notes",
      status: "published",
      rating_average: 4.5,
    };
    apiGet
      .mockResolvedValueOnce({ data: { resources: [resource], courses: [] } })
      .mockResolvedValueOnce({ data: [] })
      .mockResolvedValueOnce({ data: { resources: [], courses: [] } });
    render(<Resources />);
    expect(await screen.findByText("Trees notes")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Archive" }));
    await waitFor(() => expect(apiPost).toHaveBeenCalledWith("/api/v1/resources/res-1/archive"));
    await waitFor(() => expect(screen.queryByText("Trees notes")).not.toBeInTheDocument());
  });
});

describe("login page", () => {
  it("stores the token and navigates home on success", async () => {
    apiPost.mockResolvedValueOnce({ data: { access_token: "header.payload.sig" } });
    const { container } = render(
      <MemoryRouter initialEntries={["/login"]}>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<div>Authenticated home</div>} />
        </Routes>
      </MemoryRouter>,
    );

    const password = container.querySelector('input[type="password"]') as HTMLInputElement;
    fireEvent.change(password, { target: { value: "secret" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Authenticated home")).toBeInTheDocument();
    expect(localStorage.getItem("scml_admin_token")).toBe("header.payload.sig");
    expect(apiPost).toHaveBeenCalledWith("/api/v1/auth/login", {
      email: "admin@scml.local",
      password: "secret",
    });
  });

  it("shows an error for rejected credentials", async () => {
    apiPost.mockRejectedValueOnce(new Error("401"));
    const { container } = render(
      <MemoryRouter initialEntries={["/login"]}>
        <Routes>
          <Route path="/login" element={<Login />} />
        </Routes>
      </MemoryRouter>,
    );

    const password = container.querySelector('input[type="password"]') as HTMLInputElement;
    fireEvent.change(password, { target: { value: "wrong" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Invalid credentials or inactive account.")).toBeInTheDocument();
  });
});
