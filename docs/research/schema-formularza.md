# Schemat Formularza Zgłoszenia Naruszenia Bezpieczeństwa Danych

**Projekt zaliczeniowy AHE Łódź — Temat 16, Grupa 11**
Mateusz Pietrusiński 167028 / Arleta Jędrzejczak 166998
Aplikacja webowa: React (frontend) + Python (backend)
Podstawy prawne i metodyczne: art. 33 ust. 3 RODO, formularz UODO/ZSI (biznes.gov.pl), NIST SP 800-61r2/r3, ENISA Severity Methodology

---

## 1. Tabela schematu pól formularza

### Sekcja A — Identyfikacja zgłoszenia (generowana automatycznie przez system)

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `report_id` | text (auto) | Y | UUID v4, read-only | Unikalny numer zgłoszenia generowany przez backend w momencie zapisu |
| `report_date` | date (auto) | Y | ISO 8601, read-only | Data i czas złożenia formularza (UTC); ustawiany przez serwer |
| `report_type` | select | Y | wartość z enum `ReportType` | Typ zgłoszenia: wstępne / kompletne / uzupełniające |
| `status` | select (auto) | Y | wartość z enum `ReportStatus`, read-only dla zgłaszającego | Status obsługi — widoczny w panelu administratora; ustawiany przez system/IOD |

### Sekcja B — Zgłaszający

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `reporter_anonymous` | boolean | Y | — | Czy zgłoszenie jest anonimowe; gdy TRUE, pola B2–B5 są ukryte i zapisywane jako NULL |
| `reporter_first_name` | text | N* | max 100 znaków, tylko litery/spacje/myślniki; wymagane gdy `reporter_anonymous = FALSE` | Imię zgłaszającego |
| `reporter_last_name` | text | N* | max 100 znaków; wymagane gdy `reporter_anonymous = FALSE` | Nazwisko zgłaszającego |
| `reporter_email` | text | N* | format RFC 5321; wymagane gdy `reporter_anonymous = FALSE` | Adres e-mail do kontaktu zwrotnego |
| `reporter_phone` | text | N | regex `^\+?[0-9\s\-]{7,15}$` | Numer telefonu (opcjonalny nawet gdy nieanonimowy) |
| `reporter_role` | select | N* | wartość z enum `ReporterRole`; wymagane gdy `reporter_anonymous = FALSE` | Rola zgłaszającego w organizacji |

*Pola oznaczone N* stają się wymagane warunkowo na podstawie flagi `reporter_anonymous`.

### Sekcja C — Organizacja, której dotyczy naruszenie

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `org_name` | text | Y | max 250 znaków | Pełna nazwa organizacji (administratora danych) |
| `org_regon` | text | N | regex `^\d{9}(\d{5})?$` (9 lub 14 cyfr) | Numer REGON organizacji |
| `org_nip` | text | N | regex `^\d{10}$` | NIP organizacji (pomocniczo) |
| `org_address` | textarea | N | max 300 znaków | Adres siedziby organizacji |
| `org_has_dpo` | boolean | Y | — | Czy organizacja wyznaczyła Inspektora Ochrony Danych (IOD) |
| `dpo_name` | text | N* | max 150 znaków; wymagane gdy `org_has_dpo = TRUE` | Imię i nazwisko IOD |
| `dpo_email` | text | N* | format RFC 5321; wymagane gdy `org_has_dpo = TRUE` | Służbowy adres e-mail IOD |
| `dpo_phone` | text | N | regex telefonu | Telefon IOD |
| `controller_contact_name` | text | N* | max 150 znaków; wymagane gdy `org_has_dpo = FALSE` | Imię i nazwisko osoby kontaktowej (gdy brak IOD) |
| `controller_contact_email` | text | N* | format RFC 5321; wymagane gdy `org_has_dpo = FALSE` | E-mail osoby kontaktowej (gdy brak IOD) |

