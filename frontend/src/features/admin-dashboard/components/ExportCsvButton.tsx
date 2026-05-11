/* global URL, Blob */
/**
 * "Eksport rejestru (CSV)" button for the dashboard header.
 *
 * On click: calls `exportRegister` and synthesises a `<a download>` click
 * so the browser saves the response Blob without navigating away. While
 * the request is in flight a spinner renders. Errors surface as toasts
 * via the shared `showToast` helper.
 *
 * The current filter set is preserved in the URL; we do NOT include it in
 * the export call because the backend exports the whole register by
 * design (slice-export Scenario 1).
 */
import { useState } from "react";

import { Button } from "@/shared/ui/Button";
import { showToast } from "@/shared/ui/Toaster";

import { exportRegister } from "../api/exportRegister";

/** Trigger a save-as dialog for a Blob with a synthetic `<a download>`. */
function downloadBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.style.display = "none";
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  // Free the object URL once the click handler returned; modern browsers
  // tolerate immediate revocation for download anchors.
  URL.revokeObjectURL(url);
}

export function ExportCsvButton(): JSX.Element {
  const [isDownloading, setIsDownloading] = useState(false);

  async function onClick(): Promise<void> {
    setIsDownloading(true);
    try {
      const result = await exportRegister();
      if (!result.ok) {
        showToast({
          kind: "error",
          message:
            result.error.kind === "network"
              ? "Nie udało się połączyć z serwerem podczas eksportu CSV."
              : "Nie udało się wygenerować rejestru CSV. Spróbuj ponownie.",
        });
        return;
      }
      downloadBlob(result.data.blob, result.data.filename);
    } finally {
      setIsDownloading(false);
    }
  }

  return (
    <Button
      variant="secondary"
      onClick={onClick}
      isLoading={isDownloading}
      aria-label="Eksportuj rejestr zgłoszeń jako CSV"
    >
      Eksport rejestru (CSV)
    </Button>
  );
}
