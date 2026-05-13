/**
 * Canonical Polish copy for the landing page (`/`) —
 * port-lovable-frontend-ui.
 *
 * Source of truth for every user-facing string the landing page renders.
 * Strings are organised by section. Verbatim port from
 * `lovable-frontend/src/routes/index.tsx`.
 */

/* ---------------------------------------------------------------- Hero */

export const HERO_BADGE = "Zgodne z RODO Art. 33 i 34";
export const HERO_HEADLINE = "Zgłoś naruszenie ochrony danych osobowych.";
export const HERO_LEAD_PREFIX =
  "Bezpłatne narzędzie dla małych organizacji — fundacji, przychodni, szkół i firm — do udokumentowania incydentu i przygotowania zgłoszenia do Prezesa UODO w terminie ";
export const HERO_LEAD_SUFFIX = ".";
export const HERO_PRIMARY_CTA = "Rozpocznij zgłoszenie";
export const HERO_SECONDARY_LINK = "Sprawdź, czy to naruszenie";

export interface HeroStat {
  readonly label: string;
  readonly value: string;
  readonly note: string;
}

export const HERO_STATS: readonly HeroStat[] = [
  {
    label: "Zgłoszeń w 2024",
    value: "14 842",
    note: "do UODO",
  },
  {
    label: "Termin zgłoszenia",
    value: "72 h",
    note: "RODO Art. 33(1)",
  },
  {
    label: "Konto / opłaty",
    value: "brak",
    note: "możesz pozostać anonimowy/a",
  },
];

/* ---------------------------------------------------------- Trust strip */

export interface TrustItem {
  readonly icon: "shield" | "lock" | "clock" | "eu";
  readonly label: string;
}

export const TRUST_ITEMS: readonly TrustItem[] = [
  { icon: "shield", label: "Anonimowe zgłoszenie" },
  { icon: "lock", label: "Dane w UE" },
  { icon: "clock", label: "72-godzinny termin" },
  { icon: "eu", label: "Bez konta" },
];

/* ------------------------------------------------------ Self-assessment */

export const SELF_ASSESSMENT_HEADING =
  "Czy to naruszenie? Sprawdź w 3 krokach.";

export const SELF_ASSESSMENT_STEP1_LEGEND = "Krok 1 — Co się stało?";
export const SELF_ASSESSMENT_STEP1_OPTIONS: readonly {
  readonly value:
    | "unauthorised_access"
    | "loss_or_destruction"
    | "modification"
    | "accidental_disclosure"
    | "device_theft";
  readonly label: string;
}[] = [
  { value: "unauthorised_access", label: "Nieautoryzowany dostęp do danych" },
  { value: "loss_or_destruction", label: "Utrata lub zniszczenie danych" },
  { value: "modification", label: "Zmiana lub modyfikacja danych" },
  { value: "accidental_disclosure", label: "Przypadkowe ujawnienie danych" },
  { value: "device_theft", label: "Kradzież urządzenia (laptop, nośnik)" },
];

export const SELF_ASSESSMENT_STEP2_LEGEND = "Krok 2 — Jakie dane?";
export const SELF_ASSESSMENT_STEP2_OPTIONS: readonly {
  readonly value:
    | "identification"
    | "contact"
    | "financial"
    | "health"
    | "children"
    | "other";
  readonly label: string;
}[] = [
  { value: "identification", label: "Imiona i nazwiska" },
  { value: "contact", label: "Adresy e-mail lub telefony" },
  { value: "financial", label: "Dane finansowe (numery kont, karty)" },
  { value: "health", label: "Dane zdrowotne" },
  { value: "children", label: "Dane dzieci (< 18 lat)" },
  { value: "other", label: "Inne" },
];

export const SELF_ASSESSMENT_STEP3_LEGEND =
  "Krok 3 — Czy dane były zaszyfrowane?";
export const SELF_ASSESSMENT_STEP3_OPTIONS: readonly {
  readonly value: "encrypted_safe" | "exposed" | "unknown";
  readonly label: string;
}[] = [
  { value: "encrypted_safe", label: "Tak, klucz jest bezpieczny" },
  { value: "exposed", label: "Nie, dostęp był możliwy" },
  { value: "unknown", label: "Nie wiem" },
];

export const SELF_ASSESSMENT_OUTCOME_PROBABLE_HEADING =
  "Prawdopodobnie powinieneś/naś zgłosić naruszenie do UODO.";
export const SELF_ASSESSMENT_OUTCOME_PROBABLE_BODY =
  "Masz 72 godziny od momentu wykrycia naruszenia. Formularz prowadzi przez wszystkie wymagane pola.";
export const SELF_ASSESSMENT_OUTCOME_PROBABLE_CTA =
  "Otwórz formularz zgłoszeniowy";

export const SELF_ASSESSMENT_OUTCOME_INTERNAL_HEADING =
  "Może to nie być naruszenie wymagające zgłoszenia do UODO.";
export const SELF_ASSESSMENT_OUTCOME_INTERNAL_BODY =
  "Ale jeśli chcesz to udokumentować wewnętrznie (Art. 33 ust. 5 RODO), możesz wypełnić formularz anonimowo — żaden e-mail ani UODO nie zostanie powiadomiony.";
export const SELF_ASSESSMENT_OUTCOME_INTERNAL_CTA = "Zgłoś wewnętrznie";

