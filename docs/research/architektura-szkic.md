# Architektura: System Zgłaszania Naruszeń Bezpieczeństwa Danych

**Projekt zaliczeniowy — AHE Łódź, Temat 16**
Autorzy: Mateusz Pietrusiński (167028) · Arleta Jędrzejczak (166998)
Deadline: 2026-06-24

---

## 1. Stack Techniczny

### 1.1 Wariant główny (rekomendowany)

| Warstwa | Technologia | Uzasadnienie |
|---|---|---|
| Frontend | React 18 + Vite + TypeScript | Deklaracja zespołu; Vite = szybki HMR, małe bundle |
| Formularze | React Hook Form + Zod | Zero re-renderów; Zod daje shared schema z backendem |
| UI library | shadcn/ui + Tailwind CSS | Copy-paste components, pełna kontrola, brak vendor lock-in |
| Backend | FastAPI (Python 3.12) | Async-native, type hints + auto OpenAPI docs, Pydantic v2 |
| ORM | SQLAlchemy 2.x (async, mapped) | Type-safe queries, migracje przez Alembic |
| Baza danych | PostgreSQL 16 (Docker) | Production-shaped; UUID PKs, row-level security ready |
| Auth | JWT (access + refresh) + bcrypt | Stateless; bcrypt dla haseł adminów; zgłaszający bez konta |
| Pliki | Lokalny volume Docker | Interface `StoragePort` umożliwia swap na S3 |
| Audit log | Tabela `audit_events` | Niezmienialny log w tej samej transakcji co operacja |
| Rate limiting | slowapi (FastAPI middleware) | OWASP: zapobiega floodingowi formularza publicznego |
| Konteneryzacja | docker-compose (3 usługi) | Jeden `docker compose up` dla recenzującego |

### 1.2 Uzasadnienie FastAPI

1. Auto-generuje OpenAPI `/docs` bez dodatkowego kodu — recenzent widzi API od razu.
2. Pydantic v2 jako warstwa walidacji: ten sam model jest request schema, response schema i dokumentacją.
3. `async def` + `asyncpg` daje realne korzyści przy I/O.
4. Dependency Injection (`Depends(...)`) ułatwia testowanie bez monkey-patching.

Flask wymaga dokładania marshmallow + flasgger. Django zbyt ciężki — wbudowany admin i tak zostanie zastąpiony przez React.

### 1.3 PostgreSQL vs SQLite

SQLite nie obsługuje concurrent writes ani natywnego UUID. PostgreSQL w Docker działa identycznie lokalnie i na serwerze. Recenzent uruchamia jeden `docker compose up`.

---

## 2. Diagram architektury

```
┌──────────────────────────────────────────────────────────┐
│                    PRZEGLĄDARKA                          │
│                                                          │
│  ┌─────────────────────┐  ┌─────────────────────────┐   │
│  │  PUBLIC FORM SPA    │  │    ADMIN PANEL SPA      │   │
│  │  React 18 + Vite    │  │    React 18 + Vite      │   │
│  │  /report (public)   │  │    /admin/* (protected) │   │
│  └──────────┬──────────┘  └──────────┬──────────────┘   │
└─────────────┼────────────────────────┼──────────────────┘
              │ HTTPS / REST JSON       │ HTTPS + JWT Bearer
              ▼                        ▼
┌──────────────────────────────────────────────────────────┐
│                   FastAPI (Python 3.12)                  │
│                                                          │
│  POST /api/incidents          ← publiczny, rate-limited  │
│  GET  /api/incidents          ← admin only (JWT)         │
│  GET  /api/incidents/{id}     ← admin only               │
│  PATCH /api/incidents/{id}    ← admin only               │
│  GET  /api/incidents/{id}/audit ← admin only             │
│  GET  /api/incidents/export.csv ← admin only             │
│  POST /api/incidents/{id}/attachments ← admin only       │
│  POST /api/auth/login         ← publiczny                │
│  POST /api/auth/refresh       ← publiczny                │
│                                                          │
│  ┌─────────────┐  ┌────────────┐  ┌──────────────────┐  │
│  │  Pydantic   │  │  SQLAlch.  │  │  StoragePort     │  │
│  │  Schemas    │  │  2.x async │  │  (LocalStorage)  │  │
│  └─────────────┘  └─────┬──────┘  └──────┬───────────┘  │
└────────────────────────┬┼───────────────┬┼──────────────┘
                         ││               ││
               ┌─────────▼▼──────┐  ┌────▼▼────────────┐
               │  PostgreSQL 16  │  │  /data/attachments│
               │  (Docker vol.)  │  │  (Docker volume)  │
               └─────────────────┘  └───────────────────┘
```

