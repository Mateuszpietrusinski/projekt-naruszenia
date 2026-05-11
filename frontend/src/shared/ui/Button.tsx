/* global HTMLButtonElement */
/**
 * Tailwind-styled button primitive with visible focus ring.
 *
 * Responsibilities:
 *  - Provide the three button visual variants (`primary`, `secondary`,
 *    `ghost`) the admin panel needs.
 *  - Keep the native `<button>` API intact (type, disabled, onClick, etc.)
 *    so callers don't lose accessibility behaviour.
 *  - When `isLoading` is true, render a `<Spinner />` alongside the label
 *    and force `aria-busy="true"`.
 *
 * No CSS-in-JS, no per-component CSS — Tailwind only.
 */
import type { ButtonHTMLAttributes, ReactNode } from "react";

import { Spinner } from "./Spinner";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /** Visual style. Default `primary`. */
  variant?: ButtonVariant | undefined;
  /** When true, prepend a spinner and set `aria-busy`. */
  isLoading?: boolean | undefined;
  /** Button content (Polish UI copy). */
  children: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-blue-700 text-white hover:bg-blue-800 focus-visible:ring-blue-600 disabled:bg-blue-300",
  secondary:
    "bg-white text-slate-900 border border-slate-300 hover:bg-slate-100 focus-visible:ring-slate-500 disabled:bg-slate-100 disabled:text-slate-400",
  ghost:
    "bg-transparent text-blue-700 hover:bg-blue-50 focus-visible:ring-blue-600 disabled:text-slate-400",
  danger:
    "bg-red-700 text-white hover:bg-red-800 focus-visible:ring-red-600 disabled:bg-red-300",
};

const BASE_CLASSES =
  "inline-flex items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-semibold shadow-sm transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:cursor-not-allowed";

export function Button({
  variant = "primary",
  isLoading = false,
  type = "button",
  disabled,
  children,
  className,
  ...rest
}: ButtonProps): JSX.Element {
  const composed = [BASE_CLASSES, VARIANT_CLASSES[variant], className ?? ""]
    .filter(Boolean)
    .join(" ");
  return (
    <button
      {...rest}
      type={type}
      disabled={disabled === true || isLoading}
      aria-busy={isLoading || undefined}
      aria-disabled={disabled === true || isLoading || undefined}
      className={composed}
    >
      {isLoading ? <Spinner size={14} /> : null}
      {children}
    </button>
  );
}
