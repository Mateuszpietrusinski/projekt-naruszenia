/**
 * Skip-to-main link — port-lovable-frontend-ui.
 *
 * Provides the first focusable element on the page so keyboard-only users
 * can bypass the banner navigation (WCAG SC 2.4.1 Bypass Blocks). Hidden
 * until focused, then paints over the banner with `bg-primary-600` and
 * white text. Targets the page `<main id="tresc">` element.
 */
export function SkipToMain(): JSX.Element {
  return (
    <a
      href="#tresc"
      className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-primary-600 focus:px-4 focus:py-2 focus:text-base focus:font-semibold focus:text-text-on-brand"
    >
      Przejdź do treści
    </a>
  );
}