**Przepływ zgłoszenia publicznego:**
- Użytkownik wypełnia formularz → `POST /api/incidents` (+ pliki)
- Backend: INSERT incident + INSERT audit_event + save attachment (jedna transakcja)
- Odpowiedź: `201 { public_id: "AHE-2026-001" }` — bez wewnętrznego UUID

**Przepływ logowania admina:**
- `POST /api/auth/login` → bcrypt.verify → INSERT audit_event → `{ access_token, refresh_token }`
- Access token: memory; refresh token: httpOnly cookie (SameSite=Strict)

---

## 3. Model danych — ERD i DDL (skrót)

### 3.1 Encje i relacje

```
incident (1) ──── (N) incident_data_category (N) ──── (1) data_category
incident (1) ──── (N) affected_entity
incident (1) ──── (N) attachment
incident (1) ──── (N) audit_event
user     (1) ──── (N) audit_event  [actor_id]
user     (1) ──── (N) incident     [assigned_to]
user     (1) ──── (N) attachment   [uploaded_by]
```

### 3.2 DDL PostgreSQL — skrót

```sql
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TYPE incident_status AS ENUM (
    'new', 'under_review', 'escalated', 'closed', 'false_positive'
);

CREATE TYPE breach_category AS ENUM (
    'confidentiality', 'integrity', 'availability', 'combined'
);

CREATE TABLE "user" (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,          -- bcrypt cost >= 12
    role          TEXT NOT NULL DEFAULT 'admin',
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at TIMESTAMPTZ
);

CREATE TABLE incident (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    public_id        TEXT NOT NULL UNIQUE,   -- AHE-YYYY-NNN
    status           incident_status NOT NULL DEFAULT 'new',
    category         breach_category NOT NULL,
    description      TEXT NOT NULL,
    occurred_at      TIMESTAMPTZ,
    discovered_at    TIMESTAMPTZ,
    is_anonymous     BOOLEAN NOT NULL DEFAULT FALSE,
    reporter_name    TEXT,                   -- NULL gdy anonimowe
    reporter_email   TEXT,
    reporter_ip      INET NOT NULL,          -- anonimizacja po 72h
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    assigned_to      UUID REFERENCES "user"(id) ON DELETE SET NULL
);

CREATE TABLE data_category (
    id   SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE incident_data_category (
    incident_id      UUID NOT NULL REFERENCES incident(id) ON DELETE CASCADE,
    data_category_id INT  NOT NULL REFERENCES data_category(id),
    PRIMARY KEY (incident_id, data_category_id)
);

CREATE TABLE affected_entity (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id       UUID NOT NULL REFERENCES incident(id) ON DELETE CASCADE,
    entity_type       TEXT NOT NULL,
    person_categories TEXT[],
    estimated_count   INT
);

CREATE TABLE attachment (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id       UUID NOT NULL REFERENCES incident(id) ON DELETE CASCADE,
    filename_original TEXT NOT NULL,
    filename_stored   TEXT NOT NULL UNIQUE,  -- UUID, no path traversal
    mime_type         TEXT NOT NULL,
    size_bytes        BIGINT NOT NULL,
    uploaded_by       UUID REFERENCES "user"(id) ON DELETE SET NULL,
    uploaded_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_event (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID REFERENCES incident(id) ON DELETE SET NULL,
    actor_id    UUID REFERENCES "user"(id) ON DELETE SET NULL,
    actor_ip    INET,
    event_type  TEXT NOT NULL,  -- 'INCIDENT_CREATED', 'STATUS_CHANGED'...
    payload     JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_incident_status     ON incident(status);
CREATE INDEX idx_incident_created_at ON incident(created_at DESC);
CREATE INDEX idx_audit_incident_id   ON audit_event(incident_id);
CREATE INDEX idx_audit_created_at    ON audit_event(created_at DESC);
```

