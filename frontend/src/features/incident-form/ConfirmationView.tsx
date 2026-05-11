/**
 * Confirmation panel rendered after a successful POST /api/incidents.
 *
 * Fights `benchmarks.md` anti-pattern §1 ("po wysłaniu cisza") by:
 *  1. Displaying a `role="status"` success heading.
 *  2. Showing the issued `public_id` in a large monospace `<code>` element
 *     with `aria-label="numer zgłoszenia"` so screen readers announce it.
 *  3. Providing `<CopyPublicIdButton>` for one-click copy, which announces
 *     success into the page-level live region (PRD-GAP-FE-02).
 *  4. Reminding the reporter to keep the number for art. 33 ust. 4 RODO.
 *  5. Offering a "Złóż kolejne zgłoszenie" link that triggers `onReset()`,
 *     which clears the form and returns the page to editing mode.
 */
import { CopyPublicIdButton } from "./components/CopyPublicIdButton";

export interface ConfirmationViewProps {
  /** The public_id returned by the backend, e.g. "AHE-2026-042". */
  publicId: string;
  /** Reset callback returning the page to the editing state with a blank form. */
  onReset: () => void;
}

export function ConfirmationView({
  publicId,
  onReset,
}: ConfirmationViewProps): JSX.Element {
  return (
    <section
      aria-labelledby="confirmation-heading"
      className="mt-6 rounded-md border border-green-200 bg-green-50 p-8"
    >
      <h2
        id="confirmation-heading"
        role="status"
        className="text-2xl font-semibold text-green-900"
      >
        Zgłoszenie przyjęte
      </h2>
      <p className="mt-4 text-sm text-slate-700">
        Numer zgłoszenia:
      </p>
      <code
        aria-label="numer zgłoszenia"
        className="mt-2 inline-block rounded-md bg-white px-4 py-2 font-mono text-2xl font-bold text-slate-900 shadow-sm"
      >
        {publicId}
      </code>
      <div className="mt-4">
        <CopyPublicIdButton value={publicId} />
      </div>
      <p className="mt-6 text-sm text-slate-700">
        Zapisz numer zgłoszenia. Będzie wymagany przy uzupełnieniach
        (zgłoszenie uzupełniające art. 33 ust. 4 RODO).
      </p>
      <p className="mt-6">
        <button
          type="button"
          onClick={onReset}
          className="text-sm font-medium text-blue-700 underline hover:text-blue-900 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:ring-offset-2"
        >
          Złóż kolejne zgłoszenie
        </button>
      </p>
    </section>
  );
}
