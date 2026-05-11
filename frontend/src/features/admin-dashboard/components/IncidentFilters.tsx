/* global HTMLSelectElement, HTMLInputElement */
/**
 * Filter panel for the dashboard.
 *
 * Polish-labelled controls for `status`, `risk_level`, `date_from`,
 * `date_to`, and a `reporter_email` partial-match input. Every change
 * pushes through `setFilter`, which writes back to the URL — so the
 * controls behave as a controlled, URL-driven form.
 */
import type { IncidentStatus, RiskLevel } from "@/shared/types/admin";
import { Button } from "@/shared/ui/Button";

import type { ListFilter } from "../schemas/filterSchema";

export interface IncidentFiltersProps {
  filter: ListFilter;
  setFilter: (
    patch: Partial<Omit<ListFilter, "limit" | "offset">>,
  ) => void;
}

const STATUS_OPTIONS: ReadonlyArray<{ value: IncidentStatus; label: string }> = [
  { value: "SUBMITTED", label: "Zgłoszone" },
  { value: "IN_REVIEW", label: "W analizie" },
  { value: "PENDING_INFO", label: "Oczekuje uzupełnienia" },
  { value: "ESCALATED_UODO", label: "Eskalowane do UODO" },
  { value: "CLOSED_NO_BREACH", label: "Zamknięte — brak naruszenia" },
  { value: "CLOSED_RESOLVED", label: "Zamknięte — rozwiązane" },
  { value: "ARCHIVED", label: "Zarchiwizowane" },
];

const RISK_OPTIONS: ReadonlyArray<{ value: RiskLevel; label: string }> = [
  { value: "LOW", label: "Niskie" },
  { value: "MEDIUM", label: "Średnie" },
  { value: "HIGH", label: "Wysokie" },
  { value: "VERY_HIGH", label: "Bardzo wysokie" },
];

export function IncidentFilters({
  filter,
  setFilter,
}: IncidentFiltersProps): JSX.Element {
  function onStatusChange(event: { currentTarget: HTMLSelectElement }): void {
    const next = event.currentTarget.value;
    setFilter({ status: next === "" ? undefined : (next as IncidentStatus) });
  }
  function onRiskChange(event: { currentTarget: HTMLSelectElement }): void {
    const next = event.currentTarget.value;
    setFilter({ risk_level: next === "" ? undefined : (next as RiskLevel) });
  }
  function onDateFrom(event: { currentTarget: HTMLInputElement }): void {
    const next = event.currentTarget.value;
    setFilter({ date_from: next === "" ? undefined : next });
  }
  function onDateTo(event: { currentTarget: HTMLInputElement }): void {
    const next = event.currentTarget.value;
    setFilter({ date_to: next === "" ? undefined : next });
  }
  function onEmail(event: { currentTarget: HTMLInputElement }): void {
    const next = event.currentTarget.value;
    setFilter({ reporter_email: next === "" ? undefined : next });
  }
  function onReset(): void {
    setFilter({
      status: undefined,
      risk_level: undefined,
      date_from: undefined,
      date_to: undefined,
      reporter_email: undefined,
    });
  }

  return (
    <section
      aria-labelledby="dashboard-filters-heading"
      className="rounded-md border border-slate-200 bg-white p-4"
    >
      <h2
        id="dashboard-filters-heading"
        className="text-sm font-semibold text-slate-800"
      >
        Filtry
      </h2>
      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <label className="block text-sm">
          <span className="text-slate-700">Status</span>
          <select
            value={filter.status ?? ""}
            onChange={onStatusChange}
            className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
          >
            <option value="">Wszystkie</option>
            {STATUS_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </label>

        <label className="block text-sm">
          <span className="text-slate-700">Poziom ryzyka</span>
          <select
            value={filter.risk_level ?? ""}
            onChange={onRiskChange}
            className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
          >
            <option value="">Wszystkie</option>
            {RISK_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </label>

        <label className="block text-sm">
          <span className="text-slate-700">Data od</span>
          <input
            type="date"
            value={filter.date_from ?? ""}
            onChange={onDateFrom}
            className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
          />
        </label>

        <label className="block text-sm">
          <span className="text-slate-700">Data do</span>
          <input
            type="date"
            value={filter.date_to ?? ""}
            onChange={onDateTo}
            className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
          />
        </label>

        <label className="block text-sm">
          <span className="text-slate-700">Email zgłaszającego</span>
          <input
            type="search"
            value={filter.reporter_email ?? ""}
            onChange={onEmail}
            placeholder="np. alice"
            className="mt-1 block w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600"
          />
        </label>
      </div>
      <div className="mt-3">
        <Button variant="ghost" onClick={onReset}>
          Wyczyść filtry
        </Button>
      </div>
    </section>
  );
}
