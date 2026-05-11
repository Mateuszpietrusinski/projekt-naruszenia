/**
 * URL-backed filter / pagination state for the dashboard.
 *
 * The URL search string is the source of truth (design.md §D5). All
 * setters write back through `useSearchParams`, which means every filter
 * change is reflected in the address bar and the back/forward buttons
 * naturally navigate between filter views.
 */
import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";

import {
  parseFilters,
  serialiseFilters,
  type ListFilter,
} from "../schemas/filterSchema";

export interface UseIncidentFiltersResult {
  /** Current snapshot parsed from the URL. */
  filter: ListFilter;
  /** Replace filter fields (other than pagination). Resets offset to 0. */
  setFilter: (patch: Partial<Omit<ListFilter, "limit" | "offset">>) => void;
  /** Replace the limit (page size). Resets offset to 0. */
  setLimit: (limit: number) => void;
  /** Set absolute offset. */
  setOffset: (offset: number) => void;
}

export function useIncidentFilters(): UseIncidentFiltersResult {
  const [searchParams, setSearchParams] = useSearchParams();

  const filter = useMemo(() => parseFilters(searchParams), [searchParams]);

  const writeFilter = useCallback(
    (next: ListFilter): void => {
      setSearchParams(serialiseFilters(next), { replace: false });
    },
    [setSearchParams],
  );

  const setFilter = useCallback(
    (patch: Partial<Omit<ListFilter, "limit" | "offset">>): void => {
      const next: ListFilter = {
        ...filter,
        ...patch,
        offset: 0,
      };
      // Drop keys that were explicitly cleared by the caller (set to undefined).
      for (const [key, value] of Object.entries(patch)) {
        if (value === undefined) {
          delete (next as unknown as Record<string, unknown>)[key];
        }
      }
      writeFilter(next);
    },
    [filter, writeFilter],
  );

  const setLimit = useCallback(
    (limit: number): void => {
      writeFilter({ ...filter, limit, offset: 0 });
    },
    [filter, writeFilter],
  );

  const setOffset = useCallback(
    (offset: number): void => {
      writeFilter({ ...filter, offset });
    },
    [filter, writeFilter],
  );

  return { filter, setFilter, setLimit, setOffset };
}
