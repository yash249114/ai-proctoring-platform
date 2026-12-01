import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { LogoMark } from "../ui/Logo";

const homeFor = { albus: "/albus/dashboard", company: "/company/dashboard", student: "/student/dashboard" };

export function FullScreenLoader({ label = "Loading" }) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-5 bg-surface">
      <div className="relative">
        <div className="absolute inset-0 animate-ping rounded-xl bg-accent/30" style={{ animationDuration: "1.6s" }} />
        <LogoMark size={40} className="relative" />
      </div>
      <div className="h-0.5 w-32 overflow-hidden rounded-full bg-foreground/10">
        <div className="h-full w-full origin-left animate-progress-indeterminate rounded-full bg-accent" />
      </div>
      <span className="sr-only">{label}</span>
    </div>
  );
}

export function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading, isAuthenticated } = useAuth();
  const location = useLocation();
  if (loading) return <FullScreenLoader />;
  if (!isAuthenticated) {
    const login = allowedRoles?.length === 1 ? { albus: "/albus/login", company: "/company/login", student: "/student/login" }[allowedRoles[0]] : "/login";
    return <Navigate to={login || "/login"} replace state={{ from: location.pathname }} />;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) return <Navigate to={homeFor[user.role] || "/"} replace />;
  return children;
}

export function PublicRoute({ children }) {
  const { user, isAuthenticated, loading } = useAuth();
  if (loading) return <FullScreenLoader />;
  if (isAuthenticated) return <Navigate to={homeFor[user?.role] || "/"} replace />;
  return children;
}
