# Fitness App V2

A social fitness tracker. Users record Run, Swim, Ride and Other Workouts, from a .FIT file or by Manual Entry, and share them with their Followers.

## Sources of truth

- `CONTEXT.md` is the domain glossary. Use its terms exactly in models, API fields, tests and UI copy: a single session is a **Workout**, a sport is an **Activity Type**. When a new domain term settles, add it there. The glossary holds definitions only, with no implementation detail.
- The System Requirements Document (SRD) holds every requirement, with IDs such as `FR-WKT-002` and `NFR-SEC-005`. Read the requirements for the area you are changing before you change its behaviour.
- `docs/adr/` records decisions and the reasons for them. Read the relevant ADR before touching auth, storage or anything else one covers. Write a new ADR only for a decision that is hard to reverse, surprising without context, and the result of a real trade-off.
- Open decisions OD-002 (hosting and file storage) and OD-004 (reverse-geocoding) belong to the project owner. Ask before choosing one, and record the choice as an ADR. Resolved: OD-001, OpenStreetMap tiles for the Route map with line-only thumbnails (ADR-0004); OD-003, .FIT files parsed with fitdecode (ADR-0002). ADR-0003 fixes how files are stored while OD-002 stays open.

## Stack and layout

One monorepo:

| Path | What | Tooling |
| --- | --- | --- |
| `backend/` | Django 5.2 LTS + Django REST Framework, Python 3.13 | Poetry, pytest + pytest-django + factory_boy, Ruff, mypy with django-stubs and djangorestframework-stubs, honcho (dev runner) |
| `frontend/` | React + TypeScript single-page app, Node 26 | npm, Vite, Vitest + React Testing Library + MSW, ESLint (typescript-eslint, jsx-a11y) + Prettier |
| `CONTEXT.md`, `docs/adr/` | Glossary and decisions | |

Supporting services: PostgreSQL 18, plus Celery with a Redis 8 broker.

Libraries the stack relies on beyond the framework:

- `argon2-cffi`: Argon2 password hashing, listed first in `PASSWORD_HASHERS` (NFR-SEC-002).
- `django-stubs-ext`: its `monkeypatch()` in settings lets Django's generic classes take type arguments at runtime, e.g. `UserAdmin[User]`. A runtime dependency, not dev-only.
- `openapi-fetch`: the frontend's one HTTP client, `src/api/client.ts`, typed from `schema.d.ts`.
- `fitdecode`: parses .FIT files (ADR-0002). Only `workouts/utils/fit_files.py` imports it.
- `timezonefinder`: finds a FIT Upload's IANA time zone from its GPS start, offline.
- `maplibre-gl`: the Workout page's Route map, over OpenStreetMap tiles (ADR-0004). Lazy-loaded.
- `recharts`: the Workout page's Metric charts. Lazy-loaded.
- `msw`: mocks the API in frontend tests. Add handlers per test with `server.use(...)`; unhandled requests fail the test.

Version pins held back on purpose. Raise each only when the blocker is gone:

- **TypeScript 5.x, not 7:** typescript-eslint and openapi-typescript do not support TypeScript 7 yet.
- **ESLint 9, not 10:** eslint-plugin-jsx-a11y does not support ESLint 10 yet.
- **django-stubs 6.x:** required by the current djangorestframework-stubs; it still covers Django 5.2.

Django apps, each owning one slice of the domain:

| App | Owns |
| --- | --- |
| `accounts` | User, sign-up and sign-in, Email verification, Settings and preferences |
| `social` | Follow, Follow Request, Block, and the Visibility rules |
| `workouts` | Workout, Activity Type, FIT parsing, Route, Metrics, the Feed |
| `interactions` | Like, Comment, Notification |
| `profiles` | Goals, Stats and the Stat Catalog |

## Local development

Everything runs natively, with no Docker. Install PostgreSQL 18 and Redis 8 locally.

Config comes from environment variables, read with django-environ. `.env.example` lists every variable and is committed. The real `.env` is gitignored. Whenever you add a variable, add it to `.env.example` in the same change.

A full dev setup runs four processes:

- Django's dev server
- A Celery worker
- Celery beat, for scheduled cleanup
- The Vite dev server, which proxies `/api` to Django so the browser sees one origin

