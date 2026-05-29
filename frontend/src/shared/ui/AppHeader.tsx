/**
 * Application banner — port-lovable-frontend-ui.
 *
 * Renders the sticky top-of-page `<header role="banner">` consumed by
 * every public route (`/`, `/report`, `/admin/login`) and every admin
 * route. The header surfaces the UODOprep wordmark + shield-with-checkmark
 * glyph and a 5-item navigation:
 *   Strona główna · Jak to działa · FAQ · Panel IOD · Zgłoś naruszenie.
 *
 * The "Zgłoś naruszenie" CTA is the only filled-button affordance in the
 * header; the other nav items render as quiet text links.
 *
 * No props — the component is a pure render. The previous `nowoscBadge`
 * slot is removed (lovable does not include a Nowość announcement pill).
 */
import { Link } from "react-router-dom";

/**
 * Inline shield-with-checkmark SVG glyph (mirrors lovable's site-chrome).
 * Painted in `currentColor` so it inherits the surrounding text color in
 * Windows High Contrast mode and during dark-mode token flips.
 */
function ShieldGlyph({ size = 18 }: { readonly size?: number }): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.4"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M16 3 5 7v8c0 6.5 4.6 11.7 11 14 6.4-2.3 11-7.5 11-14V7L16 3Z" />
      <path d="m11 16 3.5 3.5L21 13" />
    </svg>
  );
}

/**
 * Banner landmark rendered at the top of every route. Sticky positioning +
 * backdrop-saturate matches lovable's chrome.
 */
export function AppHeader(): JSX.Element {
  return (
    <header
      role="banner"
      className="sticky top-0 z-40 border-b border-border bg-background backdrop-blur-md backdrop-saturate-150"
    >
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-5">
        <Link
          to="/"
          className="flex items-center gap-2.5 font-semibold tracking-tight text-foreground"
        >
          <span
            aria-hidden="true"
            className="grid h-8 w-8 place-items-center rounded-md bg-primary-600 text-text-on-brand"
          >
            <ShieldGlyph size={18} />
          </span>
          <span>UODOprep</span>
          <span className="hidden text-xs font-normal text-muted-foreground sm:inline">
            — zgłoszenia naruszeń
          </span>
        </Link>
        <nav
          aria-label="Główna nawigacja"
          className="flex items-center gap-1 text-sm"
        >
          <Link
            to="/"
            className="rounded-md border-b-2 border-transparent px-3 py-2 text-muted-foreground hover:border-current hover:bg-surface-tinted hover:text-foreground"
          >
            Strona główna
          </Link>
          <a
            href="/#jak-to-dziala"
            className="hidden rounded-md border-b-2 border-transparent px-3 py-2 text-muted-foreground hover:border-current hover:bg-surface-tinted hover:text-foreground md:inline-block"
          >
            Jak to działa
          </a>
          <a
            href="/#faq"
            className="hidden rounded-md border-b-2 border-transparent px-3 py-2 text-muted-foreground hover:border-current hover:bg-surface-tinted hover:text-foreground md:inline-block"
          >
            FAQ
          </a>
          <Link
            to="/admin/login"
            className="hidden rounded-md border-b-2 border-transparent px-3 py-2 text-muted-foreground hover:border-current hover:bg-surface-tinted hover:text-foreground sm:inline-block"
          >
            Panel IOD
          </Link>
          <Link
            to="/report"
            className="ml-2 inline-flex items-center gap-2 rounded-md bg-primary-600 px-4 py-2 text-sm font-semibold text-text-on-brand shadow-civic-md hover:bg-primary-700 forced-colors:border forced-colors:border-[ButtonText]"
          >
            Zgłoś naruszenie
          </Link>
        </nav>
      </div>
    </header>
  );
}
