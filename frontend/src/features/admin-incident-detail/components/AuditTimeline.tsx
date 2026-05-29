/**
 * Read-only DFIR-IRIS-style vertical timeline (PRD-009, PRD-019,
 * PRD-GAP-FA-04, design.md §D7).
 *
 * One row per event, oldest-first (the backend already sorts this way per
 * `slice-admin-review` Scenario 12). Each row shows:
 *   - a colour-keyed marker per `event_type`,
 *   - `event_type`, the actor label (UUID prefix or "system"), and the
 *     local timestamp with the ISO-8601 string in `title`,
 *   - an event-type-specific payload renderer.
 *
 * No edit / delete / PATCH affordances. The component is presentational.
 *
 * P1.6 (design.md §D5): `ATTACHMENT_DOWNLOADED` is a first-class
 * `event_type` value. Historical rows written before that change still carry
 * `event_type="INCIDENT_UPDATED" + payload.kind="ATTACHMENT_DOWNLOADED"`;
 * the renderer keeps that legacy fallback so the audit trail stays
 * continuous.
 */
import { RiskLevelPill } from "@/shared/ui/RiskLevelPill";
import type { AuditEventKind, RiskLevel } from "@/shared/types/admin";

import type { AuditEvent } from "../types";

/**
 * Resolve a legacy `INCIDENT_UPDATED` event to its effective kind by reading
 * `payload.kind`. Returns the original `event_type` if no override applies.
 *
 * Only `ATTACHMENT_DOWNLOADED` is recognised — that's the one P1.6
 * promotes; other historical `payload.kind` values are left as-is so they
 * surface via the unknown-event fallback at the bottom of the renderer.
 */
function effectiveKind(event: AuditEvent): AuditEventKind | string {
  const raw = event.event_type as string;
  if (raw === "INCIDENT_UPDATED") {
    const payloadKind =
      typeof event.payload["kind"] === "string"
        ? (event.payload["kind"] as string)
        : "";
    if (payloadKind === "ATTACHMENT_DOWNLOADED") {
      return "ATTACHMENT_DOWNLOADED";
    }
  }
  return raw;
}

const KIND_LABELS: Record<AuditEventKind, string> = {
  INCIDENT_CREATED: "Utworzono zgłoszenie",
  STATUS_CHANGED: "Zmiana statusu",
  NOTE_ADDED: "Dodano notatkę",
  RISK_LEVEL_SET: "Zmiana poziomu ryzyka",
  SUPERVISORY_DATE_SET: "Zapisano datę zgłoszenia UODO",
  ATTACHMENT_UPLOADED: "Załączono plik",
  ATTACHMENT_DOWNLOADED: "Pobrano plik",
  LOGIN_SUCCESS: "Logowanie",
  LOGIN_FAILURE: "Nieudane logowanie",
  LOGOUT: "Wylogowanie",
  REFRESH_FAILURE: "Nieudane odświeżenie sesji",
  EXPORT_CSV: "Eksport rejestru CSV",
  EXPORT_UODO_DRAFT: "Eksport projektu UODO",
  IP_ANONYMISED: "Anonimizacja IP",
  ARCHIVAL_DELETION: "Usunięcie archiwalne",
};

const KIND_DOT_CLASSES: Record<AuditEventKind, string> = {
  INCIDENT_CREATED: "bg-slate-400",
  STATUS_CHANGED: "bg-blue-500",
  NOTE_ADDED: "bg-slate-500",
  RISK_LEVEL_SET: "bg-amber-500",
  SUPERVISORY_DATE_SET: "bg-amber-500",
  ATTACHMENT_UPLOADED: "bg-green-500",
  ATTACHMENT_DOWNLOADED: "bg-green-500",
  LOGIN_SUCCESS: "bg-slate-400",
  LOGIN_FAILURE: "bg-red-500",
  LOGOUT: "bg-slate-400",
  REFRESH_FAILURE: "bg-red-500",
  EXPORT_CSV: "bg-purple-500",
  EXPORT_UODO_DRAFT: "bg-purple-500",
  IP_ANONYMISED: "bg-slate-400",
  ARCHIVAL_DELETION: "bg-slate-500",
};

/** Short actor label: "system" for null actors, UUID prefix otherwise. */
function actorLabel(actorId: string | null): string {
  if (actorId === null) return "system";
  return actorId.slice(0, 8);
}

