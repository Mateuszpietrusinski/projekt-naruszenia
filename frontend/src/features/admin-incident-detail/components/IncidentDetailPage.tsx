/**
 * Top-level page for `/admin/incidents/:public_id`.
 *
 * Composes the header strip (public_id, status badge, risk-level pill,
 * report_date, org_name), the read-only A–J sections, the PATCH form,
 * the audit timeline, the attachment manager and the PDF export button.
 *
 * On HTTP 404 from `GET /api/incidents/{public_id}` the page renders the
 * localised empty state with a link back to `/admin` (spec scenario
 * "Unknown public_id renders a 404 message").
 */
import { Link, useParams } from "react-router-dom";

import { LogoutButton } from "@/features/admin-auth";
import { RiskLevelPill } from "@/shared/ui/RiskLevelPill";
import { Spinner } from "@/shared/ui/Spinner";
import { StatusBadge } from "@/shared/ui/StatusBadge";

import { useIncident } from "../hooks/useIncident";

import { AttachmentManager } from "./AttachmentManager";
import { AuditTimeline } from "./AuditTimeline";
import { ExportPdfButton } from "./ExportPdfButton";
import { IncidentPatchForm } from "./IncidentPatchForm";
import { IncidentSections } from "./IncidentSections";

export function IncidentDetailPage(): JSX.Element {
  const params = useParams<{ public_id: string }>();
  const publicId = params.public_id ?? "";
  const query = useIncident(publicId);

  if (publicId.length === 0) {
    return (
      <main className="mx-auto max-w-3xl px-6 py-16 text-center">
        <h1 className="text-xl font-semibold">Brak numeru zgłoszenia w adresie URL.</h1>
        <p className="mt-4">
          <Link to="/admin" className="text-blue-700 underline">
            Wróć do rejestru
          </Link>
        </p>
      </main>
    );
  }

  if (query.isPending) {
    return (
      <main className="mx-auto flex max-w-3xl items-center justify-center px-6 py-24">
        <Spinner size={28} label="Wczytywanie zgłoszenia" />
      </main>
    );
  }

  if (query.isError) {
    const isNotFound = query.error.apiError?.kind === "not_found";
    return (
      <main className="mx-auto max-w-3xl px-6 py-16 text-center">
        <h1 className="text-xl font-semibold text-slate-900">
          {isNotFound
            ? "Nie znaleziono zgłoszenia"
            : "Nie udało się załadować zgłoszenia"}
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          {isNotFound
            ? `Zgłoszenie o numerze ${publicId} nie istnieje.`
            : "Spróbuj odświeżyć stronę lub wrócić do rejestru."}
        </p>
        <p className="mt-6">
          <Link
            to="/admin"
            className="inline-block rounded-md bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
          >
            Wróć do rejestru
          </Link>
        </p>
      </main>
    );
  }

  const detail = query.data;

  return (
    <main className="mx-auto max-w-5xl px-6 py-8">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
        <div>
          <Link
            to="/admin"
            className="text-sm text-blue-700 underline focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
          >
            ← Wróć do rejestru
          </Link>
          <h1 className="mt-2 font-mono text-2xl font-bold text-slate-900">
            {detail.public_id}
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            {detail.org_name} · zgłoszono {detail.report_date}
          </p>
          <div className="mt-2 flex gap-2">
            <StatusBadge status={detail.status} />
            <RiskLevelPill level={detail.risk_level} />
          </div>
        </div>
        <div className="flex gap-2">
          <ExportPdfButton publicId={detail.public_id} />
          <LogoutButton />
        </div>
      </header>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <div className="space-y-3 lg:col-span-2">
          <IncidentSections detail={detail} />
          <AttachmentManager publicId={detail.public_id} />
        </div>
        <div className="space-y-3">
          <IncidentPatchForm detail={detail} />
          <section
            aria-labelledby="audit-heading"
            className="rounded-md border border-slate-200 bg-white p-4"
          >
            <h2 id="audit-heading" className="text-sm font-semibold text-slate-800">
              Historia zdarzeń
            </h2>
            <div className="mt-3 max-h-[28rem] overflow-y-auto">
              <AuditTimeline events={detail.audit_timeline} />
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}
