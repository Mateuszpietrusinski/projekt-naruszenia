# Benchmark systemów zgłaszania naruszeń bezpieczeństwa danych

**Projekt zaliczeniowy AHE Łódź — Temat 16**
Autor: Mateusz Pietrusiński
Data: maj 2026

---

## 1. UODO / ZSI — polski portal oficjalny

**URL:** https://uodo.gov.pl/pl/492/2278 | https://www.biznes.gov.pl/pl/portal/ou889

**Przeznaczenie:** Wyłącznie dla administratorów danych (art. 33 RODO). Osoby fizyczne nie zgłaszają naruszeń tą drogą — składają skargi przez odrębny formularz.

**Flow zgłoszenia:**

Krok 1 — Wybór trybu w polu 1.A:
- "kompletne/jednorazowe" — kiedy administrator ma pełny obraz zdarzenia
- "wstępne" — kiedy grozi przekroczenie 72h, a dochodzenie trwa
- "uzupełniające/korygujące" — dosłanie brakujących danych

Krok 2 — Uwierzytelnienie: wymagany podpis kwalifikowany lub Profil Zaufany. Brak możliwości anonimowego zgłoszenia.

Krok 3 — Wypełnienie formularza:
- **Sekcja 1 — Dane administratora:** nazwa, NIP/REGON, adres, dane kontaktowe (osoba merytoryczna, nie sekretariat), opcjonalnie IOD
- **Sekcja 2 — Charakter naruszenia:** opis narracyjny, jak doszło, kiedy wykryto, jakie systemy
- **Sekcja 3 — Kategorie i liczba osób/rekordów:** kategorie osób (klienci, pracownicy, pacjenci), liczba osób, kategorie danych (identyfikacyjne, finansowe, zdrowotne, art. 9), liczba rekordów
- **Sekcja 4 — Ocena ryzyka:** poziom (niskie/średnie/wysokie), czy osoby powiadomione (art. 34), uzasadnienie
- **Sekcja 5 — Działania naprawcze:** opis kroków podjętych i planowanych

**Kanały:** biznes.gov.pl, ePUAP, pismo ogólne, poczta tradycyjna.

**API:** Brak publicznego API. Brak integracji systemowej.

**Audit log:** Po stronie UODO — niewidoczny dla zgłaszającego. Brak potwierdzenia statusu w portalu.

**Słabości:** Brak podglądu statusu po wysłaniu, nie można zapisać szkicu, wymaga uwierzytelnienia, brak triage/scoring ryzyka.

---

## 2. ICO — Information Commissioner's Office (UK)

**URL:** https://ico.org.uk/for-organisations/report-a-breach/personal-data-breach/

**Unikalna cecha — Self-Assessment Tool:** Przed właściwym formularzem, ICO oferuje narzędzie decyzyjne (drzewo pytań):

1. Czy doszło do naruszenia poufności / integralności / dostępności?
2. Jakie dane osobowe objęte?
3. Ile osób?
4. Jakie potencjalne szkody?
5. **Wynik:** "prawdopodobnie musisz zgłosić" / "prawdopodobnie nie musisz" — z uzasadnieniem.

**Struktura formularza:**
- Czas wypełniania: ~30 minut
- **Brak możliwości zapisu** — dane przepadają po zamknięciu
- Sekcja A: organizacja i punkt kontaktowy
- Sekcja B: charakter naruszenia (opis, daty, jak wykryto)
- Sekcja C: kategorie danych i osób
- Sekcja D: przyczyna (atak, błąd konfiguracji, błąd ludzki, utrata urządzenia)
- Sekcja E: konsekwencje (lista checkboxów)
- Sekcja F: środki podjęte

**API / integracja:** Brak.

**Audit log:** Brak widoczności statusu po wysłaniu.

**Mocna strona:** Self-assessment tool jako pre-screening — wzorzec godny replikacji.

---

## 3. CNIL (Francja)

**URL:** https://www.cnil.fr/fr/services-en-ligne/notifier-une-violation-de-donnees-personnelles

**Unikalna cecha — możliwość zapisu:** W odróżnieniu od ICO, CNIL pozwala zapisać formularz i wrócić później. Wspiera model "wstępne + uzupełniające".

**Sekcje:**
- Sekcja 1 — typ zgłoszenia
- Sekcja 2 — dane administratora i IOD
- Sekcja 3 — opis naruszenia (rodzaj, okoliczności, daty)
- Sekcja 4 — kategorie i liczba danych
- Sekcja 5 — ocena ryzyka i konsekwencje
- Sekcja 6 — środki podjęte i planowane

**Triage online:** Brak formalnego scoringu — CNIL publikuje wytyczne (arkusz ODT), ocena spoczywa na administratorze.

**Publiczny dataset:** CNIL publikuje zanonimizowane dane zbiorcze na data.gouv.fr — wyróżnik na tle UODO/ICO.

