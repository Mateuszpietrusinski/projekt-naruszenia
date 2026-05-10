# Analiza wymagań regulacyjnych — System zgłaszania naruszeń bezpieczeństwa danych

Opracowanie: Mateusz Pietrusiński (167028), AHE Łódź. Stan prawny: maj 2026.

---

## 1. Definicja naruszenia ochrony danych (art. 4 pkt 12 RODO)

Naruszenie ochrony danych osobowych to naruszenie bezpieczeństwa prowadzące do przypadkowego lub niezgodnego z prawem **zniszczenia, utraty, zmiany, nieuprawnionego ujawnienia lub dostępu** do danych osobowych przesyłanych, przechowywanych lub w inny sposób przetwarzanych.

Trzy kategorie naruszeń:
- **Poufności** — nieuprawniony dostęp lub ujawnienie (np. wysłanie danych do błędnego odbiorcy, włam do bazy danych)
- **Integralności** — nieuprawniona zmiana lub modyfikacja danych (np. omyłkowa edycja rekordów)
- **Dostępności** — utrata dostępu do danych (np. atak ransomware, awaria serwera bez kopii zapasowej)

Naruszenie może dotyczyć jednej lub kilku kategorii jednocześnie.

---

## 2. Art. 33 RODO — Zgłoszenie naruszenia organowi nadzorczemu

**Kto zgłasza:** Administrator danych osobowych (nie podmiot przetwarzający — ten raportuje do administratora).

**Termin:** Bez zbędnej zwłoki, możliwie w ciągu **72 godzin** od stwierdzenia naruszenia. Zgłoszenie po 72h wymaga dołączenia uzasadnienia opóźnienia. Możliwe zgłoszenie etapowe (wstępne + uzupełniające).

**Kiedy NIE trzeba zgłosić:** Jeśli naruszenie jest **mało prawdopodobne, by skutkowało ryzykiem** dla praw lub wolności osób fizycznych (np. zaszyfrowane dane, do których klucz posiada tylko administrator, skradziony szyfrowany nośnik bez klucza deszyfrującego).

**Obowiązkowe elementy zgłoszenia (art. 33 ust. 3):**
- lit. a) — opis charakteru naruszenia: kategorie i przybliżona liczba poszkodowanych osób oraz kategorii i przybliżona liczba rekordów danych
- lit. b) — dane kontaktowe IOD lub innego punktu kontaktowego
- lit. c) — opis możliwych konsekwencji naruszenia
- lit. d) — opis środków zastosowanych lub proponowanych w celu zaradzenia naruszeniu i zminimalizowania jego negatywnych skutków

---

## 3. Art. 34 RODO — Zawiadomienie osoby, której dane dotyczą

**Próg aktywacji:** Naruszenie może powodować **wysokie ryzyko** naruszenia praw lub wolności osób fizycznych (próg wyższy niż przy art. 33 — ryzyko zwykłe). Zawiadomienie następuje bez zbędnej zwłoki.

**Obowiązkowe elementy zawiadomienia** (zgodnie z odesłaniem do art. 33 ust. 3 lit. b–d):
- jasny i prosty opis charakteru naruszenia
- dane kontaktowe IOD lub punktu kontaktowego
- opis możliwych konsekwencji
- opis środków zastosowanych lub proponowanych przez administratora

**Wyjątki od obowiązku zawiadomienia osoby (art. 34 ust. 3):**
- administrator wdrożył odpowiednie środki techniczne (np. szyfrowanie), które czynią dane nieczytelnymi
- administrator podjął kolejne działania eliminujące prawdopodobieństwo wysokiego ryzyka
- wymagałoby to niewspółmiernie dużego wysiłku — wtedy stosuje się publiczny komunikat

---

## 4. Art. 33 ust. 5 RODO — Wewnętrzny rejestr naruszeń

Administrator **dokumentuje wszystkie naruszenia** — również te, które nie zostały zgłoszone do UODO (bo nie powodowały ryzyka). RODO nie wymaga konkretnej formy rejestru, ale musi umożliwiać weryfikację przez organ nadzorczy.

**Minimalna zawartość rejestru naruszeń:**
- okoliczności naruszenia (data, godzina, miejsce, przyczyna)
- skutki naruszenia i kategorie danych
- kategorie i liczba osób poszkodowanych
- podjęte działania zaradcze i naprawcze
- podstawa decyzji o (nie)zgłoszeniu do UODO i (nie)zawiadomieniu osób
- ewentualne zgłoszenie do UODO i jego numer referencyjny

---

## 5. Portal UODO — formularz ZSI (biznes.gov.pl)

