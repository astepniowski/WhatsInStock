import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "./AuthContext";

export default function ProtectedRoute({ allowedRoles }) {
  const { isAuthenticated, loading, user } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <main className="page-container">
        <p>Loading your session...</p>
      </main>
    );
  }

  if (!isAuthenticated) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location }}
      />
    );
  }

  if (allowedRoles && !allowedRoles.includes(user?.role)) {
    return (
      <main className="page-container" role="alert">
        <section className="card">
          <h1>403 - Access Denied</h1>
          <p>
            Your account does not have permission to access this page.
          </p>
        </section>
      </main>
    );
  }

  return <Outlet />;
}