**API:** Brak publicznego API.

---

## 4. EDPB — portal "Notify a Data Breach"

**URL:** https://www.edpb.europa.eu/notify-data-breach_en

**Charakter:** Nie posiada własnego formularza — pełni rolę katalogu przekierowań do krajowych DPA. Dla każdego państwa EU podaje metodę zgłoszenia, język, link do krajowego systemu.

**Wniosek:** EDPB to metaportal. Wzorzec art. 33 ust. 3 RODO jest bazowym standardem dla pozostałych systemów.

---

## 5. Komercyjne narzędzia GRC

### 5a. OneTrust Incident Manager

**Model intake — trzy tryby:**
1. Portal samoobsługowy pracownika
2. Integracja SIEM/ITSM (Jira, ServiceNow)
3. Bezpośredni wpis administratora

**Role:** Reporter / Privacy Manager (IOD) / IT-Security / Legal / Manager zatwierdzający.

**Kluczowa cecha — Databreachpedia:** Baza ponad 100 jurysdykcji. Automatycznie określa: czy zgłosić, w jakim terminie, w jakim języku, jakim szablonem. Generuje pre-wypełnione powiadomienie.

**Audit log:** Pełny z timestampami.

**Eksport:** PDF, CSV, REST API.

**Słabości:** Cena enterprise (~$50k+/rok), closed-source, overkill dla SMB.

### 5b. Vanta / Drata

Compliance automation (SOC 2, ISO 27001, GDPR). Moduł incident response = zarządzanie politykami i dowodami do audytu, nie dedykowany formularz do organu nadzorczego.

### 5c. RSA Archer Cyber Incident & Breach Response

GRC enterprise. Workflow: detekcja → analiza → containment → eradykacja → recovery → post-incident.

**Eskalacja:** Incydent → naruszenie danych → aktywacja ścieżki GDPR z prebuilt zadaniami (72h, 30 dni).

**Słabości:** Wysoki koszt, złożoność konfiguracji, architektura z lat 2010-tych.

---

## 6. Open-source

### 6a. DFIR-IRIS

Kolaboratywna platforma do obsługi incydentów cyberbezpieczeństwa. Open-source, samohosted.

**Pola:** tytuł, opis, severity (P1-P4), TLP, MITRE ATT&CK, evidence chain, timeline, tasks.

**Brak modułu RODO ani roli IOD.** Wymaga adaptacji custom modulami.

**Inspirujący wzorzec:** model "sprawy" z timeline i evidence chain.

### 6b. TheHive

Od końca 2022 r. licencja zmieniona — pełna wersja komercyjna. Community mocno okrojona.

### 6c. Security Onion

NSM/SIEM, brak modułu RODO.

---

## 7. Pragmatyczne podejścia — Google Forms / Jotform

**Google Forms:** popularne, bezpłatne. **Problem RODO:** dane w infrastrukturze Google (USA), brak granularnych ustawień retencji. Stosowane jako wewnętrzny kanał, nie oficjalny.