### Sekcja D — Opis incydentu

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `incident_occurred_date` | date | Y | nie może być w przyszłości; format ISO 8601 | Data wystąpienia naruszenia (lub szacowana data początku) |
| `incident_occurred_time` | text | N | regex `^([01]\d|2[0-3]):[0-5]\d$` | Godzina wystąpienia (HH:MM), jeśli znana |
| `incident_detected_date` | date | Y | >= `incident_occurred_date`; nie może być w przyszłości | Data wykrycia naruszenia przez organizację |
| `incident_detected_time` | text | N | regex HH:MM | Godzina wykrycia |
| `incident_location_system` | text | Y | max 200 znaków | Miejsce zdarzenia lub system informatyczny, którego dotyczy naruszenie |
| `incident_summary` | text | Y | 20–300 znaków | Krótki opis naruszenia (tytuł incydentu) |
| `incident_description` | textarea | Y | 50–4000 znaków | Szczegółowy opis przebiegu naruszenia (co, jak, kiedy, kto) |
| `incident_detection_source` | select | Y | wartość z enum `DetectionSource` | Źródło wykrycia naruszenia |
| `notification_delay_reason` | textarea | N* | 20–1000 znaków; wymagane gdy `report_date - incident_detected_date > 72h` | Uzasadnienie opóźnienia zgłoszenia ponad 72 godziny (wymóg art. 33 ust. 1 RODO) |

### Sekcja E — Kategoria naruszenia

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `breach_type` | multiselect | Y | min 1 wartość; wartości z enum `BreachType` | Rodzaj naruszenia: poufności / integralności / dostępności (zgodnie z CIA-triad ENISA) |
| `breach_cause` | select | Y | wartość z enum `BreachCause` | Przyczyna naruszenia |
| `breach_cause_detail` | textarea | N* | max 1000 znaków; wymagane gdy `breach_cause = OTHER` | Doprecyzowanie przyczyny gdy wybrano "inne" |
| `malicious_intent` | boolean | Y | — | Czy naruszenie było wynikiem celowego działania (złośliwego) — kryterium ENISA |

### Sekcja F — Dane objęte naruszeniem

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `affected_person_categories` | multiselect | Y | min 1 wartość; wartości z enum `PersonCategory` | Kategorie osób, których dane dotyczą |
| `affected_data_categories` | multiselect | Y | min 1 wartość; wartości z enum `DataCategory` | Kategorie danych osobowych objętych naruszeniem |
| `special_categories_art9` | boolean | Y | — | Czy wśród danych są szczególne kategorie z art. 9 RODO (dane wrażliwe) |
| `affected_persons_count_estimate` | text | Y | liczba całkowita >= 0 lub wartość "nieznana"; regex `^\d+$|^nieznana$` | Szacowana liczba osób, których dane dotyczą |
| `affected_records_count_estimate` | text | Y | jak wyżej | Szacowana liczba rekordów danych objętych naruszeniem |
| `children_involved` | boolean | Y | — | Czy wśród poszkodowanych są dzieci (osoby poniżej 18 lat) — kryterium ENISA podwyższające ryzyko |
| `data_encrypted` | boolean | Y | — | Czy naruszone dane były zaszyfrowane (wpływ na ocenę ryzyka ENISA) |
| `data_pseudonymised` | boolean | Y | — | Czy naruszone dane były pseudonimizowane |

### Sekcja G — Skutki i ryzyko

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `risk_level` | select | Y | wartość z enum `RiskLevel` | Ocena poziomu ryzyka dla praw i wolności osób fizycznych |
| `risk_justification` | textarea | Y | 30–2000 znaków | Uzasadnienie oceny ryzyka — opis metodyki (ENISA: DPC, EI, CB) |
| `potential_consequences` | multiselect | Y | min 1 wartość; wartości z enum `PotentialConsequence` | Potencjalne skutki naruszenia dla osób fizycznych |
| `consequences_description` | textarea | Y | 20–2000 znaków | Opisowe rozwinięcie skutków dla osób fizycznych |
| `subjects_notified` | boolean | Y | — | Czy osoby, których dane dotyczą, zostały lub zostaną powiadomione (art. 34 RODO) |
| `subjects_notification_reason` | textarea | N* | max 1000 znaków; wymagane gdy `subjects_notified = FALSE` | Uzasadnienie braku powiadomienia osób (np. dane były zaszyfrowane) |

