/**
 * Top-level page for `/admin`.
 *
 * Composes the filter panel, the incident table, the pagination controls,
 * the CSV export button, and the logout button. All filter/pagination
 * state lives in the URL via `useIncidentFilters`.
 */
import { LogoutButton } from "@/features/admin-auth";

import { useIncidentFilters } from "../hooks/useIncidentFilters";
import { useIncidentList } from "../hooks/useIncidentList";

import { ExportCsvButton } from "./ExportCsvButton";
import { IncidentFilters } from "./IncidentFilters";
import { IncidentTable } from "./IncidentTable";
import { PaginationControls } from "./PaginationControls";

export function DashboardPage(): JSX.Element {
  const { filter, setFilter, setOffset } = useIncidentFilters();
  const query = useIncidentList(filter);

  return (
    <main className="mx-auto max-w-6xl px-6 py-8">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Rejestr zgłoszeń naruszeń
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Wewnętrzny rejestr Art. 33 ust. 5 RODO.
          </p>
        </div>
        <div className="flex gap-2">
          <ExportCsvButton />
          <LogoutButton />
        </div>
      </header>

      <div className="mt-6 space-y-4">
        <IncidentFilters filter={filter} setFilter={setFilter} />

        {query.isPending ? (
          <p className="rounded-md border border-slate-200 bg-white p-6 text-sm text-slate-600">
            Wczytywanie listy zgłoszeń…
          </p>
        ) : null}

        {query.isError ? (
          <p
            role="alert"
            className="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-900"
          >
            Nie udało się załadować listy zgłoszeń. Odśwież stronę lub spróbuj ponownie.
          </p>
        ) : null}

        {query.data !== undefined ? (
          <>
            <IncidentTable items={query.data.items} />
            <PaginationControls
              total={query.data.total}
              returned={query.data.returned}
              offset={query.data.offset}
              limit={filter.limit}
              onChangeOffset={setOffset}
            />
          </>
        ) : null}
      </div>
    </main>
  );
}
