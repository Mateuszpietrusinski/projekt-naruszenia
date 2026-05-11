/* global HTMLInputElement, HTMLDivElement, FileList */
/**
 * Native drag-drop dropzone for attachment uploads (design.md §D9).
 *
 * Responsibilities:
 *  - Render a focusable, keyboard-accessible drop area with a hidden file
 *    input fallback for keyboard users.
 *  - Pre-validate file MIME and size (10 MB cap, MIME allowlist mirrors
 *    `slice-attachments`).
 *  - Drive the XHR-based upload via `useUploadAttachment`, threading
 *    `onProgress` for the progress bar.
 *  - Map backend 413 / 415 / 409 messages directly to the inline error
 *    area (the messages are already user-friendly per the slice spec).
 *
 * No third-party `react-dropzone` dependency.
 */
import { useRef, useState } from "react";
import type { DragEvent as ReactDragEvent } from "react";

import type { ApiError } from "@/shared/api/errors";
import { Button } from "@/shared/ui/Button";

import { useUploadAttachment } from "../hooks/useAttachments";

const MAX_BYTES = 10 * 1024 * 1024;
const ALLOWED_MIME = new Set([
  "application/pdf",
  "image/png",
  "image/jpeg",
  "image/gif",
  "text/plain",
  "application/msword",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
]);

export interface AttachmentDropzoneProps {
  publicId: string;
}

interface UploadState {
  inflight: boolean;
  filename: string | null;
  loaded: number;
  total: number | null;
  error: string | null;
}

function mapBackendError(error: ApiError): string {
  if (error.kind === "payload_too_large") {
    return "Plik przekracza dopuszczalny rozmiar 10 MB.";
  }
  if (error.kind === "unsupported_media_type") {
    return "Niedozwolony typ pliku. Dozwolone: PDF, PNG, JPG, GIF, TXT, DOC, DOCX.";
  }
  if (error.kind === "conflict") {
    return "Osiągnięto limit liczby załączników dla tego zgłoszenia (5).";
  }
  if (error.kind === "not_found") {
    return "Nie znaleziono zgłoszenia.";
  }
  if (error.kind === "rate_limited") {
    return "Zbyt wiele uploadów w krótkim czasie. Spróbuj ponownie później.";
  }
  if (error.kind === "network") {
    return "Nie udało się połączyć z serwerem.";
  }
  return "Nie udało się wgrać pliku. Spróbuj ponownie.";
}

export function AttachmentDropzone({
  publicId,
}: AttachmentDropzoneProps): JSX.Element {
  const upload = useUploadAttachment(publicId);
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [state, setState] = useState<UploadState>({
    inflight: false,
    filename: null,
    loaded: 0,
    total: null,
    error: null,
  });
  const [isDragging, setIsDragging] = useState(false);

  function handleFiles(files: FileList | null): void {
    if (!files || files.length === 0) {
      return;
    }
    const first = files.item(0);
    if (first === null) {
      return;
    }
    if (first.size > MAX_BYTES) {
      setState({
        inflight: false,
        filename: first.name,
        loaded: 0,
        total: null,
        error: "Plik przekracza dopuszczalny rozmiar 10 MB.",
      });
      return;
    }
    if (first.type !== "" && !ALLOWED_MIME.has(first.type)) {
      setState({
        inflight: false,
        filename: first.name,
        loaded: 0,
        total: null,
        error: "Niedozwolony typ pliku. Dozwolone: PDF, PNG, JPG, GIF, TXT, DOC, DOCX.",
      });
      return;
    }

    setState({
      inflight: true,
      filename: first.name,
      loaded: 0,
      total: first.size,
      error: null,
    });

    void upload
      .mutateAsync({
        file: first,
        onProgress: (progress) => {
          setState((current) => ({
            ...current,
            loaded: progress.loaded,
            total: progress.total,
          }));
        },
      })
      .then((result) => {
        if (result.ok) {
          setState({
            inflight: false,
            filename: first.name,
            loaded: first.size,
            total: first.size,
            error: null,
          });
        } else {
          setState((current) => ({
            ...current,
            inflight: false,
            error: mapBackendError(result.error),
          }));
        }
      })
      .catch(() => {
        setState((current) => ({
          ...current,
          inflight: false,
          error: "Nie udało się wgrać pliku. Spróbuj ponownie.",
        }));
      });
  }

  function onDragOver(event: ReactDragEvent<HTMLDivElement>): void {
    event.preventDefault();
    setIsDragging(true);
  }
  function onDragLeave(): void {
    setIsDragging(false);
  }
  function onDrop(event: ReactDragEvent<HTMLDivElement>): void {
    event.preventDefault();
    setIsDragging(false);
    handleFiles(event.dataTransfer.files);
  }

  function pct(): number {
    if (!state.total || state.total === 0) return 0;
    return Math.min(100, Math.round((state.loaded / state.total) * 100));
  }

  return (
    <div className="space-y-2">
      <div
        role="button"
        tabIndex={0}
        aria-label="Przeciągnij plik lub naciśnij Enter, aby otworzyć okno wyboru pliku"
        onClick={() => inputRef.current?.click()}
        onKeyDown={(event) => {
          if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        className={[
          "flex cursor-pointer flex-col items-center justify-center rounded-md border-2 border-dashed p-6 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-600",
          isDragging
            ? "border-blue-500 bg-blue-50 text-blue-900"
            : "border-slate-300 bg-white text-slate-700",
        ].join(" ")}
      >
        <p>Przeciągnij plik tutaj lub kliknij, aby wybrać.</p>
        <p className="mt-1 text-xs text-slate-500">
          Maks. 10 MB. Dozwolone: PDF, PNG, JPG, GIF, TXT, DOC, DOCX.
        </p>
        <input
          ref={inputRef}
          type="file"
          className="hidden"
          aria-label="Wybierz plik załącznika"
          onChange={(event) => {
            handleFiles(event.currentTarget.files);
            // Reset the input so the same file can be re-selected after an error.
            event.currentTarget.value = "";
          }}
        />
      </div>

      {state.filename !== null ? (
        <div
          aria-live="polite"
          className="space-y-1 rounded-md border border-slate-200 bg-white p-3 text-sm"
        >
          <p className="font-medium text-slate-800">{state.filename}</p>
          {state.inflight ? (
            <>
              <progress
                value={state.loaded}
                max={state.total ?? state.loaded}
                aria-label="Postęp wysyłania"
                className="w-full"
              />
              <p className="text-xs text-slate-500">{pct()}%</p>
            </>
          ) : null}
          {state.error !== null ? (
            <p role="alert" className="text-sm text-red-700">
              {state.error}
            </p>
          ) : null}
          {!state.inflight && state.error === null ? (
            <p className="text-xs text-green-700">Wgrano.</p>
          ) : null}
        </div>
      ) : null}

      <div>
        <Button
          variant="ghost"
          onClick={() => inputRef.current?.click()}
          aria-label="Wybierz plik z dysku"
        >
          Wybierz plik
        </Button>
      </div>
    </div>
  );
}
