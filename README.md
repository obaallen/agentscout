# AgentScout - AI SDR Copilot

Signal-aware AI SDR copilot for lead discovery, qualification, scoring, and outreach drafting.

## Stack

- `apps/web`: Next.js (App Router) + Prisma ORM
- `apps/worker`: FastAPI + LangGraph + SQLAlchemy
- Database: Postgres (local via Docker Compose, production via Supabase)

## Local setup

1. Copy env vars:
   - `cp .env.example .env`
2. Start Postgres (if Docker is available):
   - `docker compose up -d`
3. Install web deps:
   - `cd apps/web && npm install`
4. Create Prisma client + run migrations:
   - `npx prisma generate`
   - `npx prisma migrate deploy`
5. Start web:
   - `npm run dev`
6. Start worker (in another terminal):
   - `cd apps/worker`
   - `python -m venv .venv && source .venv/bin/activate`
   - `pip install -r requirements.txt`
   - `uvicorn app.main:app --reload --port 8000`

## Database URL strategy

- Local Postgres:
  - `DATABASE_URL=postgresql://postgres:postgres@localhost:5432/agentscout?schema=public`
- Supabase Postgres:
  - `DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<db>?schema=public`

Use the same schema + migrations in both environments.

## Deployment

### Web (Vercel)

Set environment variables:

- `DATABASE_URL` (Supabase)
- `WORKER_BASE_URL` (public worker URL)
- `WORKER_SHARED_SECRET` (same secret configured on worker)

### Worker (Fly.io/Render)

Deploy `apps/worker/Dockerfile` and set:

- `DATABASE_URL`
- `WORKER_SHARED_SECRET`
- `OPENAI_API_KEY`
- `TAVILY_API_KEY`

The web app triggers worker jobs via `POST /runs/trigger` using HMAC signature headers.