`scripts/dev.sh` starts all four from `Procfile.dev`. The app is then at http://localhost:5173.

## Rules the whole codebase keeps

- **Access is decided on the server.** Every endpoint that returns a Workout, or anything attached to one (Route, Metrics, Likes, Comments), filters through the access functions in `social`. Those functions combine Visibility, Follow state, Block and Processing Status in one place. The frontend hides controls for convenience only. (NFR-SEC-005, FR-SOC-007)
- **Only Ready Workouts are public.** A Processing or Failed Workout is visible to its owner alone, as a placeholder card in My Workouts. It stays out of the Feed, Calendar, Profile, Goals and Stats, and takes no Likes or Comments. Enforce this in shared querysets, never view by view.
- **Activity Types are data.** Each sport's Metrics, units, color, icon and FIT sport mapping live in its Activity Type definition. Adding a sport means adding a definition, not branching on sport names across the code. (FR-MET-002)
- **SI units in storage.** Store metres, seconds and metres per second. Convert to the viewer's units in the frontend only. (C-006, FR-MET-007)
- **Time zones.** Store instants in UTC, along with each Workout's IANA time zone. Default titles, Calendar placement and every displayed time use the Workout's local zone. (FR-WKT-021, FR-CAL-004, FR-MET-008)
- **Original .FIT files are private.** Store them outside any publicly served path. Serve them only through an authenticated view that checks ownership. (NFR-SEC-006)
- **Session auth.** The SPA uses Django session cookies and CSRF on one origin (ADR-0001). The frontend sends cookies with every request and sends `X-CSRFToken` on unsafe methods.

## Background work (Celery)

Celery runs four kinds of work:

- FIT parsing
- Route thumbnail rendering
- Emails (verification and password reset)
- A daily job that deletes Failed Workouts older than 30 days, along with their files

Everything else, Notifications included, happens inside the request.

Tasks take primary keys, never model instances. They must be idempotent. Enqueue them with `transaction.on_commit`.

The FIT Upload flow:

1. The request rejects files that are over 25 MB or not .FIT files. No Workout is created for these.
2. Otherwise the request stores the file and creates a Workout with Processing Status **Processing**, then enqueues parsing.
3. The parsing task sets the Workout to **Ready**, or to **Failed** with a reason. A duplicate is Failed with a link to the existing Workout. A multisport file is Failed too.
4. The frontend polls the Workout until it leaves Processing.

Re-processing (FR-WKT-007) keeps the Workout Ready and swaps the new data in atomically. If re-processing fails, the old data stays.

## API contract

drf-spectacular generates the OpenAPI schema. openapi-typescript turns it into `frontend/src/api/schema.d.ts`, which is generated and never edited by hand. After changing any serializer or view, regenerate the types with `npm run api:types` and commit both sides in the same change.

## Frontend conventions

- Routing uses React Router.
- All server data goes through TanStack Query. Keep server data in the query cache rather than copying it into component state.
- UI uses shadcn/ui components, kept in `src/components/ui`, styled with Tailwind CSS.
- The interface targets WCAG 2.1 AA (NFR-ACC-001). Build interactive controls from the shadcn/Radix primitives. Give every color-coded element a text or accessible label as well; Calendar markers name their Activity Type, for example.

## Workflow

- **Test-first.** Start each change with a failing test for the requirement, watch it go red, then make it pass.
- **Do not include Requirement IDs in test names. Include these only as comments if it is both necessary and suitable.** Python example: `test_unfollowed_viewer_loses_access`, with a `# FR-SOC-008` comment if needed. Frontend example: `describe("Feed paging", ...)`.
- **Conventional Commits.** Use the Django app or frontend area as the scope, and put requirement IDs in a footer. Example:

  ```
  feat(workouts): read start time from FIT files

  Refs: FR-WKT-002
  ```

- **Definition of done.** A change is done when every check below passes. When scaffolding, create the npm scripts with exactly these names.

  ```
  # backend/
  poetry run ruff check .
  poetry run ruff format --check .
  poetry run mypy .
  poetry run pytest

  # frontend/
  npm run lint
  npm run typecheck
  npm run test -- --run
  npm run build
  ```
