/**
 * Vitest suite for the `useSubmitIncident` mutation hook.
 *
 * Drives all four backend response branches through a mocked
 * `submitIncident` and asserts the hook's observable side-effects:
 *  - 201 → mode becomes `"confirmed"` and `publicId` is stored.
 *  - 422 → `setError` is called per field and `setFocus` lands on the
 *    first server-error field.
 *  - 429 → `cooldownSeconds` and `generalError` are exposed.
 *  - 500/network → `generalError` is exposed.
 */
import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { createElement } from "react";

import { useSubmitIncident } from "../hooks/useSubmitIncident";
import type { IncidentFormMode } from "../hooks/useIncidentForm";
import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import type { SubmitIncidentResult } from "../api/types";

vi.mock("../api/submitIncident", () => ({
  submitIncident: vi.fn(),
}));

// Re-import after the mock is registered so we get the mocked symbol.
import { submitIncident } from "../api/submitIncident";

const mockedSubmit = vi.mocked(submitIncident);

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false }, queries: { retry: false } },
  });
  return createElement(QueryClientProvider, { client }, children);
}

/** Minimal RHF methods stub — only the surface the hook touches. */
function makeMethods(): {
  methods: Parameters<typeof useSubmitIncident>[0]["methods"];
  setError: ReturnType<typeof vi.fn>;
  setFocus: ReturnType<typeof vi.fn>;
} {
  const setError = vi.fn();
  const setFocus = vi.fn();
  return {
    methods: { setError, setFocus } as unknown as Parameters<
      typeof useSubmitIncident
    >[0]["methods"],
    setError,
    setFocus,
  };
}

/** Minimal payload — content is irrelevant because submitIncident is mocked. */
const payload = {} as IncidentReportInput;

describe("useSubmitIncident", () => {
  beforeEach(() => {
    mockedSubmit.mockReset();
  });

  it("flips mode to confirmed and stores public_id on 201 success", async () => {
    const success: SubmitIncidentResult = {
      ok: true,
      public_id: "AHE-2026-042",
      status: "SUBMITTED",
      computed_risk_level: "MEDIUM",
    };
    mockedSubmit.mockResolvedValueOnce(success);

    const setMode = vi.fn<(next: IncidentFormMode) => void>();
    const setPublicId = vi.fn<(next: string | null) => void>();
    const { methods } = makeMethods();

    const { result } = renderHook(
      () => useSubmitIncident({ methods, setMode, setPublicId }),
      { wrapper },
    );

    await act(async () => {
      await result.current.onSubmit(payload);
    });

    await waitFor(() => {
      expect(setPublicId).toHaveBeenCalledWith("AHE-2026-042");
      expect(setMode).toHaveBeenLastCalledWith("confirmed");
    });
  });

  it("routes 422 field errors via setError and focuses the first one", async () => {
    const failure: SubmitIncidentResult = {
      ok: false,
      status: 422,
      fieldErrors: {
        reporter_email: "Field required",
        breach_type: "Field required",
      },
    };
    mockedSubmit.mockResolvedValueOnce(failure);

    const setMode = vi.fn<(next: IncidentFormMode) => void>();
    const setPublicId = vi.fn<(next: string | null) => void>();
    const { methods, setError, setFocus } = makeMethods();

    const { result } = renderHook(
      () => useSubmitIncident({ methods, setMode, setPublicId }),
      { wrapper },
    );

    await act(async () => {
      await result.current.onSubmit(payload);
    });

    await waitFor(() => {
      expect(setError).toHaveBeenCalledWith("reporter_email", {
        type: "server",
        message: "Field required",
      });
      expect(setError).toHaveBeenCalledWith("breach_type", {
        type: "server",
        message: "Field required",
      });
      expect(setFocus).toHaveBeenCalledWith("reporter_email");
    });
  });

  it("exposes retryAfterSeconds and generalError on 429", async () => {
    const failure: SubmitIncidentResult = {
      ok: false,
      status: 429,
      fieldErrors: {},
      retryAfterSeconds: 47,
      generalError: "Zbyt wiele prób. Spróbuj ponownie za 47 sekund.",
    };
    mockedSubmit.mockResolvedValueOnce(failure);

    const setMode = vi.fn<(next: IncidentFormMode) => void>();
    const setPublicId = vi.fn<(next: string | null) => void>();
    const { methods } = makeMethods();

    const { result } = renderHook(
      () => useSubmitIncident({ methods, setMode, setPublicId }),
      { wrapper },
    );

    await act(async () => {
      await result.current.onSubmit(payload);
    });

    await waitFor(() => {
      expect(result.current.cooldownSeconds).toBe(47);
      expect(result.current.generalError).toContain("47 sekund");
    });
  });

  it("exposes Polish generalError on network/500 failure", async () => {
    const failure: SubmitIncidentResult = {
      ok: false,
      status: 0,
      fieldErrors: {},
      generalError: "Nie udało się połączyć z serwerem. Sprawdź połączenie i spróbuj ponownie.",
    };
    mockedSubmit.mockResolvedValueOnce(failure);

    const setMode = vi.fn<(next: IncidentFormMode) => void>();
    const setPublicId = vi.fn<(next: string | null) => void>();
    const { methods } = makeMethods();

    const { result } = renderHook(
      () => useSubmitIncident({ methods, setMode, setPublicId }),
      { wrapper },
    );

    await act(async () => {
      await result.current.onSubmit(payload);
    });

    await waitFor(() => {
      expect(result.current.generalError).toContain("Nie udało się");
    });
  });
});
