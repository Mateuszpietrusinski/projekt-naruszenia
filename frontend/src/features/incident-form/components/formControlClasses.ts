/**
 * Shared Tailwind class strings for the feature's native form controls.
 *
 * Holds the visual styling (border, focus ring, contrast-compliant text
 * colours) in one place so every section input renders identically.
 * Contrast values picked to satisfy WCAG 2.1 SC 1.4.3 (≥ 4.5:1 on body
 * text); the focus ring satisfies SC 2.4.7 (Focus Visible).
 */

export const inputClasses =
  "block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm focus:border-blue-600 focus:outline-none focus:ring-2 focus:ring-blue-600 disabled:bg-slate-100 disabled:text-slate-500";

export const textareaClasses =
  `${inputClasses} font-mono leading-relaxed`;

export const selectClasses = inputClasses;

export const checkboxClasses =
  "h-4 w-4 rounded border-slate-400 text-blue-600 focus:ring-2 focus:ring-blue-600";
