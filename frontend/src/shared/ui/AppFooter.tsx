/**
 * Application footer — port-lovable-frontend-ui.
 *
 * Renders the `<footer role="contentinfo">` landmark on every route.
 * Structure mirrors lovable's `SiteFooter`: a three-column upper band
 * (brand · "Podstawa prawna" · "Bezpieczeństwo") and a bottom bar with
 * the dated copyright on the left and the "WCAG 2.2 AA · Polska wersja
 * językowa" label on the right.
 */
import { Link } from "react-router-dom";

function ShieldGlyph({ size = 14 }: { readonly size?: number }): JSX.Element {
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M16 3 5 7v8c0 6.5 4.6 11.7 11 14 6.4-2.3 11-7.5 11-14V7L16 3Z" />
    </svg>
  );
}

export function AppFooter(): JSX.Element {
  const year = new Date().getFullYear();
  return (
    <footer
      role="contentinfo"
      className="border-t border-border bg-surface-sunken"
    >
      <div className="mx-auto grid max-w-6xl gap-8 px-5 py-12 text-sm text-muted-foreground md:grid-cols-3">
        <div>
          <Link
            to="/"
            className="flex items-center gap-2 font-semibold text-foreground"
          >
            <span
              aria-hidden="true"
              className="grid h-7 w-7 place-items-center rounded-md bg-primary-600 text-text-on-brand"
            >
              <ShieldGlyph size={14} />
            </span>
            UODOprep
          </Link>
          <p className="mt-3 max-w-xs leading-relaxed">
            Warstwa przygotowawcza zgłoszeń naruszeń ochrony danych osobowych
            zgodnie z RODO Art. 33 i 34. Projekt dyplomowy, AHE Łódź.
          </p>
        </div>
        <div>
          <h4 className="font-semibold text-foreground">Podstawa prawna</h4>
          <ul className="mt-3 space-y-2">
            <li>RODO (UE) 2016/679 — Art. 33, 34</li>
            <li>Ustawa z 10 maja 2018 r. o ochronie danych osobowych</li>
            <li>Dz.U. 2019 poz. 848 — dostępność cyfrowa</li>
          </ul>
        </div>
        <div>
          <h4 className="font-semibold text-foreground">Bezpieczeństwo</h4>
          <ul className="mt-3 space-y-2">
            <li>Dane wyłącznie w UE</li>
            <li>Brak zewnętrznych skryptów śledzących</li>
            <li>Czcionki samohostowane (wyrok LG München 2022)</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col items-start justify-between gap-2 px-5 py-5 text-xs text-muted-foreground sm:flex-row sm:items-center">
          <span>
            © {year} UODOprep — projekt dyplomowy, AHE Łódź. Wszelkie prawa
            zastrzeżone.
          </span>
          <span>WCAG 2.2 AA · Polska wersja językowa</span>
        </div>
      </div>
    </footer>
  );
}
