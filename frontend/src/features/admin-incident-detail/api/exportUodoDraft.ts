/* global Blob */
/**
 * Feature API wrapper for `GET /api/incidents/{public_id}/export-uodo-draft.pdf`
 * (slice-export Scenario 6). Returns the response Blob and filename.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

export interface ExportUodoDraftPayload {
  blob: Blob;
  filename: string;
}

function parseFilename(header: string | null, publicId: string): string {
  if (header) {
    const match = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/iu.exec(header);
    if (match && match.length >= 2 && match[1]) {
      return decodeURIComponent(match[1]);
    }
  }
  return `uodo-draft-${publicId}.pdf`;
}

/** Issue the PDF export request. Never throws. */
export async function exportUodoDraft(
  publicId: string,
): Promise<ApiResult<ExportUodoDraftPayload>> {
  const encoded = encodeURIComponent(publicId);
  const result = await apiFetch<Blob>(
    `/api/incidents/${encoded}/export-uodo-draft.pdf`,
    { method: "GET", responseType: "blob" },
  );
  if (!result.ok) {
    return result;
  }
  return {
    ok: true,
    status: result.status,
    data: {
      blob: result.data,
      filename: parseFilename(
        result.headers.get("Content-Disposition"),
        publicId,
      ),
    },
    headers: result.headers,
  };
}
