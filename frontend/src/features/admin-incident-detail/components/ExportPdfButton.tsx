/* global URL, Blob */
/**
 * "Eksport projektu UODO (PDF)" button on the detail page.
 *
 * Calls `exportUodoDraft` and synthesises a `<a download>` click on the
 * returned Blob. Errors surface as toasts.
 */
import { useState } from "react";

import { Button } from "@/shared/ui/Button";
import { showToast } from "@/shared/ui/Toaster";

import { exportUodoDraft } from "../api/exportUodoDraft";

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

export interface ExportPdfButtonProps {
  publicId: string;
}

export function ExportPdfButton({ publicId }: ExportPdfButtonProps): JSX.Element {
  const [isDownloading, setIsDownloading] = useState(false);

  async function onClick(): Promise<void> {
    setIsDownloading(true);
    try {
      const result = await exportUodoDraft(publicId);
      if (!result.ok) {
        showToast({
          kind: "error",
          message:
            result.error.kind === "not_found"
              ? "Nie znaleziono zgłoszenia."
              : "Nie udało się wygenerować projektu UODO. Spróbuj ponownie.",
        });
        return;
      }
      triggerDownload(result.data.blob, result.data.filename);
    } finally {
      setIsDownloading(false);
    }
  }

  return (
    <Button
      variant="secondary"
      onClick={onClick}
      isLoading={isDownloading}
      aria-label="Eksportuj projekt zgłoszenia UODO jako PDF"
    >
      Eksport projektu UODO (PDF)
    </Button>
  );
}