**Jotform — GDPR Breach Reporting Template** (https://www.jotform.com/form-templates/gdpr-breach-reporting-form): gotowy szablon z polami: opis, data, kategorie, liczba, sekcje Reviewer/Approver, file upload. Przechowywanie w EU opcjonalne. **Nie generuje powiadomień do UODO/ICO.**

**Microsoft Forms + Power Automate:** popularny w środowiskach M365.

---

## Tabela porównawcza

| System | Typ | Pól | Role | Audit log | Eksport | API | Mocne strony | Słabe strony |
|---|---|---|---|---|---|---|---|---|
| UODO/ZSI | Regulatoryjny PL | ~20 | Administrator | Brak | PDF | ✗ | Oficjalny, prawnie wiążący | Brak API/zapisu/statusu, wymaga e-podpisu |
| ICO Breach Report | Regulatoryjny UK | ~25 | Administrator | Brak | ✗ | ✗ | Self-assessment pre-screening | Brak zapisu, ~30 min jednym ciągiem |
| CNIL Notification | Regulatoryjny FR | ~22 | Administrator | Brak | ✗ | ✗ | Możliwość zapisu, dataset publiczny | Język FR, brak auto-scoringu |
| EDPB Notify Portal | Meta-portal EU | n/d | — | n/d | n/d | ✗ | Katalog DPA EU | Tylko przekierowanie |
| OneTrust IM | GRC komercyjny | ~30+ | Reporter, IOD, IT-Sec, Legal, Mgr | Pełny | PDF/CSV/API | ✓ REST | Databreachpedia, auto-notyfikacja | Koszt, closed-source |
| Vanta / Drata | GRC komercyjny | ~15 | Owner, Approver | ✓ | ✓ | ✓ | Compliance automation | Brak flow do DPA |
| RSA Archer CIBR | GRC enterprise | ~40+ | 5 ról | Pełny | PDF/CSV | ✓ | Eskalacja incident→breach | Koszt, stara arch. |
| DFIR-IRIS | Open-source | ~20 | Case Mgr, Analyst | Pełny | JSON/CSV | ✓ | Workflow, timeline, evidence | Brak modułu RODO/IOD |
| TheHive | OSS (CE okrojony) | ~15 | SOC Analyst | Ogr. | Ogr. | Ogr. | Znany w SOC | Zmiana licencji 2022 |
| Jotform GDPR Template | SaaS formularz | ~12 | Reporter, Reviewer, Approver | Brak/płatne | CSV/PDF | Webhook | Gotowy szablon, zero-dev | Nie wysyła do organu, RODO concerns |
| Google Forms | Ogólne | dowolne | Brak | Brak | CSV | ✗ | Zero kosztów | Niezgodność RODO |

---

## Wnioski dla projektu

### Trzy najlepsze inspiracje

**1. ICO Self-Assessment Tool jako pre-screening (triage).**
Zanim user wypełni pełny formularz, system prowadzi go przez kilka pytań decyzyjnych. Komunikuje: "Prawdopodobnie masz obowiązek zgłoszenia do UODO w ciągu 72h" lub "Prawdopodobnie nie masz obowiązku — udokumentuj wewnętrznie." Obniża barierę kognitywną dla małych organizacji bez prawnika RODO.

**2. CNIL: zapis i etapowość zgłoszenia.**
Formularz "sesyjny" — wstępne (Draft) → Submitted Initial → Submitted Final. Odzwierciedla 72h + uzupełniające.

**3. RSA Archer / OneTrust: model ról z eskalacją.**
Trzy role: (a) Pracownik/Zgłaszający, (b) IOD/Administrator, (c) Kierownik. Daje organizacji audit trail i przepływ odpowiedzialności.

### Anti-patterns do uniknięcia

**1. Formularz bez statusu i powiadomień.** UODO/ICO/CNIL grzeszą tym samym — po wysłaniu cisza. Zaimplementuj e-mail potwierdzający + zmiany statusu.

**2. Jeden długi formularz bez sekcji i zapisu.** ICO: 30 minut bez zapisu. Podziel na sekcje z możliwością wyjścia/powrotu.

**3. Brak walidacji semantycznej.** Walidacja syntaktyczna nie wystarcza. Jeśli `liczba_osob > 0 AND kategoria = dane_zdrowotne/dzieci` → automatyczna podpowiedź o art. 34 RODO.

### Nisza projektu studenckiego

**Profil docelowy:** Mała/średnia organizacja polska (NGO, przychodnia, małe przedsiębiorstwo, uczelnia) bez działu IT-security, bez własnego GRC, z wyznaczonym IOD.

**Przewagi:**
1. **Język polski + UODO-specyficzność** — pola zgodne z formularzem UODO, helptext PL.
2. **Prosty UX dla niespecjalistów** — w przeciwieństwie do DFIR-IRIS (SOC) i Archer (korporacyjny GRC).
3. **Model wstępne + uzupełniające w jednym UI** — UODO tego nie wspiera w portalu.
4. **Wewnętrzny rejestr naruszeń (art. 33 ust. 5 RODO)** — żadne badane bezpłatne narzędzie tego nie oferuje.
5. **Eksport "gotowego szkicu" do formularza UODO** — pole-po-polu mapowanie, użytkownik tylko kopiuje.

---

## Źródła

- [UODO — Zgłoszenie naruszenia](https://uodo.gov.pl/pl/492/2278)
- [biznes.gov.pl — formularz](https://www.biznes.gov.pl/pl/portal/ou889)
- [ICO — UK GDPR data breach reporting](https://ico.org.uk/for-organisations/report-a-breach/personal-data-breach/)
- [ICO — Self-assessment](https://ico.org.uk/for-organisations/report-a-breach/personal-data-breach-assessment/)
- [CNIL — Notifier une violation](https://www.cnil.fr/fr/services-en-ligne/notifier-une-violation-de-donnees-personnelles)
- [EDPB — Notify Data Breach](https://www.edpb.europa.eu/notify-data-breach_en)
- [EDPB Guidelines 9/2022](https://www.edpb.europa.eu/our-work-tools/our-documents/guidelines/guidelines-92022-personal-data-breach-notification-under_en)
- [OneTrust — Incident Management](https://www.onetrust.com/products/incident-management/)
- [RSA Archer — CIBR](https://help.archerirm.cloud/610-en/content/solutions/itsecrisk/itsrm_cibr.htm)
- [DFIR-IRIS](https://www.dfir-iris.org/)
- [Jotform — GDPR Breach Reporting Form](https://www.jotform.com/form-templates/gdpr-breach-reporting-form)
- [EDPB — SME Guide: Data Breaches](https://www.edpb.europa.eu/sme-data-protection-guide/data-breaches_en)