export const SELF_ASSESSMENT_DISCLAIMER =
  "Wynik nie zastępuje opinii Inspektora Ochrony Danych — formularz jest jedynie wstępną wskazówką.";

/* ----------------------------------------------------- After-submit */

export const AFTER_SUBMIT_HEADING = "Co się stanie po wysłaniu zgłoszenia?";
export const AFTER_SUBMIT_INTRO =
  "Każde zgłoszenie przechodzi czterostopniową ścieżkę — od odbioru, przez ocenę ryzyka, do decyzji o powiadomieniu UODO i osób, których dane dotyczą.";

export interface AfterSubmitStep {
  readonly title: string;
  readonly body: string;
}

export const AFTER_SUBMIT_STEPS: readonly AfterSubmitStep[] = [
  {
    title: "Otrzymujesz numer referencyjny",
    body: "System nadaje identyfikator w formacie AHE-RRRR-NNN. Zachowaj go — pozwala śledzić status sprawy bez zakładania konta.",
  },
  {
    title: "IOD potwierdza odbiór w 24 godzin",
    body: "Inspektor Ochrony Danych przyjmuje sprawę i potwierdza odbiór. Jeśli zgłoszenie nie jest anonimowe, wysyła potwierdzenie e-mailem.",
  },
  {
    title: "Klasyfikacja ryzyka w terminie 72 godzin",
    body: "Pogłębiona ocena ryzyka zgodnie z RODO Art. 33(3). IOD decyduje o konieczności zgłoszenia do UODO oraz zawiadomienia osób, których dane dotyczą.",
  },
  {
    title: "Decyzja i — jeśli wymagane — draft do UODO",
    body: "Otrzymujesz informację o decyzji. Jeśli zgłoszenie idzie do UODO, IOD eksportuje gotowy PDF zgodny z systemem ZSI i przesyła oficjalne zawiadomienie.",
  },
];

/* ----------------------------------------------------- How it works */

export const HOW_IT_WORKS_HEADING = "Jak to działa";

export interface HowItWorksStep {
  readonly title: string;
  readonly body: string;
}

export const HOW_IT_WORKS_STEPS: readonly HowItWorksStep[] = [
  {
    title: "Wypełniasz sekcje A–J",
    body: "Dziesięć krótkich sekcji prowadzi przez wszystkie pola wymagane przez RODO Art. 33(3) lit. a–d. Formularz pomaga ustalić, co jest obowiązkowe, a co dodatkowe.",
  },
  {
    title: "Walidacja warunkowa po drodze",
    body: "Pola, które nie dotyczą Twojej sytuacji, znikają. Pola wymagane oznaczone gwiazdką. Nie da się wysłać niekompletnego zgłoszenia.",
  },
  {
    title: "Numer sprawy i kopia do schowka",
    body: "Po wysłaniu otrzymujesz unikalny numer AHE-RRRR-NNN z przyciskiem „Kopiuj”. Numer pozwala śledzić status sprawy.",
  },
];

/* --------------------------------------------------------- DPO callout */

export const DPO_CALLOUT_HEADING = "Jesteś Inspektorem Ochrony Danych?";
export const DPO_CALLOUT_BODY =
  "Panel IOD prowadzi rejestr naruszeń (Art. 33 ust. 5 RODO), pozwala klasyfikować ryzyko i eksportować draft zgłoszenia do UODO w formacie ZSI.";
export const DPO_CALLOUT_CTA = "Otwórz panel IOD";

/* ----------------------------------------------------------------- FAQ */

export const FAQ_HEADING = "Najczęściej zadawane pytania";

export interface FaqItem {
  readonly question: string;
  readonly answer: string;
}

export const FAQ_ITEMS: readonly FaqItem[] = [
  {
    question: "Czy mogę zgłosić naruszenie anonimowo?",
    answer:
      "Tak. Zaznacz „Zgłoś anonimowo” w sekcji B formularza. Nie zachowujemy Twoich danych kontaktowych ani adresu IP po wygaśnięciu okresu retencji.",
  },
  {
    question: "Co to UODO i czy zawsze trzeba zgłaszać?",
    answer:
      "UODO to Urząd Ochrony Danych Osobowych — polski organ nadzorczy ds. RODO. Nie wszystkie naruszenia wymagają zgłoszenia (np. zaszyfrowane dane bez ujawnienia klucza). Formularz pomoże podjąć decyzję.",
  },
  {
    question: "Czy mam 72 godziny od odkrycia czy od zdarzenia?",
    answer:
      "Od stwierdzenia naruszenia (discovery). Jeśli odkryłeś/aś naruszenie miesiąc po zdarzeniu, termin liczy się od momentu wykrycia.",
  },
  {
    question: "Co jeśli przegapię 72 godziny?",
    answer:
      "Możesz zgłosić po 72h, ale musisz uzasadnić opóźnienie. Lepiej zgłosić późno niż wcale — formularz prowadzi przez uzasadnienie automatycznie.",
  },
  {
    question: "Czy moje dane są bezpieczne?",
    answer:
      "Tak. Serwer i baza danych są w UE. Nie korzystamy z zewnętrznych usług śledzących ani CDN. Czcionki są hostowane lokalnie.",
  },
  {
    question: "Jak eksportuję zgłoszenie do UODO?",
    answer:
      "Po wypełnieniu formularza IOD może wyeksportować raport jako PDF zgodny z UODO ZSI. Następnie loguje się na biznes.gov.pl i przesyła oficjalne zawiadomienie.",
  },
];
