/**
 * Public barrel for `admin-auth`.
 *
 * Only these names cross the feature boundary. Sibling features
 * (`admin-dashboard`, `admin-incident-detail`) MUST NOT reach past this
 * surface — `eslint-plugin-import`'s `no-restricted-paths` rule enforces
 * the boundary in CI.
 */
export { AuthProvider, useAuthContext } from "./state/AuthContext";
export { SilentRefreshProbe } from "./state/SilentRefreshProbe";
export { AdminProtectedLayout } from "./components/AdminProtectedLayout";
export { LoginPage } from "./components/LoginPage";
export { LogoutButton } from "./components/LogoutButton";
export { useAuth } from "./hooks/useAuth";
export { useAccessToken } from "./hooks/useAccessToken";