### Sekcja H — Działania podjęte

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `containment_measures` | textarea | Y | 20–3000 znaków | Działania zabezpieczające podjęte natychmiastowo (izolacja systemu, zmiana haseł, etc.) |
| `remediation_measures` | textarea | N | max 3000 znaków | Planowane lub podjęte działania naprawcze (długoterminowe) |
| `communication_with_subjects` | textarea | N | max 2000 znaków | Opis komunikacji z osobami, których dane dotyczą (treść, kanał, termin) |
| `supervisory_authority_notified` | boolean | Y | — | Czy zgłoszono lub planuje się zgłoszenie do organu nadzorczego (UODO) |
| `supervisory_notification_date` | date | N* | wymagane gdy `supervisory_authority_notified = TRUE` | Data zgłoszenia do UODO |

### Sekcja I — Załączniki

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `attachments` | file (multiple) | N | max 5 plików; max 10 MB łącznie; dozwolone typy: PDF, PNG, JPG, JPEG, TXT, LOG, CSV, DOCX, XLSX | Logi systemowe, zrzuty ekranu, korespondencja, raporty z narzędzi forensycznych |

### Sekcja J — Zgody i oświadczenia

| Nazwa pola | Typ | Wymagane | Walidacja | Opis |
|---|---|---|---|---|
| `consent_data_processing` | boolean | Y | musi być TRUE; blokada submit gdy FALSE | Zgoda zgłaszającego na przetwarzanie jego danych osobowych zawartych w formularzu przez administratora aplikacji (art. 6 ust. 1 lit. a RODO) — pole z pełną treścią klauzuli informacyjnej |
| `declaration_truthfulness` | boolean | Y | musi być TRUE; blokada submit gdy FALSE | Oświadczenie zgłaszającego o prawdziwości i kompletności podanych informacji według najlepszej wiedzy |
| `declaration_date` | date (auto) | Y | ustawiany przez system, read-only | Data złożenia oświadczenia (= `report_date`) |

---

## 2. Słownik wartości (enumy)

### `ReportType`
| Wartość | Etykieta |
|---|---|
| `PRELIMINARY` | Wstępne (brak pełnych danych, ryzyko przekroczenia 72h) |
| `COMPLETE` | Kompletne (pełny obraz naruszenia) |
| `SUPPLEMENTARY` | Uzupełniające (dosłanie brakujących informacji) |

### `ReportStatus`
| Wartość | Etykieta |
|---|---|
| `SUBMITTED` | Złożone |
| `IN_REVIEW` | W trakcie analizy |
| `PENDING_INFO` | Oczekuje na uzupełnienie |
| `ESCALATED_UODO` | Przekazane do UODO |
| `CLOSED_NO_BREACH` | Zamknięte — brak naruszenia |
| `CLOSED_RESOLVED` | Zamknięte — naruszenie obsłużone |
| `ARCHIVED` | Zarchiwizowane |

### `ReporterRole`
| Wartość | Etykieta |
|---|---|
| `EMPLOYEE` | Pracownik organizacji |
| `MANAGER` | Kierownik / przełożony |
| `IT_STAFF` | Pracownik działu IT |
| `DPO` | Inspektor Ochrony Danych (IOD) |
| `EXTERNAL_USER` | Użytkownik zewnętrzny systemu |
| `CONTRACTOR` | Kontrahent / podwykonawca |
| `CUSTOMER` | Klient |
| `OTHER` | Inne |

### `BreachType` (CIA-triad)
| Wartość | Etykieta |
|---|---|
| `CONFIDENTIALITY` | Naruszenie poufności (nieuprawniony dostęp / ujawnienie) |
| `INTEGRITY` | Naruszenie integralności (nieuprawniona modyfikacja / uszkodzenie) |
| `AVAILABILITY` | Naruszenie dostępności (zniszczenie / utrata dostępu do danych) |

### `BreachCause` (NIST 800-61r2 + ENISA)
| Wartość | Etykieta |
|---|---|
| `MALICIOUS_EXTERNAL` | Atak zewnętrzny (hacking, malware, phishing) |
| `MALICIOUS_INTERNAL` | Działanie złośliwe wewnątrz organizacji |
| `HUMAN_ERROR` | Błąd ludzki (przypadkowe ujawnienie, wysyłka do złego odbiorcy) |
| `SYSTEM_FAILURE` | Awaria systemu / oprogramowania |
| `PHYSICAL_LOSS` | Zagubienie / kradzież nośnika fizycznego |
| `INADEQUATE_DISPOSAL` | Niewłaściwe usunięcie danych / sprzętu |
| `THIRD_PARTY` | Incydent u podmiotu przetwarzającego (procesora) |
| `OTHER` | Inne (wymagane doprecyzowanie) |

