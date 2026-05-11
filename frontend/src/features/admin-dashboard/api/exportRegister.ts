/* global Blob */
/**
 * Feature API wrapper for `GET /api/incidents/export.csv` (slice-export
 * Scenario 1).
 *
 * Returns the response `Blob` plus the filename parsed from
 * `Content-Disposition` (e.g. `incident-register-2026-05-11T14-22-00.csv`).
 * When the header is absent or malformed, falls back to
 * `incident-register.csv`.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

export interface ExportRegisterPayload {
  blob: Blob;
  filename: string;
}

const FALLBACK_FILENAME = "incident-register.csv";

/** Pull the `filename="..."` value from a `Content-Disposition` header. */
function parseFilename(header: string | null): string {
  if (!header) {
    return FALLBACK_FILENAME;
  }
  const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/iu.exec(header);
  if (!match || match.length < 2 || !match[1]) {
    return FALLBACK_FILENAME;
  }
  return decodeURIComponent(match[1]);
}

/** Trigger the CSV export. Never throws. */
export async function exportRegister(): Promise<
  ApiResult<ExportRegisterPayload>
> {
  const result = await apiFetch<Blob>("/api/incidents/export.csv", {
    method: "GET",
    responseType: "blob",
  });
  if (!result.ok) {
    return result;
  }
  const filename = parseFilename(result.headers.get("Content-Disposition"));
  return {
    ok: true,
    status: result.status,
    data: { blob: result.data, filename },
    headers: result.headers,
  };
}
