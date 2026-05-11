/* global Response, RequestInit */
/**
 * P1.2 integration test — backend's new structural 422 envelope routes to
 * the offending field via React Hook Form.
 *
 * The backend half of P1.2 (a parallel agent's slice work) reshapes
 * domain `IncidentValidationError` subclasses into FastAPI's native
 * `{detail:[{loc, msg, type}]}` envelope. The frontend's `parseValidationError`
 * already understands that shape. This test exercises the wire path
 * end-to-end:
 *
 *   useSubmitIncident
 *     → submitIncident (real)
 *       → httpJson (real) → fetch (stubbed) → 422 envelope
 *     → parseValidationError (real)
 *   → RHF `setError` per field
 *
 * Asserts: when the backend returns a 422 with
 * `{detail:[{loc:["body","supervisory_notification_date"], msg:"Wymagana...",
 * type:"value_error.supervisory_date_required"}]}`, the
 * `methods.setError("supervisory_notification_date", { type: "server",
 * message: "Wymagana..." })` call is made AND `setFocus` lands on that
 * field. Driving this directly (rather than mounting the full form which
 * would require ~30 input fills to pass Zod) keeps the test focused on
 * the load-bearing routing contract.
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ReactNode } from "react";
import { createElement } from "react";

import { useSubmitIncident } from "../hooks/useSubmitIncident";
import type { IncidentReportInput } from "../schemas/IncidentReportSchema";
import type { IncidentFormMode } from "../hooks/useIncidentForm";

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

/** Payload shape isn't validated by Zod here — the chain only needs an object. */
const minimalPayload = {} as IncidentReportInput;

describe("P1.2 — backend 422 envelope routes via RHF", () => {
  beforeEach(() => {
    // Each test stubs fetch on its own.
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("routes a single-field business-rule rejection (supervisory_notification_date) to that field", async () => {
    const envelope = {
      detail: [
        {
          loc: ["body", "supervisory_notification_date"],
          msg: "Wymagane, gdy zgłoszenie do UODO jest zaznaczone.",
          type: "value_error.supervisory_date_required",
        },
      ],
    };
    const fetchSpy = vi
      .fn<(input: string, init: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(
        new Response(JSON.stringify(envelope), {
          status: 422,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchSpy);

    const setMode = vi.fn<(next: IncidentFormMode) => void>();
    const setPublicId = vi.fn<(next: string | null) => void>();
    const { methods, setError, setFocus } = makeMethods();

    const { result } = renderHook(
      () => useSubmitIncident({ methods, setMode, setPublicId }),
      { wrapper },
    );

    await act(async () => {
      await result.current.onSubmit(minimalPayload);
    });

    await waitFor(() => {
      expect(setError).toHaveBeenCalledWith("supervisory_notification_date", {
        type: "server",
        message: "Wymagane, gdy zgłoszenie do UODO jest zaznaczone.",
      });
      expect(setFocus).toHaveBeenCalledWith("supervisory_notification_date");
    });
    // Mode rolls back to editing so the form stays mounted.
    expect(setMode).toHaveBeenLastCalledWith("editing");
    expect(setPublicId).not.toHaveBeenCalled();
    // The new envelope strips the leading "body" segment — the call must
    // NOT contain it.
    const calls = setError.mock.calls as Array<[string, unknown]>;
    expect(calls.some(([field]) => field === "body.supervisory_notification_date")).toBe(false);
  });

  it("routes a multi-field business-rule rejection (dpo + controller) onto the right fields", async () => {
    const envelope = {
      detail: [
        {
          loc: ["body", "dpo_email"],
          msg: "Pole jest wymagane, gdy organizacja ma IOD.",
          type: "value_error.dpo_contact_required",
        },
        {
          loc: ["body", "breach_cause_detail"],
          msg: "Wymagane, gdy przyczyna naruszenia to OTHER.",
          type: "value_error.breach_cause_detail_required",
        },
      ],
    };
    const fetchSpy = vi
      .fn<(input: string, init: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(
        new Response(JSON.stringify(envelope), {
          status: 422,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchSpy);

    const setMode = vi.fn<(next: IncidentFormMode) => void>();
    const setPublicId = vi.fn<(next: string | null) => void>();
    const { methods, setError, setFocus } = makeMethods();

    const { result } = renderHook(
      () => useSubmitIncident({ methods, setMode, setPublicId }),
      { wrapper },
    );

    await act(async () => {
      await result.current.onSubmit(minimalPayload);
    });

    await waitFor(() => {
      expect(setError).toHaveBeenCalledWith("dpo_email", {
        type: "server",
        message: "Pole jest wymagane, gdy organizacja ma IOD.",
      });
      expect(setError).toHaveBeenCalledWith("breach_cause_detail", {
        type: "server",
        message: "Wymagane, gdy przyczyna naruszenia to OTHER.",
      });
      // setFocus lands on the FIRST field in the envelope (PRD-GAP-FE-01).
      expect(setFocus).toHaveBeenCalledWith("dpo_email");
    });
  });
});
