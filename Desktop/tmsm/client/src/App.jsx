import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from './hooks/useAuthStore';
import Layout from './components/Layout';
import Login from './features/Auth/Login';
import Register from './features/Auth/Register';
import ForgotPassword from './features/Auth/ForgotPassword';
import ResetPassword from './features/Auth/ResetPassword';
import Dashboard from './features/Dashboard';
import Vehicles from './features/Vehicles';
import Drivers from './features/Drivers';
import Booking from './features/Booking';
import Routes_ from './features/Routes';
import Reports from './features/Reports';
import Schedules from './features/Schedules';
import DriverAnalytics from './features/DriverAnalytics';
import FuelManagement from './features/FuelManagement';
import FuelRecords from './features/FuelRecords';
import Maintenance from './features/Maintenance';
import PassengerCapacity from './features/PassengerCapacity';
import SystemSettings from './features/Settings';
import AdvancedReports from './features/AdvancedReports';
import MobileApp from './features/MobileApp';

function ProtectedRoute({ children }) {
  const { user } = useAuthStore();
  return user ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const { user, refreshToken, setTokens, login, logout } = useAuthStore();

  // Try to restore session on app load
  React.useEffect(() => {
    const tryRestore = async () => {
      if (!user && refreshToken) {
        try {
          const { data } = await fetch('/api/v1/auth/refresh', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refreshToken }),
          }).then((r) => r.json());
          if (data?.accessToken) {
            setTokens(data);
            // fetch user
            const me = await fetch('/api/v1/auth/me', { headers: { Authorization: `Bearer ${data.accessToken}` } }).then((r) => r.json());
            if (me?.data) login({ user: me.data, accessToken: data.accessToken, refreshToken: data.refreshToken });
          }
        } catch (e) {
          // Clear stale tokens on error
          logout();
        }
      }
    };
    tryRestore();
  }, [user, refreshToken, setTokens, login, logout]);

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/dashboard" replace /> : <Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="vehicles" element={<Vehicles />} />
        <Route path="drivers" element={<Drivers />} />
        <Route path="booking" element={<Booking />} />
        <Route path="routes" element={<Routes_ />} />
        <Route path="schedules" element={<Schedules />} />
        <Route path="reports" element={<Reports />} />
        <Route path="driver-analytics" element={<DriverAnalytics />} />
        <Route path="fuel-management" element={<FuelManagement />} />
        <Route path="fuel-records" element={<FuelRecords />} />
        <Route path="maintenance" element={<Maintenance />} />
        <Route path="passenger-capacity" element={<PassengerCapacity />} />
        <Route path="settings" element={<SystemSettings />} />
        <Route path="advanced-reports" element={<AdvancedReports />} />
        <Route path="mobile-app" element={<MobileApp />} />
      </Route>
      <Route path="/" element={<Login />} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}
