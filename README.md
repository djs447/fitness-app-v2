# Fitness App V2

A social fitness tracker. Users record Run, Swim, Ride and Other Workouts, from a .FIT file or by Manual Entry, and share them with their Followers.

- Requirements: [docs/SRD.md](docs/SRD.md)
- Domain glossary: [CONTEXT.md](CONTEXT.md)
- Decisions: [docs/adr/](docs/adr/)
- Conventions for contributors and agents: [CLAUDE.md](CLAUDE.md)

## Layout

| Path | What |
| --- | --- |
| `backend/` | Django 5.2 + Django REST Framework API, Celery tasks. Python 3.13, Poetry. |
| `frontend/` | React + TypeScript single-page app. Vite, Node 26, npm. |
| `Procfile.dev`, `scripts/dev.sh` | Start every local process with one command. |

## Prerequisites

Everything runs natively, with no Docker.

| Tool | Version |
| --- | --- |
| Python | 3.13 |
| Poetry | 2.x |
| Node.js | 26 (see `.nvmrc`; `nvm use` picks it up) |
| PostgreSQL | 18 |
| Redis | 8 |

## First-time setup

1. **Create the database.** As the `postgres` superuser, create a login role with `CREATEDB` (pytest creates its own test database) and a database it owns:

   ```sh
   sudo -u postgres createuser --createdb --pwprompt fitness_app
   sudo -u postgres createdb --owner fitness_app fitness_app
   ```

   Add `-p <port>` to both commands if your PostgreSQL 18 cluster is not on the default port.

2. **Configure the environment.** Copy the example and fill it in. `.env` is gitignored; never commit it.

   ```sh
   cp .env.example .env
   ```

   Set `DJANGO_SECRET_KEY` (the file shows how to generate one) and put the role's password and port in `DATABASE_URL`.

3. **Install the backend and migrate:**

   ```sh
   cd backend
   poetry env use python3.13
   poetry install
   poetry run python manage.py migrate
   poetry run python manage.py createsuperuser   # for the Django admin
   ```

4. **Install the frontend:**

   ```sh
   cd frontend
   nvm use
   npm install
   ```

## Running locally

```sh
scripts/dev.sh
```

This starts four processes together: Django on port 8000, a Celery worker, Celery beat, and Vite on port 5173. Open <http://localhost:5173>. Vite proxies `/api` and `/admin` to Django, so the browser sees one origin and Django's session and CSRF cookies just work ([ADR-0001](docs/adr/0001-session-cookie-auth-for-the-spa.md)). The Django admin is at <http://localhost:5173/admin/>.

Ctrl+C stops all four.

## Checks

A change is done when all of these pass. CI runs the same checks on every push and pull request.

```sh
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

## API types

The frontend's request and response types are generated from the Django API. After changing any serializer or view, regenerate them and commit both sides together:

```sh
cd frontend
npm run api:types
```

This writes `frontend/src/api/schema.d.ts`. Never edit that file by hand. CI fails if it is out of date.
