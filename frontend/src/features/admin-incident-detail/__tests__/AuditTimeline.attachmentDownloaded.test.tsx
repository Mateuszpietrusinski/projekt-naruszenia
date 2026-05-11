/**
 * P1.6 timeline-renderer tests for `<AuditTimeline>`.
 *
 * Verifies:
 *  1. A first-class `event_type="ATTACHMENT_DOWNLOADED"` row renders the
 *     "Pobrano plik" label and the filename payload.
 *  2. A legacy `event_type="INCIDENT_UPDATED"` row whose
 *     `payload.kind="ATTACHMENT_DOWNLOADED"` ALSO renders with the same
 *     label and filename (the fallback per design.md §D5 risk note).
 *  3. An unrelated `INCIDENT_UPDATED` row (no `payload.kind`) does NOT
 *     accidentally surface as an attachment download.
 */
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AuditTimeline } from "../components/AuditTimeline";
import type { AuditEvent } from "../types";

function event(overrides: Partial<AuditEvent> & { event_id: string }): AuditEvent {
  return {
    event_id: overrides.event_id,
    event_type: overrides.event_type ?? "INCIDENT_CREATED",
    actor_id: overrides.actor_id ?? "11111111-1111-1111-1111-111111111111",
    created_at: overrides.created_at ?? "2026-05-09T10:00:00Z",
    actor_ip: overrides.actor_ip ?? null,
    payload: overrides.payload ?? {},
  } as AuditEvent;
}

describe("<AuditTimeline> — ATTACHMENT_DOWNLOADED renderer (P1.6)", () => {
  it("renders a first-class ATTACHMENT_DOWNLOADED row with label and filename", () => {
    render(
      <AuditTimeline
        events={[
          event({
            event_id: "e1",
            event_type: "ATTACHMENT_DOWNLOADED",
            payload: { filename_original: "report.pdf" },
          }),
        ]}
      />,
    );
    expect(screen.getByText("Pobrano plik")).toBeInTheDocument();
    expect(screen.getByText("report.pdf")).toBeInTheDocument();
  });

  it("renders a legacy INCIDENT_UPDATED + payload.kind=ATTACHMENT_DOWNLOADED row with the same visual", () => {
    // The shared AuditEventKind enum doesn't include "INCIDENT_UPDATED" (P1.6
    // promotes the kinds that used to live there). Cast the legacy literal so
    // we exercise the runtime fallback the renderer must keep alive.
    const legacy = {
      event_id: "e2",
      event_type: "INCIDENT_UPDATED" as unknown as AuditEvent["event_type"],
      actor_id: "11111111-1111-1111-1111-111111111111",
      created_at: "2026-05-08T10:00:00Z",
      actor_ip: null,
      payload: { kind: "ATTACHMENT_DOWNLOADED", filename_original: "old.pdf" },
    } satisfies AuditEvent;

    render(<AuditTimeline events={[legacy]} />);
    expect(screen.getByText("Pobrano plik")).toBeInTheDocument();
    expect(screen.getByText("old.pdf")).toBeInTheDocument();
  });

  it("does not promote an unrelated INCIDENT_UPDATED row to ATTACHMENT_DOWNLOADED", () => {
    const noisy = {
      event_id: "e3",
      event_type: "INCIDENT_UPDATED" as unknown as AuditEvent["event_type"],
      actor_id: null,
      created_at: "2026-05-08T11:00:00Z",
      actor_ip: null,
      payload: { kind: "SOMETHING_ELSE", note: "n/a" },
    } satisfies AuditEvent;
    render(<AuditTimeline events={[noisy]} />);
    expect(screen.queryByText("Pobrano plik")).toBeNull();
  });
});
