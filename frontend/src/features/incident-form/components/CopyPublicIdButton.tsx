/* global navigator, CustomEvent */
/**
 * Button that copies a `public_id` to the clipboard and announces success.
 *
 * Primary path: `navigator.clipboard.writeText(value)`. When the Clipboard
 * API is unavailable (insecure context, older Safari), a `document.execCommand`
 * fallback writes via a transient `<textarea>` and an explicit selection
 * (PRD-005 / `design.md` Risks §clipboard).
 *
 * Live-region announcements (PRD-GAP-FE-02) are dispatched as a custom
 * DOM event `incident-form:announce`. `IncidentFormPage` listens for it
 * and mirrors the payload into the page-level `<output role="status">`
 * element. This keeps the button free of layout coupling — it doesn't
 * need to know where the live region lives.
 */
import { useState } from "react";

/** Custom-event type carrying the Polish text to read aloud. */
export interface AnnounceEventDetail {
  message: string;
}

/** Custom event name shared with `IncidentFormPage`. */
export const ANNOUNCE_EVENT = "incident-form:announce";

/** Polish copy used by the button — extracted for reuse from tests. */
export const COPY_SUCCESS_TEXT = "Numer zgłoszenia skopiowany";
export const COPY_FAILURE_TEXT =
  "Nie udało się skopiować numeru. Zaznacz numer ręcznie i naciśnij Ctrl+C / Cmd+C.";

export interface CopyPublicIdButtonProps {
  /** The exact public_id string to write into the clipboard. */
  value: string;
}

/** Dispatch a live-region announcement on `window`. */
function announce(message: string): void {
  if (typeof window === "undefined") {
    return;
  }
  const event = new CustomEvent<AnnounceEventDetail>(ANNOUNCE_EVENT, {
    detail: { message },
  });
  window.dispatchEvent(event);
}

/** Fallback writer using a temporary `<textarea>` + `execCommand("copy")`. */
function legacyCopy(value: string): boolean {
  if (typeof document === "undefined") {
    return false;
  }
  const textarea = document.createElement("textarea");
  textarea.value = value;
  textarea.setAttribute("readonly", "true");
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {
    ok = false;
  }
  document.body.removeChild(textarea);
  return ok;
}

export function CopyPublicIdButton({
  value,
}: CopyPublicIdButtonProps): JSX.Element {
  const [didCopy, setDidCopy] = useState(false);

  async function handleClick(): Promise<void> {
    let ok = false;
    if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
      try {
        await navigator.clipboard.writeText(value);
        ok = true;
      } catch {
        ok = false;
      }
    }
    if (!ok) {
      ok = legacyCopy(value);
    }
    setDidCopy(ok);
    announce(ok ? COPY_SUCCESS_TEXT : COPY_FAILURE_TEXT);
  }

  return (
    <button
      type="button"
      onClick={() => {
        void handleClick();
      }}
      className="inline-flex items-center justify-center rounded-md border border-blue-700 bg-white px-4 py-2 text-sm font-medium text-blue-700 shadow-sm hover:bg-blue-50 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:ring-offset-2"
    >
      {didCopy ? "Skopiowano numer zgłoszenia" : "Skopiuj numer zgłoszenia"}
    </button>
  );
}
