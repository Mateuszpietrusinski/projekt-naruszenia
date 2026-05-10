# Projekt zaliczeniowy: System zgłaszania naruszeń bezpieczeństwa danych

**Kurs:** ZDW: Ochrona danych / Bezpieczeństwo danych — Projekt (AHE Łódź, course id 91229)
**Temat / Grupa:** Temat 16 / Grupa 11
**Zespół:** Mateusz Pietrusiński (167028) + Arleta Jędrzejczak (166998)
**Stack zadeklarowany:** React + Python (FastAPI)
**Deadline:** 2026-06-24 21:59 (cutoff 2026-06-26 21:56)
**Plik wynikowy:** `Pietrusinski_GR11_Temat16.zip`

## Zawartość katalogu

| Plik | Cel | Skąd dane |
|---|---|---|
| `research_regulacje.md` | Analiza wymagań prawnych — RODO art. 4/33/34/83, UODO ZSI, EDPB 9/2022, sankcje | Sekcja "Wprowadzenie" + "Analiza" w `Projekt.pdf` |
| `schema_formularza.md` | Pełny schemat 50+ pól (10 sekcji A-J), enumy, mapowanie na art. 33 ust. 3, notatki UX/WCAG | Sekcja "Rozwiązania" + załącznik do dokumentacji |
| `research_benchmarks.md` | Porównanie 12 systemów (UODO/ICO/CNIL/OneTrust/Archer/DFIR-IRIS/Jotform...) + tabela + nisza projektu | Sekcja "Analiza" — uzasadnienie wyboru funkcjonalności |
| `architektura.md` | Stack (FastAPI + React + Postgres + Docker), ERD, DDL, OWASP coverage, plan 6 tygodni, scenariusze demo | Sekcja "Rozwiązania" + "Testy" |
| (pobrane) `data/attachments/91229/formatka projektu.doc` | Wzór formatki do wypełnienia (oddawana w ZIP) | Etap 4 zaliczenia |

## Wymagania do oddania (z assignment'u Moodle)

ZIP `Pietrusinski_GR11_Temat16.zip` zawierający:
1. **`Projekt.pdf`** — minimum 8 stron, sekcje: wprowadzenie · analiza · rozwiązania · testy · wnioski · bibliografia
2. **Załączniki** — wzory dokumentów, logi testów, zrzuty ekranu, konfiguracje techniczne
3. **Wypełniona formatka projektu** (z `formatka projektu.doc`)
4. **`Prezentacja_wyników.pptx`**

## Sekcje formatki do wypełnienia

- Szczegółowy opis grupy docelowej
- Główne cele projektu (≥3)
- Forma wdrożenia (web app + GitHub repo + dokumentacja)
- Plan działania (6 tygodni — szczegóły w `architektura.md` §5)
- Materiały/narzędzia (Python 3.12, Node 20, Docker, PostgreSQL — szczegóły w `architektura.md` §1)
- Mocne strony (PL, UODO-specific, prosty UX, art. 33(5), eksport szkicu — szczegóły w `research_benchmarks.md` "Nisza")
- Słabe strony / zagrożenia (mały zespół, brak prod deploy, ograniczenia UI)
- Podział pracy (Mateusz: backend; Arleta: frontend — szczegóły w `architektura.md` §5)

## Bibliografia kursowa (z labela "Literatura przedmiotowa")

- Liderman K., *Analiza ryzyka i ochrona informacji w systemach komputerowych*, PWN, Warszawa 2009
- Pipkin D.L., *Bezpieczeństwo informacji. Ochrona globalnego przedsiębiorstwa*, WNT
- *Kryptografia w praktyce*, Helion 2004
- Cheswick W.R., *Firewalle i bezpieczeństwo w sieci*, Helion 2003

## Linki

- Forum dyskusja zespołu: AHE Moodle, kurs 91229, Etap 1, dyskusja id 862989
- Assignment id (do submitu przez `studia` CLI): 125654
- Course id: 91229
