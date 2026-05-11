/* global Response, RequestInit */
/**
 * P1.4 conflict-flow component tests for `<IncidentPatchForm>`.
 *
 * Drives the form against a mocked `fetch` so the real apiFetch →
 * patchIncident → mutation chain runs. Verifies:
 *  1. When the backend returns 409 `version_conflict`, the form mounts the
 *     `<ConflictResolver>` per-field picker without unmounting itself
 *     (admin's unsaved edits in OTHER fields stay intact).
 *  2. Clicking "Użyj mojej" + "Wyślij ponownie" composes the body from the
 *     submitted state and re-PATCHes with `If-Match: "<current_version>"`.
 *  3. Clicking "Anuluj" closes the conflict surface without resubmitting.
 *
 * Pure component-level test — no router or QueryClient providers from the
 * page are required.
 */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { IncidentPatchForm } from "../components/IncidentPatchForm";
import type { IncidentDetail } from "../types";

function makeDetail(overrides: Partial<IncidentDetail> = {}): IncidentDetail {
  return {
    public_id: "AHE-2026-042",
    version: 1,
    status: "IN_REVIEW",
    risk_level: "MEDIUM",
    report_date: "2026-05-09",
    org_name: "Diploma Org",
    supervisory_authority_notified: false,
    audit_timeline: [],
    ...overrides,
  };
}

function mount(detail: IncidentDetail): void {
  const client = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0, staleTime: 0 },
      mutations: { retry: false },
    },
  });
  render(
    <QueryClientProvider client={client}>
      <IncidentPatchForm detail={detail} />
    </QueryClientProvider>,
  );
}

describe("<IncidentPatchForm> — 409 version_conflict flow", () => {
  beforeEach(() => {
    /* no-op */
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders <ConflictResolver> when the PATCH returns 409 version_conflict, without unmounting the form", async () => {
    const conflictBody = {
      detail: "version_conflict",
      current_version: 2,
      current_state: { status: "IN_REVIEW" },
      submitted_state: { status: "ESCALATED_UODO" },
    };
    const fetchSpy = vi
      .fn<(input: string, init?: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(
        new Response(JSON.stringify(conflictBody), {
          status: 409,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchSpy);

    mount(makeDetail({ version: 1, status: "IN_REVIEW" }));

    const user = userEvent.setup();
    // Change status from IN_REVIEW → ESCALATED_UODO.
    await user.selectOptions(
      screen.getByRole("combobox", { name: /Status/u }),
      "ESCALATED_UODO",
    );
    await user.click(screen.getByRole("button", { name: /Zapisz zmiany/u }));

    // The conflict surface mounts inline.
    await waitFor(() => {
      expect(
        screen.getByRole("alertdialog", {
          name: /Konflikt wersji/u,
        }),
      ).toBeInTheDocument();
    });
    // The form itself is still in the DOM.
    expect(
      screen.getByRole("heading", { name: /Aktualizacja zgłoszenia/u }),
    ).toBeInTheDocument();
    // Server + mine cells are rendered with the right values.
    expect(screen.getByTestId("conflict-server-status")).toHaveTextContent(
      "IN_REVIEW",
    );
    expect(screen.getByTestId("conflict-mine-status")).toHaveTextContent(
      "ESCALATED_UODO",
    );

    // First call carried If-Match: "1" (the original version).
    const firstInit = fetchSpy.mock.calls[0]?.[1];
    const firstHeaders = (firstInit?.headers as Record<string, string>) ?? {};
    expect(firstHeaders["If-Match"]).toBe('"1"');
  });

  it('"Użyj mojej" → "Wyślij ponownie" re-PATCHes with If-Match: "2" and the submitted body', async () => {
    const conflictBody = {
      detail: "version_conflict",
      current_version: 2,
      current_state: { status: "IN_REVIEW" },
      submitted_state: { status: "ESCALATED_UODO" },
    };
    const successBody = {
      public_id: "AHE-2026-042",
      version: 3,
      status: "ESCALATED_UODO",
      risk_level: "MEDIUM",
      report_date: "2026-05-09",
      org_name: "Diploma Org",
      supervisory_authority_notified: false,
      audit_timeline: [],
    };
    const fetchSpy = vi
      .fn<(input: string, init?: RequestInit) => Promise<Response>>()
      // First PATCH → 409 conflict.
      .mockResolvedValueOnce(
        new Response(JSON.stringify(conflictBody), {
          status: 409,
          headers: { "Content-Type": "application/json" },
        }),
      )
      // Retry PATCH after the admin resolves the conflict → 200.
      .mockResolvedValueOnce(
        new Response(JSON.stringify(successBody), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchSpy);

    mount(makeDetail({ version: 1, status: "IN_REVIEW" }));
    const user = userEvent.setup();

    await user.selectOptions(
      screen.getByRole("combobox", { name: /Status/u }),
      "ESCALATED_UODO",
    );
    await user.click(screen.getByRole("button", { name: /Zapisz zmiany/u }));

    await waitFor(() => {
      expect(
        screen.getByRole("alertdialog", { name: /Konflikt wersji/u }),
      ).toBeInTheDocument();
    });

    // The default per-row choice is "mine", so we can submit immediately.
    await user.click(
      screen.getByTestId("conflict-resolver-submit"),
    );

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledTimes(2);
    });

    const retryInit = fetchSpy.mock.calls[1]?.[1];
    const retryHeaders = (retryInit?.headers as Record<string, string>) ?? {};
    expect(retryHeaders["If-Match"]).toBe('"2"');
    const retryBody = JSON.parse(
      (retryInit?.body as string | undefined) ?? "{}",
    ) as Record<string, unknown>;
    expect(retryBody).toEqual({ status: "ESCALATED_UODO" });

    // The conflict surface unmounts after the successful retry.
    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).toBeNull();
    });
  });

  it('"Anuluj" closes the conflict surface and does not send another PATCH', async () => {
    const conflictBody = {
      detail: "version_conflict",
      current_version: 2,
      current_state: { status: "IN_REVIEW" },
      submitted_state: { status: "ESCALATED_UODO" },
    };
    const fetchSpy = vi
      .fn<(input: string, init?: RequestInit) => Promise<Response>>()
      .mockResolvedValueOnce(
        new Response(JSON.stringify(conflictBody), {
          status: 409,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchSpy);

    mount(makeDetail({ version: 1, status: "IN_REVIEW" }));
    const user = userEvent.setup();

    await user.selectOptions(
      screen.getByRole("combobox", { name: /Status/u }),
      "ESCALATED_UODO",
    );
    await user.click(screen.getByRole("button", { name: /Zapisz zmiany/u }));

    await waitFor(() => {
      expect(
        screen.getByRole("alertdialog", { name: /Konflikt wersji/u }),
      ).toBeInTheDocument();
    });

    await user.click(screen.getByTestId("conflict-resolver-cancel"));

    await waitFor(() => {
      expect(screen.queryByRole("alertdialog")).toBeNull();
    });
    // Only the initial PATCH fired; no retry.
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });
});
