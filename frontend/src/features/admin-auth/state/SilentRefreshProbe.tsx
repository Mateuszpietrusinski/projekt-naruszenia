/**
 * Side-effect-only child component that issues the boot-time silent refresh.
 *
 * Lives separately from `<AuthProvider>` because `useAuth` depends on the
 * `QueryClientProvider` being in scope — which in turn must be mounted
 * outside the auth context (App.tsx). Putting the probe in a child keeps
 * the context provider portable and the probe testable in isolation.
 */
import { useEffect } from "react";

import { useAuth } from "../hooks/useAuth";
import { useAuthContext } from "./AuthContext";

export function SilentRefreshProbe(): null {
  const { runSilentRefresh } = useAuth();
  const { markRefreshComplete } = useAuthContext();

  useEffect(() => {
    let cancelled = false;
    void (async (): Promise<void> => {
      await runSilentRefresh();
      if (!cancelled) {
        markRefreshComplete();
      }
    })();
    return () => {
      cancelled = true;
    };
    // Run the probe exactly once on mount. `runSilentRefresh` is wrapped in
    // useCallback so its identity is stable across renders, but eslint
    // doesn't know that across module boundaries. Deliberate single-shot.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return null;
}
