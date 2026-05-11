/**
 * Incident list table for the dashboard.
 *
 * Columns (left to right): public_id, status badge, risk-level pill,
 * report_date, org_name, reporter_email (or "[anonimowy]"). Rows are
 * `<Link>` elements wrapping the row content, so the entire row is one
 * keyboard-reachable target (single Tab stop per incident).
 */
import { Link } from "react-router-dom";

import { RiskLevelPill } from "@/shared/ui/RiskLevelPill";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import type { IncidentSummary } from "../types";

export interface IncidentTableProps {
  items: ReadonlyArray<IncidentSummary>;
}

/** Format an ISO date for Polish UI without dragging in a date library. */
function formatDate(iso: string): string {
  // The backend returns "YYYY-MM-DD"; just re-emit a Polish-friendly form.
  if (/^\d{4}-\d{2}-\d{2}$/u.test(iso)) {
    const parts = iso.split("-");
    if (parts.length === 3) {
      return `${parts[2]}.${parts[1]}.${parts[0]}`;
    }
  }
  return iso;
}

export function IncidentTable({ items }: IncidentTableProps): JSX.Element {
  if (items.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
        Brak zgłoszeń spełniających kryteria filtra.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-md border border-slate-200 bg-white">
      <table className="min-w-full divide-y divide-slate-200">
        <thead className="bg-slate-100 text-left text-xs uppercase tracking-wide text-slate-600">
          <tr>
            <th scope="col" className="px-4 py-2">
              Numer
            </th>
            <th scope="col" className="px-4 py-2">
              Status
            </th>
            <th scope="col" className="px-4 py-2">
              Ryzyko
            </th>
            <th scope="col" className="px-4 py-2">
              Data zgłoszenia
            </th>
            <th scope="col" className="px-4 py-2">
              Organizacja
            </th>
            <th scope="col" className="px-4 py-2">
              Email zgłaszającego
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100 text-sm">
          {items.map((item) => (
            <tr key={item.public_id} className="hover:bg-blue-50">
              <td className="px-4 py-2 font-mono">
                <Link
                  to={`/admin/incidents/${item.public_id}`}
                  className="text-blue-700 underline focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
                >
                  {item.public_id}
                </Link>
              </td>
              <td className="px-4 py-2">
                <StatusBadge status={item.status} />
              </td>
              <td className="px-4 py-2">
                <RiskLevelPill level={item.risk_level} />
              </td>
              <td className="px-4 py-2 text-slate-700">{formatDate(item.report_date)}</td>
              <td className="px-4 py-2 text-slate-800">{item.org_name}</td>
              <td className="px-4 py-2 text-slate-800">
                {item.reporter_email === null ? (
                  <span aria-label="Zgłoszenie anonimowe" className="italic text-slate-500">
                    [anonimowy]
                  </span>
                ) : (
                  item.reporter_email
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
