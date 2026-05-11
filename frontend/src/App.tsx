/**
 * Root application shell.
 *
 * Mounts the admin auth provider (in-memory access-token context) plus the
 * silent-refresh boot probe, the global toast surface, and the redirect
 * listener that lets the shared `apiFetch` wrapper bounce expired sessions
 * back to `/admin/login` without coupling the request layer to react-router.
 *
 * The `<QueryClientProvider>` and `<BrowserRouter>` are mounted one level
 * up in `main.tsx` so this component can be reused inside `<MemoryRouter>`
 * scenarios at test time.
 */
import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

import {
  AuthProvider,
  SilentRefreshProbe,
} from "@/features/admin-auth";
import { onRedirectToLogin } from "@/shared/api/authBridge";
import { Toaster } from "@/shared/ui/Toaster";

import { AppRoutes } from "./routes/AppRoutes";

/**
 * Side-effect-only listener that turns the wrapper's `redirect-to-login`
 * event into an actual route change. Lives inside the router context so
 * it can call `useNavigate`.
 */
function AdminAuthRedirectListener(): null {
  const navigate = useNavigate();
  useEffect(() => {
    const unsubscribe = onRedirectToLogin(() => {
      navigate("/admin/login", { replace: true });
    });
    return unsubscribe;
  }, [navigate]);
  return null;
}

export function App(): JSX.Element {
  return (
    <AuthProvider>
      <SilentRefreshProbe />
      <AdminAuthRedirectListener />
      <div className="min-h-screen bg-slate-50 text-slate-900">
        <AppRoutes />
      </div>
      <Toaster />
    </AuthProvider>
  );
}
