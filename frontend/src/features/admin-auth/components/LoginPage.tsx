/**
 * Public route component for `/admin/login` — port-lovable-frontend-ui.
 *
 * Outer shell mirrors lovable's admin-login chrome: SkipToMain +
 * AppHeader + centered card with shield-lock glyph + "Panel IOD"
 * headline + "Wyłącznie dla Inspektorów Ochrony Danych" subtitle, with
 * the existing `<LoginForm>` mounted inside the card. The form, auth
 * wiring, JWT handling, and redirect logic are preserved unchanged.
 */
import { useCallback } from "react";
import { useLocation, useNavigate, type Location } from "react-router-dom";

import { AppFooter } from "@/shared/ui/AppFooter";
import { AppHeader } from "@/shared/ui/AppHeader";
import { SkipToMain } from "@/shared/ui/SkipToMain";

import { LoginForm } from "./LoginForm";

interface LocationStateFrom {
  from?: Location;
}

function ShieldLockGlyph(): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      width="22"
      height="22"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
      <rect x="9" y="11" width="6" height="6" rx="1" />
      <path d="M10 11V9a2 2 0 0 1 4 0v2" />
    </svg>
  );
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
    <div className="min-h-screen bg-background text-foreground">
      <SkipToMain />
      <AppHeader />
      <main id="tresc" className="mx-auto max-w-md px-5 py-20">
        <div className="rounded-xl border border-border bg-surface p-8 shadow-civic-md">
          <div className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-md bg-primary-50 text-primary-700">
              <ShieldLockGlyph />
            </span>
            <div>
              <h1
                id="login-heading"
                className="text-2xl font-bold tracking-tight text-foreground"
              >
                Panel IOD
              </h1>
              <p className="text-sm text-muted-foreground">
                Wyłącznie dla Inspektorów Ochrony Danych
              </p>
            </div>
          </div>
          <div className="mt-8">
            <LoginForm onLoginSuccess={handleSuccess} />
          </div>
        </div>
      </main>
      <AppFooter />
    </div>
  );
}
