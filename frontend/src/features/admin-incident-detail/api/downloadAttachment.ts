/* global Blob */
/**
 * Feature API wrapper for
 * `GET /api/incidents/{public_id}/attachments/{attachment_id}/download`
 * (slice-attachments Scenario 9). Returns the response Blob and the
 * filename parsed from `Content-Disposition`.
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

export interface DownloadAttachmentPayload {
  blob: Blob;
  filename: string;
}

const FALLBACK_FILENAME = "attachment";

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

/** Issue the download request. */
export async function downloadAttachment(
  publicId: string,
  attachmentId: string,
): Promise<ApiResult<DownloadAttachmentPayload>> {
  const url = `/api/incidents/${encodeURIComponent(publicId)}/attachments/${encodeURIComponent(attachmentId)}/download`;
  const result = await apiFetch<Blob>(url, {
    method: "GET",
    responseType: "blob",
  });
  if (!result.ok) {
    return result;
  }
  return {
    ok: true,
    status: result.status,
    data: {
      blob: result.data,
      filename: parseFilename(result.headers.get("Content-Disposition")),
    },
    headers: result.headers,
  };
}