---

## 4. Zagrożenia OWASP — aktywne zabezpieczenia

| Zagrożenie | Zastosowane zabezpieczenie |
|---|---|
| A01 Broken Access Control / IDOR | JWT Bearer na każdym admin endpoint; UUID jako wewnętrzny ID; `public_id` w UI publicznym |
| A02 Cryptographic Failures | bcrypt (cost 12+) dla haseł; JWT HS256/RS256 z sekretem ≥256 bit; HTTPS wymuszony |
| A03 SQL Injection | SQLAlchemy ORM z parametryzowanymi queries — zero raw SQL |
| A04 Insecure Design | Form publiczny nie zwraca wewnętrznego id; każda zmiana w audit logu |
| A05 Security Misconfiguration | CORS whitelist; headers `X-Content-Type-Options`, `X-Frame-Options`, `HSTS`, `CSP` |
| A06 Vulnerable Components | `uv lock` + Dependabot; wersje pinowane |
| A07 Broken Auth | JWT 15 min; refresh w httpOnly SameSite=Strict; slowapi 5 req/min na `/auth/login` |
| A08 Software/Data Integrity | Alembic migracje; brak auto-apply przy starcie |
| A09 Security Logging | Każda operacja w `audit_event`; tabela read-only przez API |
| A10 SSRF | Brak external HTTP wywołań od user inputu; upload = lokalny zapis |
| XSS | React DOM escaping; zakaz `dangerouslySetInnerHTML`; CSP `script-src 'self'` |
| CSRF | JWT Bearer w nagłówku; SameSite=Strict na refresh cookie |
| Mass Assignment | Pydantic `extra='forbid'` |
| File Upload | python-magic MIME validation; limit 10 MB; UUID filename; zapis poza webroot |
| DoS / Flooding | slowapi: 10 req/min na `POST /incidents`, 5 req/min na login |

---

## 5. Plan tygodniowy

### Tydzień 1 (2026-05-11 — 2026-05-17) — Fundament

**Mateusz (Backend):** `uv init`, `docker-compose.yml`, Alembic, SQLAlchemy async engine, DDL `incident` / `user` / `audit_event` / `attachment`, FastAPI skeleton + health + CORS.

**Arleta (Frontend):** `npm create vite@latest` (React + TS), React Router (`/report`, `/admin/*`, `/admin/login`), Tailwind + shadcn/ui setup, szkielet formularza publicznego.

### Tydzień 2 (2026-05-18 — 2026-05-24) — Core API + Auth

**Mateusz:** `POST /api/incidents` z walidacją Pydantic + audit_event; `POST /api/auth/login` + bcrypt + JWT; rate limiting + security headers; testy jednostkowe.

**Arleta:** integracja formularza z API; React Hook Form + Zod; strona logowania; JWT storage (memory + httpOnly cookie).

### Tydzień 3 (2026-05-25 — 2026-05-31) — Panel admina

**Mateusz:** `GET /api/incidents` (filtry, sort, pagination); `PATCH`; `GET /audit`; dependency `require_admin`.

**Arleta:** lista zgłoszeń z filtrami; widok szczegółów + oś czasu audit logu; protected routes.

### Tydzień 4 (2026-06-01 — 2026-06-07) — Załączniki + eksport