### `DetectionSource`
| Wartość | Etykieta |
|---|---|
| `INTERNAL_AUDIT` | Wewnętrzny audyt / monitoring |
| `SECURITY_SYSTEM` | System bezpieczeństwa (SIEM, IDS/IPS) |
| `EMPLOYEE_REPORT` | Zgłoszenie pracownika |
| `CUSTOMER_REPORT` | Zgłoszenie klienta / użytkownika |
| `EXTERNAL_RESEARCHER` | Zgłoszenie zewnętrznego badacza bezpieczeństwa |
| `THIRD_PARTY_NOTIFICATION` | Powiadomienie przez podmiot trzeci |
| `SUPERVISORY_AUTHORITY` | Informacja od organu nadzorczego |
| `MEDIA` | Media / publiczne ujawnienie |
| `OTHER` | Inne |

### `PersonCategory`
| Wartość | Etykieta |
|---|---|
| `EMPLOYEES` | Pracownicy organizacji |
| `CUSTOMERS` | Klienci |
| `PATIENTS` | Pacjenci |
| `STUDENTS` | Uczniowie / studenci |
| `CHILDREN` | Dzieci (poniżej 18 lat) |
| `PUBLIC` | Osoby z szerokiej populacji |
| `OTHER` | Inne |

### `DataCategory`
| Wartość | Etykieta |
|---|---|
| `IDENTIFICATION` | Dane identyfikacyjne (imię, nazwisko, PESEL, nr dokumentu) |
| `CONTACT` | Dane kontaktowe (adres, e-mail, telefon) |
| `FINANCIAL` | Dane finansowe (numery kont, transakcje, wynagrodzenie) |
| `LOCATION` | Dane lokalizacyjne |
| `BEHAVIORAL` | Dane behawioralne / profilowanie |
| `HEALTH` | Dane dotyczące zdrowia (art. 9 RODO) |
| `GENETIC` | Dane genetyczne (art. 9 RODO) |
| `BIOMETRIC` | Dane biometryczne (art. 9 RODO) |
| `RACIAL_ETHNIC` | Pochodzenie rasowe lub etniczne (art. 9 RODO) |
| `POLITICAL` | Poglądy polityczne (art. 9 RODO) |
| `RELIGIOUS` | Przekonania religijne (art. 9 RODO) |
| `TRADE_UNION` | Przynależność do związków zawodowych (art. 9 RODO) |
| `SEXUAL` | Orientacja seksualna / życie seksualne (art. 9 RODO) |
| `JUDICIAL` | Wyroki skazujące i naruszenia prawa (art. 10 RODO) |
| `CREDENTIALS` | Dane uwierzytelniające (loginy, hasła) |
| `OTHER` | Inne |

### `RiskLevel` (ENISA Severity = DPC × EI × CB)
| Wartość | Etykieta | Próg ENISA |
|---|---|---|
| `LOW` | Niskie | wynik < 2 |
| `MEDIUM` | Średnie | 2–3 |
| `HIGH` | Wysokie | 3–4 |
| `VERY_HIGH` | Bardzo wysokie | > 4 |

### `PotentialConsequence`
| Wartość | Etykieta |
|---|---|
| `DISCRIMINATION` | Dyskryminacja |
| `IDENTITY_THEFT` | Kradzież tożsamości / oszustwo |
| `FINANCIAL_LOSS` | Strata finansowa |
| `REPUTATIONAL_DAMAGE` | Szkoda reputacyjna |
| `LOSS_OF_CONFIDENTIALITY` | Utrata poufności (tajemnica zawodowa) |
| `SOCIAL_DISADVANTAGE` | Wykluczenie społeczne / stygmatyzacja |
| `PHYSICAL_HARM` | Zagrożenie fizyczne |
| `PSYCHOLOGICAL_HARM` | Szkoda psychologiczna |
| `LOSS_OF_CONTROL` | Utrata kontroli nad danymi |
| `OTHER` | Inne |

