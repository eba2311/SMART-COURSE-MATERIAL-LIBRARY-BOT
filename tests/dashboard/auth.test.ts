/**
 * Dashboard role-visibility and auth tests (run via Vitest, included by vite.config.ts).
 */
import { beforeEach, describe, expect, it } from "vitest";
import { canAccess, clearToken, currentUser, getToken, roleLabels, setToken } from "../../admin-dashboard/src/services/auth";
import { tokenFor } from "../../admin-dashboard/src/test/helpers";

describe("role labels", () => {
  it("maps every role to a human-readable label", () => {
    expect(roleLabels.super_admin).toBe("System Admin");
    expect(roleLabels.university_admin).toBe("University Admin");
    expect(roleLabels.moderator).toBe("Moderator");
    expect(roleLabels.contributor).toBe("Contributor");
    expect(roleLabels.student).toBe("Student");
  });
});

describe("canAccess", () => {
  it("allows when role is in the list", () => {
    expect(canAccess("moderator", ["moderator", "super_admin"])).toBe(true);
    expect(canAccess("super_admin", ["super_admin"])).toBe(true);
  });

  it("blocks when role is not in the list", () => {
    expect(canAccess("moderator", ["super_admin"])).toBe(false);
    expect(canAccess("student", ["moderator", "university_admin", "super_admin"])).toBe(false);
  });

  it("blocks undefined role", () => {
    expect(canAccess(undefined, ["moderator"])).toBe(false);
  });
});

describe("token storage", () => {
  beforeEach(() => localStorage.clear());

  it("stores and retrieves a token", () => {
    setToken("header.payload.sig");
    expect(getToken()).toBe("header.payload.sig");
  });

  it("clears a stored token", () => {
    setToken("x");
    clearToken();
    expect(getToken()).toBeNull();
  });

  it("returns null when no token is set", () => {
    expect(getToken()).toBeNull();
  });
});

describe("currentUser()", () => {
  beforeEach(() => localStorage.clear());

  it("decodes a base64url JWT payload", () => {
    setToken(tokenFor("university_admin", "uni-9", "user-42"));
    const user = currentUser();
    expect(user?.id).toBe("user-42");
    expect(user?.role).toBe("university_admin");
    expect(user?.university_id).toBe("uni-9");
  });

  it("decodes a super_admin token with no university", () => {
    setToken(tokenFor("super_admin", null, "sa-1"));
    const user = currentUser();
    expect(user?.role).toBe("super_admin");
    expect(user?.university_id).toBeNull();
  });

  it("returns null when no token is stored", () => {
    expect(currentUser()).toBeNull();
  });

  it("returns null for a malformed token", () => {
    setToken("not-a-token");
    expect(currentUser()).toBeNull();
  });

  it("returns null when payload is not valid JSON", () => {
    setToken("header.%%%.sig");
    expect(currentUser()).toBeNull();
  });

  it("handles padded standard base64 payloads", () => {
    // Some older JWT libs emit standard base64 instead of base64url
    const payload = btoa(JSON.stringify({ sub: "u2", role: "moderator" }));
    setToken(`header.${payload}.sig`);
    expect(currentUser()?.role).toBe("moderator");
  });
});

describe("role-based nav visibility", () => {
  beforeEach(() => localStorage.clear());

  const staffLinks = ["moderator", "university_admin", "super_admin"] as const;
  const adminLinks = ["university_admin", "super_admin"] as const;

  it("moderator can access moderation queue", () => {
    expect(canAccess("moderator", [...staffLinks])).toBe(true);
  });

  it("moderator cannot access academic structure", () => {
    expect(canAccess("moderator", [...adminLinks])).toBe(false);
  });

  it("university_admin can access settings", () => {
    expect(canAccess("university_admin", [...adminLinks])).toBe(true);
  });

  it("student is blocked from all dashboard links", () => {
    expect(canAccess("student", [...staffLinks])).toBe(false);
    expect(canAccess("student", [...adminLinks])).toBe(false);
  });
});
