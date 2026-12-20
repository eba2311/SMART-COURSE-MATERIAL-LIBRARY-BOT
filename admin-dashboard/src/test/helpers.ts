import type { Role } from "../services/auth";
import { setToken } from "../services/auth";

/**
 * Build a minimal JWT-shaped token for testing auth utilities.
 * The token is not cryptographically signed — only the payload matters for unit tests.
 */
export function tokenFor(role: string, universityId: string | null = null, userId = "user-1"): string {
  const header = btoa(JSON.stringify({ alg: "HS256", typ: "JWT" }))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");

  const payload = btoa(
    JSON.stringify({
      sub: userId,
      role,
      university_id: universityId,
      iat: Math.floor(Date.now() / 1000),
      exp: Math.floor(Date.now() / 1000) + 3600,
    }),
  )
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");

  return `${header}.${payload}.fakesig`;
}

/**
 * Set a valid-looking token for a given role in localStorage so components
 * see the user as authenticated.
 */
export function loginAs(role: Role, universityId: string | null = "uni-1", userId = "user-1"): void {
  setToken(tokenFor(role, universityId, userId));
}
