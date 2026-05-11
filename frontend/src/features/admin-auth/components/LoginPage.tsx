/**
 * Public route component for `/admin/login`.
 *
 * Hosts `<LoginForm>` and handles the post-login redirect: if the user was
 * deep-linked here via `<Navigate state={{ from }}>`, they go back to that
 * route; otherwise they land on `/admin` (design.md OQ-2).
 */
import { useCallback } from "react";
import { useLocation, useNavigate, type Location } from "react-router-dom";

import { LoginForm } from "./LoginForm";

interface LocationStateFrom {
  from?: Location;
}

export function LoginPage(): JSX.Element {
  const navigate = useNavigate();
  const location = useLocation();

  const handleSuccess = useCallback((): void => {
    const state = (location.state ?? null) as LocationStateFrom | null;
    const target = state?.from?.pathname ?? "/admin";
    navigate(target, { replace: true });
  }, [location.state, navigate]);

  return (
    <main className="mx-auto max-w-md px-6 py-16">
      <h1
        id="login-heading"
        className="text-2xl font-bold tracking-tight text-slate-900"
      >
        Panel administratora
      </h1>
      <p className="mt-2 text-sm text-slate-600">
        Zaloguj się danymi DPO, aby kontynuować.
      </p>
      <section className="mt-8 rounded-md border border-slate-200 bg-white p-6 shadow-sm">
        <LoginForm onLoginSuccess={handleSuccess} />
      </section>
    </main>
  );
}
