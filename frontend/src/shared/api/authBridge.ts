/* global Event, EventTarget */
/**
 * Module-level bridge between React's `AuthContext` and the React-free
 * `apiFetch` HTTP wrapper (design.md §D3).
 *
 * The wrapper must NOT import React (to keep it tree-shake-friendly and to
 * keep the auth state out of the request layer's static API surface). The
 * `<AuthProvider>` registers a small set of getters/setters here so the
 * wrapper can:
 *   1. Read the current access token before adding `Authorization` header.
 *   2. Write a freshly-refreshed token back into context.
 *   3. Trigger the "refresh failed → redirect to login" flow.
 *
 * The `redirect-to-login` event is dispatched via a tiny `EventTarget`
 * singleton so a router-aware listener (mounted in `App.tsx`) can do the
 * actual `<Navigate>` without coupling the request layer to react-router.
 */

export interface AuthBridge {
  /** Read the access token currently in `AuthContext`. */
  getAccessToken: () => string | null;
  /** Write a new access token into `AuthContext`. */
  setAccessToken: (token: string | null) => void;
  /** Clear context state and prompt the redirect listener. */
  onRefreshFailed: () => void;
}

interface BridgeRegistry {
  bridge: AuthBridge | null;
  redirectTarget: EventTarget;
}

const REDIRECT_EVENT_NAME = "admin-auth:redirect-to-login";

function makeRegistry(): BridgeRegistry {
  return {
    bridge: null,
    redirectTarget: new EventTarget(),
  };
}

// Hold the registry on a global so HMR / multiple module copies don't fork it.
// `globalThis` is the cross-environment portable global.
interface RegistryHost {
  __naruszeniaAuthBridge?: BridgeRegistry;
}

function host(): RegistryHost {
  return globalThis as unknown as RegistryHost;
}

function registry(): BridgeRegistry {
  const ref = host();
  if (!ref.__naruszeniaAuthBridge) {
    ref.__naruszeniaAuthBridge = makeRegistry();
  }
  return ref.__naruszeniaAuthBridge;
}

/**
 * Install the bridge. Returns an unregister function so the React effect
 * can deregister on unmount.
 */
export function registerAuthBridge(bridge: AuthBridge): () => void {
  registry().bridge = bridge;
  return () => {
    if (registry().bridge === bridge) {
      registry().bridge = null;
    }
  };
}

/** Read the current access token via the bridge. Null when not registered. */
export function getAccessToken(): string | null {
  return registry().bridge?.getAccessToken() ?? null;
}

/** Write a new access token via the bridge. No-op when not registered. */
export function setAccessToken(token: string | null): void {
  registry().bridge?.setAccessToken(token);
}

/** Notify the bridge that a refresh attempt definitively failed. */
export function notifyRefreshFailed(): void {
  registry().bridge?.onRefreshFailed();
}

/** Listen for `redirect-to-login` requests. Returns an unsubscribe. */
export function onRedirectToLogin(listener: () => void): () => void {
  const target = registry().redirectTarget;
  const handler = (): void => listener();
  target.addEventListener(REDIRECT_EVENT_NAME, handler);
  return () => target.removeEventListener(REDIRECT_EVENT_NAME, handler);
}

/** Dispatch the `redirect-to-login` event. */
export function emitRedirectToLogin(): void {
  registry().redirectTarget.dispatchEvent(new Event(REDIRECT_EVENT_NAME));
}

/** Test-only: drop the bridge so registries don't leak between specs. */
export function resetAuthBridgeForTests(): void {
  host().__naruszeniaAuthBridge = makeRegistry();
}
