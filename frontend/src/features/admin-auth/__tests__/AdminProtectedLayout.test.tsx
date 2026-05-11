/* global Response */
/**
 * Unit tests for `<AdminProtectedLayout>`.
 *
 * Three branches: spinner (refresh in flight), redirect (refresh failed),
 * outlet (token present). Each scenario fully isolates the AuthProvider
 * + a stubbed `fetch` so no real network round-trip occurs.
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { AdminProtectedLayout } from "../components/AdminProtectedLayout";
import { AuthProvider } from "../state/AuthContext";
import { SilentRefreshProbe } from "../state/SilentRefreshProbe";
import { resetAuthBridgeForTests } from "@/shared/api/authBridge";
import { resetApiFetchForTests } from "@/shared/api/apiFetch";

function makeClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  });
}

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("<AdminProtectedLayout>", () => {
  beforeEach(() => {
    resetAuthBridgeForTests();
    resetApiFetchForTests();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    cleanup();
  });

  it("renders a spinner while the silent refresh is in flight", async () => {
    // `fetch` returns a promise that never resolves so the probe stays pending.
    const pending = new Promise<Response>(() => {
      /* never resolves */
    });
    vi.stubGlobal("fetch", vi.fn(() => pending));

    render(
      <QueryClientProvider client={makeClient()}>
        <MemoryRouter initialEntries={["/admin"]}>
          <AuthProvider>
            <SilentRefreshProbe />
            <Routes>
              <Route element={<AdminProtectedLayout />}>
                <Route path="/admin" element={<p>protected outlet</p>} />
              </Route>
              <Route path="/admin/login" element={<p>login page</p>} />
            </Routes>
          </AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    expect(
      await screen.findByText("Weryfikacja sesji administratora"),
    ).toBeInTheDocument();
    expect(screen.queryByText("protected outlet")).toBeNull();
    expect(screen.queryByText("login page")).toBeNull();
  });

  it("redirects to /admin/login when the silent refresh fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => jsonResponse(401, { detail: "invalid_refresh_token" })),
    );

    render(
      <QueryClientProvider client={makeClient()}>
        <MemoryRouter initialEntries={["/admin"]}>
          <AuthProvider>
            <SilentRefreshProbe />
            <Routes>
              <Route element={<AdminProtectedLayout />}>
                <Route path="/admin" element={<p>protected outlet</p>} />
              </Route>
              <Route path="/admin/login" element={<p>login page</p>} />
            </Routes>
          </AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("login page")).toBeInTheDocument();
    });
    expect(screen.queryByText("protected outlet")).toBeNull();
  });

  it("renders the outlet when the silent refresh yields an access token", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        jsonResponse(200, {
          access_token: "test-jwt",
          expires_in: 900,
        }),
      ),
    );

    render(
      <QueryClientProvider client={makeClient()}>
        <MemoryRouter initialEntries={["/admin"]}>
          <AuthProvider>
            <SilentRefreshProbe />
            <Routes>
              <Route element={<AdminProtectedLayout />}>
                <Route path="/admin" element={<p>protected outlet</p>} />
              </Route>
              <Route path="/admin/login" element={<p>login page</p>} />
            </Routes>
          </AuthProvider>
        </MemoryRouter>
      </QueryClientProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText("protected outlet")).toBeInTheDocument();
    });
    expect(screen.queryByText("login page")).toBeNull();
  });
});
