/**
 * Frozen Polish copy for Section J consent / declaration clauses.
 *
 * These strings are the canonical legal text rendered next to the two
 * mandatory checkboxes in `SectionJ_Consent`. The wording is intentionally
 * held in a single module so OQ2 (Polish-copy review by the thesis advisor)
 * has exactly one place to amend.
 *
 * See `docs/research/schema-formularza.md` §J and PRD-022 (frontend half).
 */

/**
 * Full information clause attached to `consent_data_processing`.
 *
 * Implements art. 13 RODO obligations for the controller of THIS application
 * (the AHE Łódź thesis project), distinct from the controller of the
 * incident that is being reported.
 */
export const CONSENT_DATA_PROCESSING_TEXT =
  "Wyrażam zgodę na przetwarzanie moich danych osobowych zawartych w niniejszym " +
  "formularzu przez administratora aplikacji — Akademię Humanistyczno-Ekonomiczną " +
  "w Łodzi (projekt zaliczeniowy, Temat 16, Grupa 11) — w celu obsługi zgłoszenia " +
  "naruszenia ochrony danych osobowych zgodnie z art. 33 i 34 RODO. Podstawą " +
  "prawną przetwarzania jest art. 6 ust. 1 lit. a RODO (zgoda). Dane będą " +
  "przechowywane przez okres niezbędny do realizacji obowiązku zgłoszenia oraz " +
  "udokumentowania w rejestrze naruszeń (art. 33 ust. 5 RODO). Przysługuje mi " +
  "prawo dostępu do danych, ich sprostowania, usunięcia, ograniczenia " +
  "przetwarzania oraz wycofania zgody w dowolnym momencie. Zgoda jest dobrowolna, " +
  "lecz jej brak uniemożliwia złożenie zgłoszenia w formie nieanonimowej.";

/**
 * Truthfulness oath attached to `declaration_truthfulness`.
 *
 * Mirrors the UODO/ZSI declaration of conformity required by Polish supervisory
 * practice before a breach report can be processed.
 */
export const DECLARATION_TRUTHFULNESS_TEXT =
  "Oświadczam, że informacje podane w niniejszym formularzu są zgodne z prawdą " +
  "i kompletne według mojej najlepszej wiedzy. Jestem świadom(a), że " +
  "podanie nieprawdziwych informacji może skutkować odpowiedzialnością prawną " +
  "oraz uniemożliwić właściwą reakcję na zgłoszone naruszenie.";
