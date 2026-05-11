/* global CustomEvent, Event */
/**
 * Hand-rolled toast surface for the admin panel.
 *
 * No new npm dependency: we listen on a `window` `CustomEvent` so any
 * component (e.g. `<ExportCsvButton>`) can fire a toast without importing
 * a context. The `<Toaster>` mounts once at the App root and renders a
 * stack of dismissable banners with auto-dismiss.
 *
 * Why a CustomEvent rather than a React context: the export buttons live
 * in different features and we want zero feature ↔ feature coupling.
 */
import { useEffect, useState } from "react";

/** Public API exported alongside `<Toaster>`. */
export type ToastKind = "error" | "info" | "success";

export interface ToastDetail {
  /** Stable id so duplicates don't pile up. */
  id: string;
  kind: ToastKind;
  message: string;
}

const TOAST_EVENT = "admin-panel:toast";

/** Fire a toast from anywhere. */
export function showToast(detail: Omit<ToastDetail, "id"> & { id?: string }): void {
  const id = detail.id ?? `t-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
  const event: CustomEvent<ToastDetail> = new CustomEvent(TOAST_EVENT, {
    detail: { id, kind: detail.kind, message: detail.message },
  });
  window.dispatchEvent(event);
}

const AUTO_DISMISS_MS = 6000;

interface ToastEntry extends ToastDetail {
  /** Timer handle so the entry can be evicted on manual dismiss. */
  timer: number;
}

const KIND_CLASSES: Record<ToastKind, string> = {
  error: "border-red-300 bg-red-50 text-red-900",
  info: "border-slate-300 bg-white text-slate-900",
  success: "border-green-300 bg-green-50 text-green-900",
};

export function Toaster(): JSX.Element {
  const [toasts, setToasts] = useState<ToastEntry[]>([]);

  useEffect(() => {
    function handler(event: Event): void {
      const detail = (event as CustomEvent<ToastDetail>).detail;
      if (!detail) {
        return;
      }
      const timer = window.setTimeout(() => {
        setToasts((current) => current.filter((t) => t.id !== detail.id));
      }, AUTO_DISMISS_MS);
      setToasts((current) => [
        ...current.filter((t) => t.id !== detail.id),
        { ...detail, timer },
      ]);
    }
    window.addEventListener(TOAST_EVENT, handler);
    return () => window.removeEventListener(TOAST_EVENT, handler);
  }, []);

  function dismiss(id: string): void {
    setToasts((current) => {
      const target = current.find((t) => t.id === id);
      if (target) {
        window.clearTimeout(target.timer);
      }
      return current.filter((t) => t.id !== id);
    });
  }

  return (
    <div
      aria-live="polite"
      aria-atomic="false"
      className="pointer-events-none fixed bottom-4 right-4 z-50 flex max-w-sm flex-col gap-2"
    >
      {toasts.map((toast) => (
        <div
          key={toast.id}
          role="status"
          className={`pointer-events-auto rounded-md border px-4 py-3 shadow-md ${KIND_CLASSES[toast.kind]}`}
        >
          <div className="flex items-start justify-between gap-3">
            <p className="text-sm">{toast.message}</p>
            <button
              type="button"
              onClick={() => dismiss(toast.id)}
              aria-label="Zamknij powiadomienie"
              className="rounded text-sm font-semibold text-slate-500 hover:text-slate-900 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-600"
            >
              ×
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
