/**
 * Coloured + labelled status badge encoding `IncidentStatus`.
 *
 * Renders the colour swatch AND the localised label so colour-blind users
 * still receive the signal (PRD-GAP-FA-03, design.md §D8). Sets
 * `aria-label` to the long-form Polish description for screen readers.
 *
 * The seven statuses map to the palette defined in design.md §D8:
 *  - SUBMITTED         = neutral grey
 *  - IN_REVIEW         = blue
 *  - PENDING_INFO      = amber
 *  - ESCALATED_UODO    = red
 *  - CLOSED_NO_BREACH  = green
 *  - CLOSED_RESOLVED   = green
 *  - ARCHIVED          = slate
 */
import type { IncidentStatus } from "@/shared/types/admin";

export interface StatusBadgeProps {
  /** Backend `IncidentStatus`. */
  status: IncidentStatus;
}

interface StatusVisual {
  /** Polish short label rendered inside the badge. */
  shortLabel: string;
  /** Polish long-form `aria-label` text. */
  ariaLabel: string;
  /** Tailwind background + text colour combination. */
  classes: string;
}

const STATUS_VISUALS: Record<IncidentStatus, StatusVisual> = {
  SUBMITTED: {
    shortLabel: "Nowe",
    ariaLabel: "Status: zgłoszone",
    classes: "bg-slate-200 text-slate-800 dark:bg-slate-700 dark:text-slate-100",
  },
  IN_REVIEW: {
    shortLabel: "W analizie",
    ariaLabel: "Status: w analizie",
    classes: "bg-blue-100 text-blue-900 dark:bg-blue-900 dark:text-blue-100",
  },
  PENDING_INFO: {
    shortLabel: "Oczekuje",
    ariaLabel: "Status: oczekuje na uzupełnienie",
    classes: "bg-amber-100 text-amber-900 dark:bg-amber-900 dark:text-amber-100",
  },
  ESCALATED_UODO: {
    shortLabel: "UODO",
    ariaLabel: "Status: zgłoszone do UODO",
    classes: "bg-red-100 text-red-900 dark:bg-red-900 dark:text-red-100",
  },
  CLOSED_NO_BREACH: {
    shortLabel: "Bez naruszenia",
    ariaLabel: "Status: zamknięte — brak naruszenia",
    classes: "bg-green-100 text-green-900 dark:bg-green-900 dark:text-green-100",
  },
  CLOSED_RESOLVED: {
    shortLabel: "Zamknięte",
    ariaLabel: "Status: zamknięte — rozwiązane",
    classes: "bg-green-100 text-green-900 dark:bg-green-900 dark:text-green-100",
  },
  ARCHIVED: {
    shortLabel: "Archiwum",
    ariaLabel: "Status: zarchiwizowane",
    classes: "bg-slate-300 text-slate-900 dark:bg-slate-600 dark:text-slate-100",
  },
};

export function StatusBadge({ status }: StatusBadgeProps): JSX.Element {
  const visual = STATUS_VISUALS[status];
  return (
    <span
      role="status"
      aria-label={visual.ariaLabel}
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${visual.classes}`}
      data-status={status}
    >
      {visual.shortLabel}
    </span>
  );
}
