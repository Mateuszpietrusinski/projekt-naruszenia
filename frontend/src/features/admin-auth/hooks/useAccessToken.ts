/**
 * Read-only selector hook for the current access token.
 *
 * Components that just need to know whether a token is present (e.g. to
 * render a "Logged in as…" badge) prefer this hook over `useAuth()` so
 * they don't pick up unnecessary callback identities.
 */
import { useAuthContext } from "../state/AuthContext";

export function useAccessToken(): string | null {
  return useAuthContext().accessToken;
}
