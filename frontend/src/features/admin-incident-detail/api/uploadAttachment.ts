/* global XMLHttpRequest, FormData, ProgressEvent, File, AbortSignal */
/**
 * Multipart attachment upload — the single exception to the `fetch`-based
 * wrapper, documented in `design.md` §D9.
 *
 * `fetch()` does not expose upload progress events; XHR does. We keep the
 * exception scoped to this one file. The function:
 *
 *  1. Calls `getAccessToken()` (via the auth bridge) to attach the Bearer
 *     header — keeping the React import out of the request layer.
 *  2. Sets `credentials: include` so the backend's cookie-based session
 *     state stays consistent with the rest of the app.
 *  3. Reports `bytes_loaded / bytes_total` via the optional `onProgress`
 *     callback so the dropzone can render a progress bar.
 *  4. Returns a discriminated union covering the same 4xx mappings the
 *     wrapper uses elsewhere (`payload_too_large`, `unsupported_media_type`,
 *     `conflict`, etc.) so the caller can branch uniformly.
 */
import { getAccessToken } from "@/shared/api/authBridge";
import { mapResponseToError, type ApiError } from "@/shared/api/errors";

import type { AttachmentSummary } from "../types";

export type UploadProgress = {
  loaded: number;
  total: number | null;
};

export interface UploadResult {
  ok: boolean;
}

export type UploadAttachmentResult =
  | { ok: true; data: AttachmentSummary }
  | { ok: false; error: ApiError };

export interface UploadOptions {
  /** Optional callback invoked on every XHR progress event. */
  onProgress?: ((progress: UploadProgress) => void) | undefined;
  /** Optional abort handle. */
  signal?: AbortSignal | undefined;
}

/** Upload `file` to the incident `publicId`. Never throws. */
export function uploadAttachment(
  publicId: string,
  file: File,
  options: UploadOptions = {},
): Promise<UploadAttachmentResult> {
  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest();
    const url = `/api/incidents/${encodeURIComponent(publicId)}/attachments`;
    xhr.open("POST", url);
    xhr.withCredentials = true;

    const token = getAccessToken();
    if (token !== null) {
      xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    }
    xhr.setRequestHeader("Accept", "application/json");

    if (options.onProgress && xhr.upload) {
      xhr.upload.addEventListener("progress", (event: ProgressEvent) => {
        options.onProgress?.({
          loaded: event.loaded,
          total: event.lengthComputable ? event.total : null,
        });
      });
    }

    if (options.signal) {
      const onAbort = (): void => xhr.abort();
      if (options.signal.aborted) {
        xhr.abort();
      } else {
        options.signal.addEventListener("abort", onAbort, { once: true });
      }
    }

    xhr.addEventListener("error", () => {
      resolve({ ok: false, error: { kind: "network", status: 0 } });
    });
    xhr.addEventListener("abort", () => {
      resolve({ ok: false, error: { kind: "network", status: 0 } });
    });
    xhr.addEventListener("load", () => {
      const status = xhr.status;
      let parsed: unknown = null;
      const rawText = xhr.responseText;
      if (rawText && rawText.length > 0) {
        try {
          parsed = JSON.parse(rawText);
        } catch {
          parsed = rawText;
        }
      }
      if (status >= 200 && status < 300) {
        resolve({ ok: true, data: parsed as AttachmentSummary });
        return;
      }
      resolve({
        ok: false,
        error: mapResponseToError({
          status,
          body: parsed,
          retryAfterHeader: xhr.getResponseHeader("Retry-After"),
        }),
      });
    });

    const form = new FormData();
    form.append("file", file, file.name);
    xhr.send(form);
  });
}
