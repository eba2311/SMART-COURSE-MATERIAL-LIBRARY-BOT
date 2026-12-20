const TOKEN_KEY = "scml_admin_token";

export type Role = "student" | "contributor" | "moderator" | "university_admin" | "super_admin";

export interface AuthUser {
  id: string;
  email: string;
  full_name: string | null;
  role: Role;
  university_id: string | null;
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

export function currentUser(): AuthUser | null {
  const token = getToken();
  if (!token) return null;
  try {
    const [, payload] = token.split(".");
    if (!payload) return null;
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized + "=".repeat((4 - (normalized.length % 4)) % 4);
    const decoded = JSON.parse(atob(padded)) as Record<string, unknown>;
    return {
      id: String(decoded.sub ?? ""),
      email: "",
      full_name: null,
      role: String(decoded.role ?? "student") as Role,
      university_id: decoded.university_id ? String(decoded.university_id) : null,
    };
  } catch {
    return null;
  }
}

export const roleLabels: Record<Role, string> = {
  student: "Student",
  contributor: "Contributor",
  moderator: "Moderator",
  university_admin: "University Admin",
  super_admin: "System Admin",
};

export function canAccess(role: Role | undefined, allowed: Role[]): boolean {
  return !!role && allowed.includes(role);
}
