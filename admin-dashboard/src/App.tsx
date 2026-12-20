import type { ReactNode } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import DashboardLayout from "./layouts/DashboardLayout";
import Login from "./pages/Login";
import Overview from "./pages/Overview";
import AcademicStructure from "./pages/AcademicStructure";
import Moderation from "./pages/Moderation";
import Resources from "./pages/Resources";
import Students from "./pages/Students";
import Settings from "./pages/Settings";
import { canAccess, clearToken, currentUser, getToken, type Role } from "./services/auth";

const STAFF_ROLES: Role[] = ["moderator", "university_admin", "super_admin"];
const ADMIN_ROLES: Role[] = ["university_admin", "super_admin"];

function Protected({ children, roles }: { children: ReactNode; roles: Role[] }) {
  const token = getToken();
  const user = currentUser();
  if (!token || !user) {
    if (token && !user) clearToken();
    return <Navigate to="/login" replace />;
  }
  if (!canAccess(user.role, roles)) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <Protected roles={STAFF_ROLES}>
            <DashboardLayout />
          </Protected>
        }
      >
        <Route path="/" element={<Protected roles={STAFF_ROLES}><Overview /></Protected>} />
        <Route path="/academic" element={<Protected roles={ADMIN_ROLES}><AcademicStructure /></Protected>} />
        <Route path="/moderation" element={<Protected roles={STAFF_ROLES}><Moderation /></Protected>} />
        <Route path="/resources" element={<Protected roles={STAFF_ROLES}><Resources /></Protected>} />
        <Route path="/students" element={<Protected roles={STAFF_ROLES}><Students /></Protected>} />
        <Route path="/settings" element={<Protected roles={ADMIN_ROLES}><Settings /></Protected>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
