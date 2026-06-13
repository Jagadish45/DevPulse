# ⚡ DevPulse

> A developer productivity command center that tells you exactly what needs your attention - right now.

**[Live Demo](https://devpulsefrontend-production.up.railway.app)** · **[Architecture Diagram](https://www.figma.com/board/PdojIVzOPnmoxnBMIzXsW5)** · **[UI Mockup](https://www.figma.com/design/q2X4Ahl9qP9lgAt3E9dxEj)**

---

## The Problem

GitHub's notification inbox is built to show you everything. DevPulse is built to show you what actually matters. Connect your GitHub and get a triage view - **Act Now / Watch / Ignore** - determined automatically based on CI status, staleness, and review state.

---

## Architecture

DevPulse is a two-part system:

### Part 1 - AWS Ingestion Pipeline

```
GitHub (PR / CI events)
    ↓ HTTPS webhook
API Gateway
    ↓ enqueue
SQS Queue  (idempotent via X-GitHub-Delivery header)
    ↓ consume
Lambda Function (Python)
    ↓ classify
TF-IDF + Naive Bayes ML Model  →  bug / feature / chore / blocked
    ↓ write
PostgreSQL (RDS)
    ↓ serve
FastAPI REST API
    ↓
React Dashboard
```

### Part 2 - Multi-Agent Remediation System

When a PR goes stale or CI fails, three agents activate automatically:

```
Orchestrator Agent  →  detects stale/failing PRs, routes them
    ↓
Triage Agent  →  calls Claude API, generates BLOCKING/ACTION/SEVERITY summary
    ↓
Nudge Agent  →  posts structured comment on the GitHub PR
```

State machine tracks progress: `pending → triaging → nudging → resolved`

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic |
| Database | PostgreSQL |
| ML | scikit-learn (TF-IDF + Naive Bayes) |
| Agents | Anthropic Claude API (claude-haiku-4-5) |
| Frontend | React + Vite, Tailwind CSS v3, shadcn/ui |
| Auth | GitHub OAuth 2.0 + JWT (python-jose) |
| Deploy | Railway |

---

## Key Design Decisions

**Why SQS over Kinesis?**
GitHub events are discrete and low-volume. SQS gives decoupling, retry logic, and dead-letter queues. Kinesis is built for high-throughput streaming and would be over-engineered here.

**Why Lambda for event processing?**
The processor is stateless and completes in under 2 seconds. Lambda's pay-per-invocation model and auto-scaling are ideal for irregular webhook consumers.

**Why TF-IDF + Naive Bayes (not BERT)?**
PR titles are short. Transformer models add ~400MB RAM and 2–3s inference latency. TF-IDF with bigrams achieves 85–90% accuracy at under 1ms. The right tool for the job.

**Why a state machine for agents?**
A boolean `processed` flag loses information. The state machine captures where in the pipeline a PR is, supports retry on crash, and provides a full audit trail.

---

## Project Structure

```
devpulse/
├── backend/          # FastAPI app, ML classifier, auth, webhook receiver
│   ├── app/          # Core application code
│   ├── agents/       # Multi-agent system
│   ├── alembic/      # Database migrations
│   └── infra/        # AWS architecture docs + Lambda handler
├── frontend/         # React + Vite + Tailwind + shadcn/ui
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## Local Development Setup

### Prerequisites

- Python 3.11+
- Node.js 20+
- PostgreSQL (via Supabase free tier or local)
- GitHub OAuth App
- Anthropic API key

### Step 1 - Clone and create env files

```bash
git clone https://github.com/yourusername/devpulse.git
cd devpulse
```

Create `backend/.env`:

```env
DATABASE_URL=postgresql://postgres:[PASSWORD]@db.[ref].supabase.co:5432/postgres
GITHUB_CLIENT_ID=your_github_client_id
GITHUB_CLIENT_SECRET=your_github_client_secret
JWT_SECRET=any-long-random-string
ANTHROPIC_API_KEY=sk-ant-your_key
FRONTEND_URL=http://localhost:5173
```

Create `frontend/.env.local`:

```env
VITE_API_URL=http://localhost:8000
```

### Step 2 - GitHub OAuth App

1. Go to [github.com/settings/developers](https://github.com/settings/developers) → OAuth Apps → New OAuth App
2. Homepage URL: `http://localhost:5173`
3. Callback URL: `http://localhost:8000/auth/callback`
4. Copy Client ID and Client Secret into `backend/.env`

### Step 3 - Database (Supabase)

1. Create a free project at [supabase.com](https://supabase.com)
2. Go to Settings → Database → Connection string → URI
3. Copy the URI into `DATABASE_URL` in `backend/.env`

### Step 4 - Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload --port 8000
```

### Step 5 - Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173` and sign in with GitHub.

### Step 6 - Test the webhook pipeline

```bash
curl -X POST http://localhost:8000/api/webhooks/github \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: pull_request" \
  -H "X-GitHub-Delivery: test-001" \
  -d '{
    "action": "opened",
    "pull_request": {
      "number": 1,
      "title": "fix: null pointer exception in handler",
      "body": "Fixes a crash",
      "state": "open",
      "user": {"login": "yourgithubusername"},
      "html_url": "https://github.com/you/repo/pull/1",
      "created_at": "2026-06-01T10:00:00Z"
    },
    "repository": {"full_name": "you/repo"}
  }'
```

### Step 7 - Run the agents

```bash
cd backend
python -m agents.run_agents
```

---

## Deployment on Railway

### Prerequisites

- [Railway account](https://railway.app)
- Railway CLI: `npm install -g @railway/cli`

### Step 1 - Deploy backend

```bash
cd backend
railway login
railway init        # create new project called "DevPulse"
railway up          # select DevPulse service
```

### Step 2 - Add Railway Postgres

In Railway dashboard → your project → **+ New** → **Database** → **Add PostgreSQL**

Railway automatically adds `DATABASE_URL` to your project. Reference it in your backend service:
- Go to DevPulse service → Variables → **Add Reference** → Postgres → DATABASE_URL

### Step 3 - Add environment variables

In Railway → DevPulse service → Variables → Raw Editor:

```
GITHUB_CLIENT_ID=your_client_id
GITHUB_CLIENT_SECRET=your_client_secret
JWT_SECRET=your_jwt_secret
ANTHROPIC_API_KEY=sk-ant-your_key
FRONTEND_URL=https://your-frontend.up.railway.app
```

### Step 4 - Run migrations on Railway

```bash
railway run --service DevPulse alembic upgrade head
```

### Step 5 - Deploy frontend

```bash
cd frontend
echo "VITE_API_URL=https://your-backend.up.railway.app" > .env.production
railway link        # link to the same DevPulse project
railway up          # create new service called "Frontend"
```

### Step 6 - Update GitHub OAuth for production

In your GitHub OAuth app settings:
- Homepage URL: `https://your-frontend.up.railway.app`
- Callback URL: `https://your-backend.up.railway.app/auth/callback`

### Step 7 - Update CORS

In `backend/app/main.py`, add your production frontend URL to `allow_origins`, then redeploy.

---

## Further Reading

- [Backend README](./backend/README.md)
- [Frontend README](./frontend/README.md)
- [Agents README](./backend/agents/README.md)
- [Infrastructure README](./backend/infra/README.md)