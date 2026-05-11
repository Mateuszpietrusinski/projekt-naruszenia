/**
 * Integration test for chore-quality-pass P1.2 — backend business-rule 422
 * envelopes are routed to the offending RHF field.
 *
 * Mocks the `httpJson` shared transport so `submitIncident` produces the
 * `result.ok === false` / `status === 422` discriminated branch with the
 * FastAPI-shaped `{ detail: [{ loc: ["body", ...], msg, type }] }` envelope
 * the backend now emits for business-rule violations. The hook under test
 * (`useSubmitIncident`) must fan the parsed `fieldErrors` into
 * `methods.setError(field, ...)` and call `setFocus` on the first one — the
 * silent-divergence path closed by this change.
 */
import { act, renderHook, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { createElement } from "react";
import type { ReactNode } from "react";

import { useSubmitIncident } from "../hooks/useSubmitIncident";
import type { IncidentFormMode } from "../hooks/useIncidentForm";
import type { IncidentReportInput } from "../schemas/IncidentReportSchema";

vi.mock("@/shared/api/httpClient", () => ({
  httpJson: vi.fn(),
}));

import { httpJson } from "@/shared/api/httpClient";

const mockedHttp = vi.mocked(httpJson);

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({
    defaultOptions: { mutations: { retry: false }, queries: { retry: false } },
  });
  return createElement(QueryClientProvider, { client }, children);
}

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

const payload = {
  reporter_anonymous: true,
  supervisory_authority_notified: true,
  org_has_dpo: true,
  breach_cause: "HUMAN_ERROR",
  subjects_notified: true,
} as unknown as IncidentReportInput;

describe("useSubmitIncident — backend business-rule routing (PRD-033 + PRD-034)", () => {
  beforeEach(() => {
    mockedHttp.mockReset();
  });

  it("routes the supervisory_date_required 422 envelope to the supervisory_notification_date field", async () => {
    // The exact envelope shape the new backend emits.
    mockedHttp.mockResolvedValueOnce({
      ok: false,
      status: 422,
      body: {
        detail: [
          {
            loc: ["body", "supervisory_notification_date"],
            msg: "Zaznaczenie zgłoszenia do organu nadzorczego wymaga podania daty zgłoszenia.",
            type: "supervisory_date_required",
          },
        ],
      },
    });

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
      expect(setError).toHaveBeenCalledWith("supervisory_notification_date", {
        type: "server",
        message: expect.stringContaining("organu nadzorczego"),
      });
      expect(setFocus).toHaveBeenCalledWith("supervisory_notification_date");
    });
  });

  it("routes the dpo_contact_required 422 envelope to the dpo_email field", async () => {
    mockedHttp.mockResolvedValueOnce({
      ok: false,
      status: 422,
      body: {
        detail: [
          {
            loc: ["body", "dpo_email"],
            msg: "Gdy organizacja powołała IOD, wymagane są imię i nazwisko oraz e-mail IOD.",
            type: "dpo_contact_required",
          },
        ],
      },
    });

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
      expect(setError).toHaveBeenCalledWith("dpo_email", {
        type: "server",
        message: expect.stringContaining("IOD"),
      });
      expect(setFocus).toHaveBeenCalledWith("dpo_email");
    });
  });
});
