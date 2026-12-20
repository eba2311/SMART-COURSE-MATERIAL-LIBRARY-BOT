import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { canAccess, clearToken, currentUser, type Role } from "../services/auth";

const links: { to: string; label: string; roles: Role[] }[] = [
  { to: "/", label: "Overview", roles: ["moderator", "university_admin", "super_admin"] },
  { to: "/academic", label: "Academic structure", roles: ["university_admin", "super_admin"] },
  { to: "/moderation", label: "Moderation queue", roles: ["moderator", "university_admin", "super_admin"] },
  { to: "/resources", label: "Resources", roles: ["moderator", "university_admin", "super_admin"] },
  { to: "/students", label: "Students", roles: ["moderator", "university_admin", "super_admin"] },
  { to: "/settings", label: "Settings", roles: ["university_admin", "super_admin"] },
];

export default function DashboardLayout() {
  const navigate = useNavigate();
  const role = currentUser()?.role;

  const logout = () => {
    clearToken();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h2>SCML Admin</h2>
        <nav>
          {links
            .filter((link) => canAccess(role, link.roles))
            .map((link) => (
              <NavLink key={link.to} to={link.to} end={link.to === "/"}>
                {link.label}
              </NavLink>
            ))}
        </nav>
        <button onClick={logout}>Sign out</button>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}
