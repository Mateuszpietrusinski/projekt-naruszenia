/* global URL, Blob */
/**
 * Attachment manager: dropzone + list with per-row "Pobierz" button.
 *
 * The list state lives in react-query (`useAttachments`) so a successful
 * upload (which invalidates the cache) refreshes the rows automatically.
 * Downloads stream the response Blob into a synthesised `<a download>`.
 */
import { useState } from "react";

import { Button } from "@/shared/ui/Button";
import { showToast } from "@/shared/ui/Toaster";

import { downloadAttachment } from "../api/downloadAttachment";
import { useAttachments } from "../hooks/useAttachments";

import { AttachmentDropzone } from "./AttachmentDropzone";

export interface AttachmentManagerProps {
  publicId: string;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} kB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function triggerDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.style.display = "none";
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  URL.revokeObjectURL(url);
}

export function AttachmentManager({
  publicId,
}: AttachmentManagerProps): JSX.Element {
  const query = useAttachments(publicId);
  const [busyId, setBusyId] = useState<string | null>(null);

  async function onDownload(attachmentId: string, fallback: string): Promise<void> {
    setBusyId(attachmentId);
    try {
      const result = await downloadAttachment(publicId, attachmentId);
      if (!result.ok) {
        showToast({
          kind: "error",
          message:
            result.error.kind === "not_found"
              ? "Załącznik nie został znaleziony."
              : "Nie udało się pobrać załącznika.",
        });
        return;
      }
      triggerDownload(
        result.data.blob,
        result.data.filename || fallback,
      );
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section
      aria-labelledby="attachments-heading"
      className="space-y-3 rounded-md border border-slate-200 bg-white p-4"
    >
      <h2 id="attachments-heading" className="text-sm font-semibold text-slate-800">
        Załączniki
      </h2>

      <AttachmentDropzone publicId={publicId} />

      {query.isPending ? (
        <p className="text-sm text-slate-600">Wczytywanie załączników…</p>
      ) : null}
      {query.isError ? (
        <p role="alert" className="text-sm text-red-700">
          Nie udało się załadować listy załączników.
        </p>
      ) : null}
      {query.data !== undefined && query.data.length === 0 ? (
        <p className="text-sm text-slate-600">Brak załączników.</p>
      ) : null}
      {query.data !== undefined && query.data.length > 0 ? (
        <ul className="divide-y divide-slate-100">
          {query.data.map((item) => (
            <li key={item.id} className="flex items-center justify-between gap-3 py-2">
              <div className="min-w-0">
                <p className="truncate text-sm font-medium text-slate-900">
                  {item.filename_original}
                </p>
                <p className="text-xs text-slate-500">
                  {item.mime_type} · {formatBytes(item.size_bytes)}
                </p>
              </div>
              <Button
                variant="secondary"
                isLoading={busyId === item.id}
                onClick={() => {
                  void onDownload(item.id, item.filename_original);
                }}
                aria-label={`Pobierz ${item.filename_original}`}
              >
                Pobierz
              </Button>
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
