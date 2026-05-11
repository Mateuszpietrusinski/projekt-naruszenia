/**
 * Pagination controls for the dashboard list.
 *
 * Renders a "X–Y z TOTAL" indicator and Previous / Next buttons that
 * jump by the active `limit`. Backend uses offset/limit pagination
 * (slice-admin-review Design Q5).
 */
import { Button } from "@/shared/ui/Button";

export interface PaginationControlsProps {
  total: number;
  returned: number;
  offset: number;
  limit: number;
  onChangeOffset: (next: number) => void;
}

export function PaginationControls({
  total,
  returned,
  offset,
  limit,
  onChangeOffset,
}: PaginationControlsProps): JSX.Element {
  const start = total === 0 ? 0 : offset + 1;
  const end = offset + returned;
  const canPrev = offset > 0;
  const canNext = offset + limit < total;

  return (
    <div className="flex items-center justify-between gap-3 rounded-md border border-slate-200 bg-white px-4 py-2 text-sm">
      <p className="text-slate-700" aria-live="polite">
        {start}–{end} z {total}
      </p>
      <div className="flex gap-2">
        <Button
          variant="secondary"
          onClick={() => onChangeOffset(Math.max(0, offset - limit))}
          disabled={!canPrev}
          aria-label="Poprzednia strona"
        >
          Poprzednia
        </Button>
        <Button
          variant="secondary"
          onClick={() => onChangeOffset(offset + limit)}
          disabled={!canNext}
          aria-label="Następna strona"
        >
          Następna
        </Button>
      </div>
    </div>
  );
}