---

## 3. Mapowanie pól na art. 33 ust. 3 RODO

| Element art. 33 ust. 3 RODO | Litera | Pokrywające pola |
|---|---|---|
| Charakter naruszenia, kategorie/liczba osób, kategorie/liczba rekordów | lit. a | `breach_type`, `breach_cause`, `incident_description`, `affected_person_categories`, `affected_persons_count_estimate`, `affected_data_categories`, `affected_records_count_estimate`, `special_categories_art9`, `children_involved` |
| Dane kontaktowe IOD lub punktu kontaktowego | lit. b | `dpo_name`, `dpo_email`, `dpo_phone` (gdy IOD); `controller_contact_name`, `controller_contact_email` (gdy brak IOD) |
| Prawdopodobne konsekwencje naruszenia | lit. c | `potential_consequences`, `consequences_description`, `risk_level`, `risk_justification` |
| Środki zastosowane / proponowane | lit. d | `containment_measures`, `remediation_measures`, `communication_with_subjects`, `subjects_notified` |
| Uzasadnienie opóźnienia >72h (art. 33 ust. 1) | — | `notification_delay_reason` (warunkowo) |

---

## 4. Notatki UX

### Logika warunkowa
- Sekcja B — pola identyfikacyjne ukrywane gdy `reporter_anonymous = TRUE`.
- Sekcja C — blok IOD vs blok osoby kontaktowej zależnie od `org_has_dpo`.
- `breach_cause_detail` — widoczne tylko gdy `breach_cause = OTHER`.
- `notification_delay_reason` — automatycznie aktywowane gdy backend wykryje > 72h od `incident_detected_date`.
- `subjects_notification_reason` — widoczne gdy `subjects_notified = FALSE`.
- `supervisory_notification_date` — widoczne gdy `supervisory_authority_notified = TRUE`.

### Dostępność (WCAG 2.1 AA)
- `<label>` dla każdego pola; `aria-describedby` dla komunikatów błędu.
- Pola wymagane oznaczone wizualnie i przez `required`.
- `<fieldset>` + `<legend>` (lub ARIA `role="group"`) dla każdej sekcji.
- Kontrast min. 4.5:1; focus visible; obsługa klawiaturowa wszystkich kontrolek.
- File upload: opis ograniczeń (typy, rozmiar) widoczny przy polu.

### Rozmiar textarea
| Pole | Wysokość początkowa | Max znaków |
|---|---|---|
| `incident_description` | 8 wierszy | 4000 |
| `risk_justification` | 6 | 2000 |
| `containment_measures` | 6 | 3000 |
| `remediation_measures` | 4 | 3000 |
| `consequences_description` | 4 | 2000 |
| `notification_delay_reason` | 4 | 1000 |

### Inne
- Wizard wielostronicowy (sekcje A–J) z paskiem postępu — redukcja cognitive load.
- Po wysyłce strona potwierdzenia z `report_id` i prawem do uzupełnienia.
- Panel admina pokazuje wyliczoną różnicę `incident_detected_date → report_date` z flagą >72h.
- Side-panel kalkulator ENISA Severity (DPC×EI×CB) jako narzędzie pomocnicze przy `risk_level`.
- "Nieznana" w polach liczbowych musi być wybierana jawnie — pole nie może być puste.

---

## Źródła

- [Art. 33 RODO — GDPR.pl](https://gdpr.pl/baza-wiedzy/akty-prawne/interaktywny-tekst-gdpr/artykul-33-zglaszanie-naruszenia-ochrony-danych-osobowych-organowi-nadzorczemu)
- [Formularz zgłoszenia naruszenia — UODO](https://uodo.gov.pl/pl/492/2278)
- [biznes.gov.pl — zgłoszenie naruszenia](https://www.biznes.gov.pl/pl/portal/ou889)
- [NIST SP 800-61 Rev. 2](https://csrc.nist.gov/pubs/sp/800/61/r2/final)
- [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final)
- [ENISA Severity Methodology](https://www.enisa.europa.eu/publications/dbn-severity)