**Mateusz:** upload (MIME validation + UUID rename); export CSV; export PDF (WeasyPrint); anonimizacja IP po 72h.

**Arleta:** komponent upload (drag&drop); przyciski eksportu; toasts, loading states, error boundaries.

### Tydzień 5 (2026-06-08 — 2026-06-14) — Bezpieczeństwo + RODO

**Mateusz:** testy pen (IDOR, SQLi, auth bypass); weryfikacja headers; klauzula RODO; anonimizacja IP.

**Arleta:** klauzula RODO modal; komunikaty błędów bez szczegółów technicznych; accessibility (WCAG 2.1 AA); responsywność mobile.

### Tydzień 6 (2026-06-15 — 2026-06-24) — Finalizacja + demo

**Mateusz:** seed script (5 zgłoszeń, 1 admin), `README.md` z instrukcją `docker compose up`, dokumentacja API.

**Arleta:** szlif UI, scenariusze demo, screenshoty do PDF.

---

## 6. Scenariusze demo

**Scenariusz 1 — Zgłoszenie publiczne (happy path):** otwarcie `/report` bez logowania, formularz, anonimowo, załącznik, otrzymanie `AHE-2026-001`. Pokazuje: dostęp publiczny, public_id, brak wycieku.

**Scenariusz 2 — Logowanie i zarządzanie:** admin loguje się, widzi listę z filtrami, otwiera zgłoszenie, zmienia status, sprawdza audit log z wpisami `INCIDENT_CREATED`, `STATUS_CHANGED`, wylogowuje. Pokazuje: JWT auth, audit log, lifecycle tokena.

**Scenariusz 3 — Próba IDOR:** atak — `GET /incidents/{uuid}` bez/ze złym/wygasłym tokenem → `401`. API nie zdradza istnienia. Pokazuje: zero info leakage.

**Scenariusz 4 — Rate limiting:** 15 żądań w minutę → od 11. `429 Too Many Requests` z `Retry-After`. Frontend: "Zbyt wiele zgłoszeń. Spróbuj za chwilę." Pokazuje: ochrona DoS.

**Scenariusz 5 — Eksport i RODO compliance:** export CSV — `reporter_ip = [ANONYMIZED]` dla zgłoszeń >72h; w audit logu wpis `EXPORT_CSV` z ID admina. Pokazuje: RODO compliance, audit trail.

---

## Appendix — Struktura projektu

```
projekt-naruszenia/
├── docker-compose.yml
├── backend/
│   ├── pyproject.toml
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py              # FastAPI app factory
│   │   ├── config.py            # Pydantic Settings
│   │   ├── database.py          # async engine + session
│   │   ├── models/              # SQLAlchemy mapped classes
│   │   ├── schemas/             # Pydantic request/response
│   │   ├── routers/
│   │   │   ├── incidents.py
│   │   │   ├── auth.py
│   │   │   └── attachments.py
│   │   ├── services/
│   │   │   ├── incident_service.py
│   │   │   ├── auth_service.py
│   │   │   └── storage_service.py  # StoragePort Protocol
│   │   ├── middleware/
│   │   │   └── security_headers.py
│   │   └── dependencies.py      # require_admin, get_db
│   └── tests/
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── router.tsx
│   │   ├── pages/
│   │   │   ├── ReportPage.tsx
│   │   │   ├── LoginPage.tsx
│   │   │   └── admin/
│   │   │       ├── DashboardPage.tsx
│   │   │       ├── IncidentListPage.tsx
│   │   │       └── IncidentDetailPage.tsx
│   │   ├── components/
│   │   │   ├── IncidentForm.tsx
│   │   │   ├── AuditTimeline.tsx
│   │   │   └── AttachmentUpload.tsx
│   │   ├── api/             # typed fetch wrappers
│   │   ├── hooks/           # useAuth, useIncidents
│   │   └── schemas/         # Zod schemas
└── seed/
    └── seed_data.py
```
