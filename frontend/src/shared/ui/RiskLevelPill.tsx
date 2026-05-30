/**
 * Coloured + labelled pill encoding `RiskLevel`.
 *
 * Renders the colour swatch AND the Polish label so colour-blind users
 * still receive the signal (PRD-GAP-FA-03, design.md §D8). Sets
 * `aria-label` to the long-form Polish description.
 *
 * Colour map per design.md §D8:
 *  - LOW       = green
 *  - MEDIUM    = amber
 *  - HIGH      = orange
 *  - VERY_HIGH = red
 */
import type { RiskLevel } from "@/shared/types/admin";

export interface RiskLevelPillProps {
  /** Backend `RiskLevel`. */
  level: RiskLevel;
}

interface RiskVisual {
  /** Polish short label rendered inside the pill. */
  shortLabel: string;
  /** Polish long-form `aria-label`. */
  ariaLabel: string;
  /** Tailwind colour combination. */
  classes: string;
}

const RISK_VISUALS: Record<RiskLevel, RiskVisual> = {
  LOW: {
    shortLabel: "Niskie",
    ariaLabel: "Poziom ryzyka: niski",
    classes: "bg-green-100 text-green-900 dark:bg-green-900 dark:text-green-100",
  },
  MEDIUM: {
    shortLabel: "Średnie",
    ariaLabel: "Poziom ryzyka: średni",
    classes: "bg-amber-100 text-amber-900 dark:bg-amber-900 dark:text-amber-100",
  },
  HIGH: {
    shortLabel: "Wysokie",
    ariaLabel: "Poziom ryzyka: wysoki",
    classes: "bg-orange-200 text-orange-900 dark:bg-orange-800 dark:text-orange-100",
  },
  VERY_HIGH: {
    shortLabel: "Bardzo wysokie",
    ariaLabel: "Poziom ryzyka: bardzo wysoki",
    classes: "bg-red-200 text-red-900 dark:bg-red-800 dark:text-red-100",
  },
};

export function RiskLevelPill({ level }: RiskLevelPillProps): JSX.Element {
  const visual = RISK_VISUALS[level];
  return (
    <span
      aria-label={visual.ariaLabel}
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ${visual.classes}`}
      data-risk={level}
    >
      {visual.shortLabel}
    </span>
  );
}
