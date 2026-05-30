/**
 * Tailwind 3.4 configuration — port-lovable-frontend-ui.
 *
 * `theme.extend` is additive: every Tailwind default still resolves so
 * existing admin/form components keep their utility classes until a
 * future re-skin proposal migrates them. New surfaces should consume the
 * tokens declared here (`bg-primary-600`, `text-foreground`, `bg-surface`,
 * `shadow-civic-md`, …).
 *
 * Color values resolve through CSS custom properties from
 * src/shared/design-tokens.css so a token swap is a single-file edit.
 */

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "media",
  theme: {
    extend: {
      colors: {
        primary: {
          50: "var(--color-primary-50)",
          100: "var(--color-primary-100)",
          200: "var(--color-primary-200)",
          300: "var(--color-primary-300)",
          400: "var(--color-primary-400)",
          500: "var(--color-primary-500)",
          600: "var(--color-primary-600)",
          700: "var(--color-primary-700)",
          800: "var(--color-primary-800)",
          900: "var(--color-primary-900)",
          950: "var(--color-primary-950)",
          DEFAULT: "var(--color-primary-600)",
          foreground: "var(--color-primary-foreground)",
        },
        neutral: {
          0: "var(--color-neutral-0)",
          50: "var(--color-neutral-50)",
          100: "var(--color-neutral-100)",
          200: "var(--color-neutral-200)",
          300: "var(--color-neutral-300)",
          400: "var(--color-neutral-400)",
          500: "var(--color-neutral-500)",
          600: "var(--color-neutral-600)",
          700: "var(--color-neutral-700)",
          800: "var(--color-neutral-800)",
          900: "var(--color-neutral-900)",
          950: "var(--color-neutral-950)",
        },
        accent: {
          500: "var(--color-accent-500)",
          600: "var(--color-accent-600)",
          700: "var(--color-accent-700)",
          coral: "var(--color-accent-coral)",
        },
        success: "var(--color-success)",
        warning: "var(--color-warning)",
        danger: "var(--color-danger)",
        destructive: "var(--color-danger)",
        info: "var(--color-info)",
        "bg-page": "var(--color-bg-page)",
        "bg-elevated": "var(--color-bg-elevated)",
        "bg-sunken": "var(--color-bg-sunken)",
        background: "var(--color-bg-page)",
        foreground: "var(--color-foreground)",
        surface: "var(--color-surface)",
        "surface-tinted": "var(--color-surface-tinted)",
        "surface-sunken": "var(--color-surface-sunken)",
        "border-token": "var(--color-border)",
        "border-strong": "var(--color-border-strong)",
        border: "var(--color-border)",
        "text-primary": "var(--color-text-primary)",
        "text-secondary": "var(--color-text-secondary)",
        "text-muted": "var(--color-text-muted)",
        "text-on-brand": "var(--color-text-on-brand)",
        "muted-foreground": "var(--color-muted-foreground)",
      },
      fontFamily: {
        sans: ["Inter", '"Noto Sans"', "system-ui", "-apple-system", "sans-serif"],
      },
      fontSize: {
        xs: [
          "clamp(0.75rem, 0.72rem + 0.15vw, 0.8125rem)",
          { lineHeight: "1.6", letterSpacing: "0.01em" },
        ],
        sm: [
          "clamp(0.8125rem, 0.78rem + 0.17vw, 0.875rem)",
          { lineHeight: "1.6", letterSpacing: "0.005em" },
        ],
        base: [
          "clamp(1rem, 0.96rem + 0.19vw, 1.0625rem)",
          { lineHeight: "1.65", letterSpacing: "0" },
        ],
        lg: [
          "clamp(1.0625rem, 1.02rem + 0.21vw, 1.125rem)",
          { lineHeight: "1.65", letterSpacing: "0" },
        ],
        xl: [
          "clamp(1.125rem, 1.05rem + 0.35vw, 1.333rem)",
          { lineHeight: "1.5", letterSpacing: "-0.01em" },
        ],
        "2xl": [
          "clamp(1.333rem, 1.2rem + 0.58vw, 1.777rem)",
          { lineHeight: "1.4", letterSpacing: "-0.015em" },
        ],
        "3xl": [
          "clamp(1.777rem, 1.6rem + 0.8vw, 2.369rem)",
          { lineHeight: "1.3", letterSpacing: "-0.02em" },
        ],
        "display-xl": [
          "clamp(2.369rem, 2.1rem + 1.15vw, 3.157rem)",
          { lineHeight: "1.15", letterSpacing: "-0.03em" },
        ],
        "display-2xl": [
          "clamp(2.8125rem, 2.4rem + 1.6vw, 4rem)",
          {
            lineHeight: "1.04",
            letterSpacing: "-0.04em",
            fontWeight: "900",
          },
        ],
      },
      boxShadow: {
        card: "var(--shadow-card)",
        elevated: "var(--shadow-elevated)",
        "civic-sm": "var(--shadow-civic-sm)",
        "civic-md": "var(--shadow-civic-md)",
        "civic-lg": "var(--shadow-civic-lg)",
      },
      spacing: {
        tight: "1.25rem",
        fluent: "2rem",
        spacious: "3rem",
        section: "5rem",
      },
      borderRadius: {
        sharp: "2px",
        control: "6px",
        card: "10px",
        modal: "12px",
      },
      transitionDuration: {
        instant: "80ms",
        fast: "150ms",
        base: "200ms",
        slow: "300ms",
      },
      transitionTimingFunction: {
        out: "cubic-bezier(0, 0, 0.2, 1)",
        "in-out": "cubic-bezier(0.4, 0, 0.2, 1)",
        emphasis: "cubic-bezier(0.2, 0, 0, 1)",
      },
    },
  },
  plugins: [],
};
