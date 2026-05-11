/**
 * Per-field conflict picker rendered when `PATCH /api/incidents/{public_id}`
 * returns HTTP 409 with `{detail:"version_conflict", current_version,
 * current_state, submitted_state}` (P1.4 / design.md §D3).
 *
 * Responsibilities:
 *  1. List every key present in `submittedState` as one row.
 *  2. Each row shows the server's value (`currentState[key]`), the admin's
 *     submitted value, and a two-choice radio group "Zachowaj serwerową
 *     wartość" / "Użyj mojej".
 *  3. Default selection is "mine" so the admin's intent is preserved unless
 *     they explicitly defer to the server.
 *  4. On Confirm, compose a body of the chosen values and call
 *     `onResolve(body, currentVersion)` so the parent form can re-PATCH with
 *     `If-Match: "<current_version>"`.
 *  5. A Cancel button discards the conflict surface without losing the
 *     admin's unsaved field edits in the parent form.
 *
 * Pure presentational — receives both states and a callback. No data
 * fetching, no router awareness.
 */
import { useState } from "react";

import { Button } from "@/shared/ui/Button";

/** Per-row choice. `"mine"` keeps the admin's value, `"server"` defers. */
type RowChoice = "mine" | "server";

export interface ConflictResolverProps {
  /** Optimistic-concurrency counter the server is currently on. */
  currentVersion: number;
  /** Server's authoritative state for the fields the admin tried to PATCH. */
  currentState: Record<string, unknown>;
  /** The admin's submitted state that triggered the 409. */
  submittedState: Record<string, unknown>;
  /**
   * Re-submit handler — invoked when the admin clicks "Wyślij ponownie".
   * Receives the composed body (using the per-field choices) and the
   * `current_version` the parent should send back as `If-Match`.
   */
  onResolve: (body: Record<string, unknown>, currentVersion: number) => void;
  /** Discard the conflict surface and return to the live form. */
  onCancel: () => void;
}

/** Render any JSON value as a readable, short string. */
function renderValue(value: unknown): string {
  if (value === null || value === undefined) {
    return "—";
  }
  if (typeof value === "string") {
    return value.length === 0 ? "—" : value;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  if (Array.isArray(value)) {
    return value.map(renderValue).join(", ");
  }
  try {
    return JSON.stringify(value);
  } catch {
    return String(value);
  }
}

export function ConflictResolver({
  currentVersion,
  currentState,
  submittedState,
  onResolve,
  onCancel,
}: ConflictResolverProps): JSX.Element {
  const fields = Object.keys(submittedState);

  // Default to "mine" so the admin's intent is the path of least surprise.
  const [choices, setChoices] = useState<Record<string, RowChoice>>(() => {
    const initial: Record<string, RowChoice> = {};
    for (const key of fields) {
      initial[key] = "mine";
    }
    return initial;
  });

  function setChoice(field: string, next: RowChoice): void {
    setChoices((prev) => ({ ...prev, [field]: next }));
  }

  function onConfirm(): void {
    const body: Record<string, unknown> = {};
    for (const key of fields) {
      const choice = choices[key] ?? "mine";
      body[key] =
        choice === "mine" ? submittedState[key] : currentState[key];
    }
    onResolve(body, currentVersion);
  }

  return (
    <section
      role="alertdialog"
      aria-labelledby="conflict-resolver-heading"
      aria-describedby="conflict-resolver-description"
      className="space-y-4 rounded-md border border-amber-300 bg-amber-50 p-4"
    >
      <header className="space-y-1">
        <h3
          id="conflict-resolver-heading"
          className="text-sm font-semibold text-amber-900"
        >
          Konflikt wersji — inny administrator zmienił to zgłoszenie
        </h3>
        <p
          id="conflict-resolver-description"
          className="text-xs text-amber-800"
        >
          Wybierz dla każdego pola, czy zachować wartość z serwera, czy zastosować
          swoją. Po potwierdzeniu wyślemy nowy PATCH z aktualną wersją{" "}
          <span className="font-mono">{currentVersion}</span>.
        </p>
      </header>

      <ul
        className="space-y-3"
        aria-label="Pola w konflikcie"
        data-testid="conflict-resolver-rows"
      >
        {fields.map((field) => {
          const serverValue = currentState[field];
          const mineValue = submittedState[field];
          const rowChoice = choices[field] ?? "mine";
          const radioName = `conflict-${field}`;
          return (
            <li
              key={field}
              data-testid={`conflict-row-${field}`}
              className="rounded-md border border-amber-200 bg-white p-3"
            >
              <p className="text-sm font-medium text-slate-800">
                <span className="font-mono">{field}</span>
              </p>
              <dl className="mt-2 grid gap-1 text-xs text-slate-700 sm:grid-cols-2">
                <div>
                  <dt className="font-semibold text-slate-600">Wartość serwera</dt>
                  <dd
                    className="break-words font-mono"
                    data-testid={`conflict-server-${field}`}
                  >
                    {renderValue(serverValue)}
                  </dd>
                </div>
                <div>
                  <dt className="font-semibold text-slate-600">Twoja wartość</dt>
                  <dd
                    className="break-words font-mono"
                    data-testid={`conflict-mine-${field}`}
                  >
                    {renderValue(mineValue)}
                  </dd>
                </div>
              </dl>
              <fieldset className="mt-2 flex flex-wrap gap-4 text-sm">
                <legend className="sr-only">
                  Wybór wartości dla pola {field}
                </legend>
                <label className="inline-flex items-center gap-1">
                  <input
                    type="radio"
                    name={radioName}
                    value="server"
                    checked={rowChoice === "server"}
                    onChange={() => setChoice(field, "server")}
                  />
                  <span>Zachowaj serwerową wartość</span>
                </label>
                <label className="inline-flex items-center gap-1">
                  <input
                    type="radio"
                    name={radioName}
                    value="mine"
                    checked={rowChoice === "mine"}
                    onChange={() => setChoice(field, "mine")}
                  />
                  <span>Użyj mojej</span>
                </label>
              </fieldset>
            </li>
          );
        })}
      </ul>

      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant="primary"
          onClick={onConfirm}
          data-testid="conflict-resolver-submit"
        >
          Wyślij ponownie
        </Button>
        <Button
          type="button"
          variant="secondary"
          onClick={onCancel}
          data-testid="conflict-resolver-cancel"
        >
          Anuluj
        </Button>
      </div>
    </section>
  );
}
