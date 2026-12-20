import { beforeEach, describe, expect, it } from "vitest";
import {
  canAccess,
  clearToken,
  currentUser,
  getToken,
  roleLabels,
  setToken,
} from "../../admin-dashboard/src/services/auth";
import { tokenFor } from "../../admin-dashboard/src/test/helpers";

describe("dashboard auth", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("labels staff roles", () => {
    expect(roleLabels.super_admin).toBe("System Admin");
    expect(roleLabels.university_admin).toBe("University Admin");
  });

  it("allows roles only where permitted", () => {
    expect(canAccess("moderator", ["moderator", "super_admin"])).toBe(true);
    expect(canAccess("moderator", ["super_admin"])).toBe(false);
    expect(canAccess(undefined, ["moderator"])).toBe(false);
    expect(canAccess("student", ["moderator", "university_admin", "super_admin"])).toBe(false);
  });

  it("stores and clears the token", () => {
    setToken("a.b.c");
    expect(getToken()).toBe("a.b.c");
    clearToken();
    expect(getToken()).toBeNull();
  });

  it("decodes base64url access tokens", () => {
    setToken(tokenFor("university_admin", "uni-9"));
    expect(currentUser()).toEqual({
      id: "user-1",
      email: "",
      full_name: null,
      role: "university_admin",
      university_id: "uni-9",
    });
  });

  it("returns null for absent or malformed tokens", () => {
    expect(currentUser()).toBeNull();
    setToken("header");
    expect(currentUser()).toBeNull();
    setToken("header.%%%.sig");
    expect(currentUser()).toBeNull();
  });
});
