/**
 * Admin login form (React Hook Form + Zod).
 *
 * Renders Polish-labelled email + password inputs. Submits via
 * `useAuth().login(...)`. Surfaces:
 *  - HTTP 401 → inline "Nieprawidłowy email lub hasło" message.
 *  - HTTP 403 (account_inactive) → "Konto jest nieaktywne. Skontaktuj się
 *    z administratorem.".
 *  - HTTP 429 → "Zbyt wiele prób. Spróbuj ponownie za N sekund." with
 *    submit disabled for the Retry-After window.
 *  - HTTP 422 → field-level errors via `<FieldError>`.
 *  - Network / 5xx → generic error toast inline.
 *
 * Submit is disabled whenever the schema is invalid OR a 429 cooldown is
 * active, so the keyboard-Enter path also respects the cooldown.
 */
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";

import { Button } from "@/shared/ui/Button";
import { FieldError } from "@/shared/ui/FieldError";

import { useAuth } from "../hooks/useAuth";
import { loginSchema, type LoginInput } from "../schemas/loginSchema";

export interface LoginFormProps {
  /** Called on successful login so the page can navigate. */
  onLoginSuccess: () => void;
}

interface FormState {
  generalError: string | null;
  cooldownSeconds: number;
}

export function LoginForm({ onLoginSuccess }: LoginFormProps): JSX.Element {
  const { login } = useAuth();
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isValid, isSubmitting },
  } = useForm<LoginInput>({
    resolver: zodResolver(loginSchema),
    mode: "onChange",
    defaultValues: { email: "", password: "" },
  });

  const [state, setState] = useState<FormState>({
    generalError: null,
    cooldownSeconds: 0,
  });

  useEffect(() => {
    if (state.cooldownSeconds <= 0) {
      return;
    }
    const handle = window.setTimeout(() => {
      setState((current) => ({
        ...current,
        cooldownSeconds: Math.max(0, current.cooldownSeconds - 1),
      }));
    }, 1000);
    return () => window.clearTimeout(handle);
  }, [state.cooldownSeconds]);

  const onSubmit = handleSubmit(async (values) => {
    setState({ generalError: null, cooldownSeconds: 0 });
    const result = await login(values);
    if (result.ok) {
      onLoginSuccess();
      return;
    }
    const { error } = result;
    if (error.kind === "unauthorized") {
      setState({
        generalError: "Nieprawidłowy email lub hasło.",
        cooldownSeconds: 0,
      });
      return;
    }
    if (error.kind === "forbidden") {
      setState({
        generalError:
          "Konto jest nieaktywne. Skontaktuj się z administratorem systemu.",
        cooldownSeconds: 0,
      });
      return;
    }
    if (error.kind === "rate_limited") {
      const seconds = error.retryAfterSeconds ?? 60;
      setState({
        generalError: `Zbyt wiele prób logowania. Spróbuj ponownie za ${seconds} sekund.`,
        cooldownSeconds: seconds,
      });
      return;
    }
    if (error.kind === "validation") {
      for (const [field, message] of Object.entries(error.fieldErrors)) {
        if (field === "email" || field === "password") {
          setError(field, { type: "server", message });
        }
      }
      if (error.generalErrors.length > 0) {
        setState({
          generalError: error.generalErrors.join(" "),
          cooldownSeconds: 0,
        });
      }
      return;
    }
    if (error.kind === "network") {
      setState({
        generalError:
          "Nie udało się połączyć z serwerem. Sprawdź połączenie i spróbuj ponownie.",
        cooldownSeconds: 0,
      });
      return;
    }
    setState({
      generalError: "Wystąpił błąd serwera. Spróbuj ponownie za chwilę.",
      cooldownSeconds: 0,
    });
  });

  const cooldownActive = state.cooldownSeconds > 0;
  const disableSubmit = !isValid || isSubmitting || cooldownActive;

  return (
    <form
      noValidate
      onSubmit={onSubmit}
      aria-labelledby="login-heading"
      className="space-y-4"
    >
      {state.generalError !== null ? (
        <p
          role="alert"
          className="rounded-md border border-danger/40 bg-danger/10 p-3 text-sm text-danger"
        >
          {state.generalError}
        </p>
      ) : null}

      <div>
        <label
          htmlFor="login-email"
          className="block text-sm font-medium text-foreground"
        >
          Adres e-mail
        </label>
        <input
          id="login-email"
          type="email"
          autoComplete="email"
          placeholder="iod@organizacja.pl"
          className="mt-2 block w-full rounded-md border border-border bg-surface px-3 py-2.5 text-base text-foreground placeholder:text-muted-foreground focus:border-primary-600 focus:outline-none"
          aria-invalid={errors.email !== undefined}
          aria-describedby={errors.email ? "login-email-error" : undefined}
          aria-required="true"
          required
          {...register("email")}
        />
        {errors.email?.message ? (
          <FieldError id="login-email-error">{errors.email.message}</FieldError>
        ) : null}
      </div>

      <div>
        <label
          htmlFor="login-password"
          className="block text-sm font-medium text-foreground"
        >
          Hasło
        </label>
        <input
          id="login-password"
          type="password"
          autoComplete="current-password"
          placeholder="••••••••"
          className="mt-2 block w-full rounded-md border border-border bg-surface px-3 py-2.5 text-base text-foreground placeholder:text-muted-foreground focus:border-primary-600 focus:outline-none"
          aria-invalid={errors.password !== undefined}
          aria-describedby={errors.password ? "login-password-error" : undefined}
          aria-required="true"
          required
          {...register("password")}
        />
        {errors.password?.message ? (
          <FieldError id="login-password-error">{errors.password.message}</FieldError>
        ) : null}
      </div>

      <Button
        type="submit"
        variant="primary"
        disabled={disableSubmit}
        isLoading={isSubmitting}
        className="w-full bg-primary-600 text-text-on-brand shadow-civic-md hover:bg-primary-700"
      >
        {cooldownActive
          ? `Zaloguj (${state.cooldownSeconds} s)`
          : "Zaloguj"}
      </Button>
    </form>
  );
}