Zgłoszeń do Prezesa UODO dokonuje się **wyłącznie elektronicznie** przez e-usługę na platformie **biznes.gov.pl** (wymagany podpis kwalifikowany lub profil zaufany). Formularz obejmuje:

- Pole 1.A — typ zgłoszenia: **kompletne** (pełne informacje) lub **wstępne** (gdy grozi przekroczenie 72h)
- Dane administratora i IOD
- Opis charakteru naruszenia (art. 33 ust. 3 lit. a)
- Konsekwencje naruszenia (lit. c)
- Środki zastosowane i planowane (lit. d)

**Implikacja projektowa:** Projektowana aplikacja to system **wewnętrzny organizacji** (rejestr przed-UODO) — służy do zebrania danych i udokumentowania incydentu wewnątrz firmy, zanim administrator dokona formalnego zgłoszenia przez portal UODO. To nie jest klon portalu UODO — to narzędzie przygotowawcze i rejestr wewnętrzny z art. 33 ust. 5.

---

## 6. Wytyczne EROD/EDPB Guidelines 9/2022

EDPB zastąpił wytyczne WP250 dokumentem **Guidelines 9/2022** (wersja 2.0, kwiecień 2023). Kluczowe aspekty:

- Klasyfikacja naruszenia według **poziomu ryzyka**: brak ryzyka / ryzyko (art. 33) / wysokie ryzyko (art. 33 + 34)
- Czynniki scoringu ryzyka: rodzaj i wrażliwość danych, łatwość identyfikacji osób, liczba poszkodowanych, poważność konsekwencji
- Przykładowe scenariusze naruszenia z kwalifikacją: phishing, ransomware, zgubiony laptop, omyłkowe ujawnienie e-mailowe
- Naruszenie przy zaszyfrowanych danych (administrator posiada sprawny klucz) — zazwyczaj nie wymaga zgłoszenia

---

## 7. Art. 83 RODO — Sankcje (uzasadnienie znaczenia projektu)

Niezgłoszenie naruszenia organowi nadzorczemu (naruszenie art. 33) lub niezawiadomienie osób (art. 34) podlega karze z art. 83 ust. 4:

- **Do 10 000 000 EUR** lub 2% całkowitego rocznego światowego obrotu (wartość wyższa)

Naruszenie zasad ogólnych przetwarzania (art. 5, 6, 9 RODO) kwalifikuje się do wyższego progu:

- **Do 20 000 000 EUR** lub 4% całkowitego rocznego obrotu

W Polsce w 2024 r. UODO nałożył kilka kar sięgających setek tysięcy złotych wobec administratorów, którzy nie dochowali obowiązku zgłoszeń. Kary są skuteczne, proporcjonalne i odstraszające (zasada trifecta z art. 83 ust. 1).

---

## Kluczowe źródła (oficjalne)

- [RODO — pełny tekst (EUR-Lex)](https://eur-lex.europa.eu/legal-content/PL/TXT/?uri=CELEX%3A32016R0679) — art. 4 pkt 12, art. 33, art. 34, art. 83
- [UODO — Zgłaszanie naruszeń](https://uodo.gov.pl/pl/525) — procedura, terminy, FAQ
- [UODO — e-usługa na biznes.gov.pl](https://www.biznes.gov.pl/pl/portal/ou889) — formularz zgłoszenia naruszenia
- [UODO — formularz PDF wzór](https://uodo.gov.pl/pl/file/3908) — struktura pól formularza
- [EDPB Guidelines 9/2022 v2.0 (PDF EN)](https://www.edpb.europa.eu/system/files/2023-04/edpb_guidelines_202209_personal_data_breach_notification_v2.0_en.pdf) — klasyfikacja i scoring
- [EDPB — strona wytycznych 9/2022](https://www.edpb.europa.eu/our-work-tools/documents/public-consultations/2022/guidelines-92022-personal-data-breach_en)
- [GDPR.pl — art. 33 tekst interaktywny](https://gdpr.pl/baza-wiedzy/akty-prawne/interaktywny-tekst-gdpr/artykul-33-zglaszanie-naruszenia-ochrony-danych-osobowych-organowi-nadzorczemu)
- [GDPR.pl — art. 34 tekst interaktywny](https://gdpr.pl/baza-wiedzy/akty-prawne/interaktywny-tekst-gdpr/artykul-34-zawiadamianie-osoby-ktorej-dane-dotycza-o-naruszeniu-ochrony-danych-osobowych)
- [GDPR.pl — art. 83 tekst interaktywny](https://gdpr.pl/baza-wiedzy/akty-prawne/interaktywny-tekst-gdpr/artykul-83-ogolne-warunki-nakladania-administracyjnych-kar-pienieznych)
