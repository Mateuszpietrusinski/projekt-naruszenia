/**
 * In-memory React Context for the admin access token.
 *
 * Load-bearing PRD-027 constraint: the access token is stored ONLY in this
 * React Context's `useState`. The module NEVER writes to `localStorage`,
 * `sessionStorage`, `IndexedDB`, `document.cookie`, or any other
 * JavaScript-reachable storage surface. The refresh token is the backend's
 * `HttpOnly` cookie and the frontend deliberately cannot read it.
 *
 * The provider also tracks `refreshFailed` so `<AdminProtectedLayout>` can
 * distinguish "we're still verifying" (spinner) from "we know the user is
 * unauthenticated" (redirect).
 *
 * Module-level setters are registered on mount so the shared `apiFetch`
 * wrapper can write the access token after a transparent refresh without
 * importing React (design.md §D2 + §D3).
 */
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { registerAuthBridge } from "@/shared/api/authBridge";

export interface AuthContextValue {
  /** Current access token. `null` means "no session". */
  accessToken: string | null;
  /** Replace the access token. Used by login and silent-refresh paths. */
  setAccessToken: (token: string | null) => void;
  /** True while the initial silent refresh is still in flight. */
  refreshPending: boolean;
  /** True once the initial silent refresh has resolved 401. */
  refreshFailed: boolean;
  /** Manually flip the failed flag (used by `apiFetch` on a failed replay). */
  setRefreshFailed: (failed: boolean) => void;
  /** Mark the silent-refresh boot probe as complete. */
  markRefreshComplete: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export interface AuthProviderProps {
  /** Skip the initial silent refresh probe (used by tests). */
  skipInitialRefresh?: boolean | undefined;
  /** Subtree that will read the context. */
  children: ReactNode;
}

/**
 * Provider wiring `useState` + the shared bridge. Issues one silent
 * `POST /api/auth/refresh` on mount so a hard refresh restores the session.
 */
export function AuthProvider({
  skipInitialRefresh = false,
  children,
}: AuthProviderProps): JSX.Element {
  const [accessToken, setAccessTokenState] = useState<string | null>(null);
  const [refreshPending, setRefreshPending] = useState<boolean>(
    !skipInitialRefresh,
  );
  const [refreshFailed, setRefreshFailedState] = useState<boolean>(false);

  // Always-current mirror of `accessToken` so the bridge's `getAccessToken`
  // returns the latest value even between the state update and the next
  // effect run. Without this, a request fired during the same tick as a
  // successful login reads `null` from the bridge's stale closure.
  const tokenRef = useRef<string | null>(accessToken);
  tokenRef.current = accessToken;

  const setAccessToken = useCallback((token: string | null): void => {
    tokenRef.current = token;
    setAccessTokenState(token);
  }, []);

  const setRefreshFailed = useCallback((failed: boolean): void => {
    setRefreshFailedState(failed);
  }, []);

  const markRefreshComplete = useCallback((): void => {
    setRefreshPending(false);
  }, []);

  // Register the bridge so `apiFetch` (and the silent boot probe) can read
  // and write auth state without importing React. Registered once; the
  // `getAccessToken` callback reads `tokenRef.current` so it always returns
  // the latest value without re-running this effect.
  useEffect(() => {
    const unregister = registerAuthBridge({
      getAccessToken: () => tokenRef.current,
      setAccessToken,
      onRefreshFailed: () => {
        tokenRef.current = null;
        setAccessTokenState(null);
        setRefreshFailedState(true);
      },
    });
    return unregister;
  }, [setAccessToken]);

  const value = useMemo<AuthContextValue>(
    () => ({
      accessToken,
      setAccessToken,
      refreshPending,
      refreshFailed,
      setRefreshFailed,
      markRefreshComplete,
    }),
    [
      accessToken,
      setAccessToken,
      refreshPending,
      refreshFailed,
      setRefreshFailed,
      markRefreshComplete,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/** Read the AuthContext. Throws if used outside of `<AuthProvider>`. */
export function useAuthContext(): AuthContextValue {
  const value = useContext(AuthContext);
  if (value === null) {
    throw new Error(
      "useAuthContext must be used inside <AuthProvider>. Wrap the admin route subtree.",
    );
  }
  return value;
}
