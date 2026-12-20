import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Moderation from "../../admin-dashboard/src/pages/Moderation";

const { apiGet, apiPost } = vi.hoisted(() => ({
  apiGet: vi.fn(),
  apiPost: vi.fn(),
}));

vi.mock("../../admin-dashboard/src/services/api", () => ({
  api: { get: apiGet, post: apiPost, patch: vi.fn() },
}));

const upload = {
  id: "up-1",
  title: "Trees notes",
  course_code: "CS101",
  original_filename: "trees.pdf",
  status: "pending",
  contributor_id: "user-1",
};

beforeEach(() => {
  vi.clearAllMocks();
  apiGet.mockResolvedValue({ data: [upload] });
  apiPost.mockResolvedValue({ data: {} });
});

describe("moderation queue", () => {
  it("loads the queue and shows upload metadata", async () => {
    render(<Moderation />);
    expect(await screen.findByText("Trees notes")).toBeInTheDocument();
    expect(screen.getByText("CS101")).toBeInTheDocument();
    expect(screen.getByText("trees.pdf")).toBeInTheDocument();
    expect(apiGet).toHaveBeenCalledWith("/api/v1/moderation/queue");
  });

  it("approves an upload and refreshes the queue", async () => {
    apiGet
      .mockResolvedValueOnce({ data: [upload] })
      .mockResolvedValueOnce({ data: [] });
    render(<Moderation />);
    const row = (await screen.findByText("Trees notes")).closest("tr") as HTMLElement;
    fireEvent.click(within(row).getByRole("button", { name: "Approve" }));
    await waitFor(() => expect(apiPost).toHaveBeenCalledWith("/api/v1/moderation/uploads/up-1/approve"));
    await waitFor(() => expect(apiGet).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.queryByText("Trees notes")).not.toBeInTheDocument());
  });

  it("requires a rejection reason", async () => {
    render(<Moderation />);
    const row = (await screen.findByText("Trees notes")).closest("tr") as HTMLElement;
    fireEvent.click(within(row).getByRole("button", { name: "Reject" }));
    expect(await screen.findByText("Enter a rejection reason first.")).toBeInTheDocument();
    expect(apiPost).not.toHaveBeenCalled();
  });

  it("rejects with a reason and reports API failures", async () => {
    render(<Moderation />);
    fireEvent.change(screen.getByPlaceholderText("Rejection reason"), {
      target: { value: "Broken scan" },
    });
    const row = (await screen.findByText("Trees notes")).closest("tr") as HTMLElement;
    fireEvent.click(within(row).getByRole("button", { name: "Reject" }));
    await waitFor(() =>
      expect(apiPost).toHaveBeenCalledWith("/api/v1/moderation/uploads/up-1/reject", {
        reason: "Broken scan",
      }),
    );

    apiPost.mockRejectedValueOnce(new Error("offline"));
    const refreshedRow = (await screen.findByText("Trees notes")).closest("tr") as HTMLElement;
    fireEvent.click(within(refreshedRow).getByRole("button", { name: "Approve" }));
    expect(await screen.findByText("Action failed.")).toBeInTheDocument();
  });
});
