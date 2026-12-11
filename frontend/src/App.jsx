import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";

function PlaceholderPage({ title, description }) {
  return (
    <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
        <p className="mt-2 text-sm text-slate-600">{description}</p>
      </div>
    </main>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <div className="min-h-screen bg-slate-50 text-slate-900">
          <Navbar />
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            <Route element={<ProtectedRoute />}>
              <Route
                path="/"
                element={
                  <PlaceholderPage
                    title="Upcoming Events"
                    description="Browse and book upcoming events."
                  />
                }
              />
              <Route
                path="/my-bookings"
                element={
                  <PlaceholderPage
                    title="My Bookings"
                    description="View and manage your confirmed and cancelled bookings."
                  />
                }
              />
            </Route>

            <Route element={<ProtectedRoute requireAdmin />}>
              <Route
                path="/admin"
                element={
                  <PlaceholderPage
                    title="Admin Panel"
                    description="Create, update, delete events, and manage seat inventory."
                  />
                }
              />
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </AuthProvider>
    </BrowserRouter>
  );
}
