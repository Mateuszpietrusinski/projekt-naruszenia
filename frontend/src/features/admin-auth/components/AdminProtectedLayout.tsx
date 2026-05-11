/**
 * Layout component gating `/admin/*` routes.
 *
 * Behaviour matrix (design.md §D1):
 *  - `refreshPending === true` → render `<Spinner>` so the user does not
 *    see a flash of login UI on hard refresh.
 *  - `refreshFailed === true` OR `accessToken === null` after the probe →
 *    redirect to `/admin/login`, preserving the attempted location in
 *    `location.state.from` so the login flow can deep-link back.
 *  - otherwise → render the nested route via `<Outlet>`.
 *
 * The provider issues the initial silent refresh; this layout only renders
 * decisions. No HOCs; the gating happens inside a function component, as
 * mandated by `docs/conventions.md` §Frontend.
 */
import { Navigate, Outlet, useLocation } from "react-router-dom";

import { Spinner } from "@/shared/ui/Spinner";

import { useAuthContext } from "../state/AuthContext";

export function AdminProtectedLayout(): JSX.Element {
  const { accessToken, refreshPending, refreshFailed } = useAuthContext();
  const location = useLocation();

  if (refreshPending) {
    return (
      <main className="flex min-h-screen items-center justify-center">
        <Spinner size={32} label="Weryfikacja sesji administratora" />
      </main>
    );
  }

  if (accessToken === null || refreshFailed) {
    return (
      <Navigate
        to="/admin/login"
        state={{ from: location }}
        replace
      />
    );
  }

  return <Outlet />;
}