/** Locale-formatted timestamp, with the original ISO available via `title`. */
function TimestampCell({ iso }: { iso: string }): JSX.Element {
  const date = new Date(iso);
  const text = Number.isNaN(date.valueOf()) ? iso : date.toLocaleString("pl-PL");
  return (
    <time dateTime={iso} title={iso} className="text-xs text-slate-600">
      {text}
    </time>
  );
}

/** Read a string field from the loose payload, returning "" on miss. */
function payloadString(payload: Record<string, unknown>, key: string): string {
  const value = payload[key];
  return typeof value === "string" ? value : "";
}

function payloadNumber(payload: Record<string, unknown>, key: string): number | null {
  const value = payload[key];
  return typeof value === "number" ? value : null;
}

/** Event-type-specific payload renderer. */
function PayloadRenderer({ event }: { event: AuditEvent }): JSX.Element | null {
  // P1.6: derive the effective kind so legacy `INCIDENT_UPDATED +
  // payload.kind=ATTACHMENT_DOWNLOADED` rows render with the same visual as
  // first-class `ATTACHMENT_DOWNLOADED` rows.
  const kind = effectiveKind(event);
  const { payload } = event;

  if (kind === "STATUS_CHANGED") {
    const oldStatus = payloadString(payload, "old_status");
    const newStatus = payloadString(payload, "new_status");
    if (oldStatus.length === 0 && newStatus.length === 0) return null;
    return (
      <p className="text-sm text-slate-700">
        <span className="font-mono">{oldStatus || "—"}</span>
        <span aria-hidden="true"> → </span>
        <span className="font-mono">{newStatus || "—"}</span>
      </p>
    );
  }

  if (kind === "NOTE_ADDED") {
    const note = payloadString(payload, "note") || payloadString(payload, "text");
    if (note.length === 0) return null;
    const preview = note.length > 200 ? `${note.slice(0, 200)}…` : note;
    return <p className="text-sm text-slate-700">{preview}</p>;
  }

  if (kind === "RISK_LEVEL_SET") {
    const raw = payloadString(payload, "new_risk_level") || payloadString(payload, "risk_level");
    if (raw.length === 0) return null;
    const safe = (["LOW", "MEDIUM", "HIGH", "VERY_HIGH"] as const).includes(
      raw as RiskLevel,
    );
    return safe ? <RiskLevelPill level={raw as RiskLevel} /> : null;
  }

  if (kind === "ATTACHMENT_UPLOADED" || kind === "ATTACHMENT_DOWNLOADED") {
    const filename = payloadString(payload, "filename_original") || payloadString(payload, "filename");
    if (filename.length === 0) return null;
    return <p className="text-sm text-slate-700">{filename}</p>;
  }

  if (kind === "EXPORT_CSV") {
    const rows = payloadNumber(payload, "row_count");
    return (
      <p className="text-sm text-slate-700">
        Wierszy: {rows ?? "—"}
      </p>
    );
  }

  if (kind === "EXPORT_UODO_DRAFT") {
    const id = payloadString(payload, "incident_public_id");
    return <p className="text-sm text-slate-700">{id || "—"}</p>;
  }

  if (kind === "IP_ANONYMISED") {
    return (
      <p className="text-sm text-slate-700">
        IP anonimizowane (job systemowy)
      </p>
    );
  }

  return null;
}

export interface AuditTimelineProps {
  events: ReadonlyArray<AuditEvent>;
}

export function AuditTimeline({ events }: AuditTimelineProps): JSX.Element {
  if (events.length === 0) {
    return (
      <p className="rounded-md border border-dashed border-slate-300 bg-white p-4 text-sm text-slate-600">
        Brak zdarzeń w historii.
      </p>
    );
  }

  return (
    <ol className="relative space-y-4 border-l border-slate-200 pl-6">
      {events.map((event) => {
        const resolvedKind = effectiveKind(event);
        const dotClass =
          KIND_DOT_CLASSES[resolvedKind as AuditEventKind] ?? "bg-slate-400";
        const label =
          KIND_LABELS[resolvedKind as AuditEventKind] ??
          (resolvedKind as string);
        return (
          <li key={event.event_id} className="relative">
            <span
              aria-hidden="true"
              className={`absolute -left-[31px] top-1 h-3 w-3 rounded-full ring-2 ring-white ${dotClass}`}
            />
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p className="text-sm font-semibold text-slate-800">{label}</p>
              <TimestampCell iso={event.created_at} />
            </div>
            <p className="text-xs text-slate-600">
              autor: <span className="font-mono">{actorLabel(event.actor_id)}</span>
            </p>
            <PayloadRenderer event={event} />
          </li>
        );
      })}
    </ol>
  );
}
