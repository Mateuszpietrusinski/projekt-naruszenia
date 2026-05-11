/**
 * Feature API wrapper for `GET /api/incidents/{public_id}/attachments`
 * (slice-attachments Scenario 7).
 */
import { apiFetch, type ApiResult } from "@/shared/api/apiFetch";

import type { AttachmentSummary } from "../types";

/** Issue the list request. Never throws. */
export async function listAttachments(
  publicId: string,
): Promise<ApiResult<ReadonlyArray<AttachmentSummary>>> {
  const encoded = encodeURIComponent(publicId);
  return apiFetch<ReadonlyArray<AttachmentSummary>>(
    `/api/incidents/${encoded}/attachments`,
    { method: "GET" },
  );
}
