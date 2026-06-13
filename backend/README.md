# DevPulse - Backend

FastAPI application serving the REST API, GitHub OAuth, webhook ingestion pipeline, and ML classifier.

## Structure

```
backend/
├── app/
│   ├── main.py          # FastAPI app, CORS, route registration
│   ├── models.py        # SQLAlchemy table definitions
│   ├── database.py      # DB connection + session factory
│   ├── auth.py          # GitHub OAuth 2.0 + JWT
│   ├── schemas.py       # Pydantic request/response models
│   ├── classifier.py    # TF-IDF + Naive Bayes PR labeler
│   ├── worker.py        # Background task utilities
│   └── routes/
│       ├── github.py    # Webhook receiver + async processor
│       └── dashboard.py # Triage API + PR detail endpoints
├── agents/              # Multi-agent remediation system
├── alembic/             # Database migrations
├── infra/               # AWS architecture docs
├── requirements.txt
├── Procfile             # Railway start command
└── .env                 # Local environment variables (not committed)
```

## Database Schema

Three tables, each with a clear purpose:

**`users`** - stores everyone who signs in via GitHub OAuth. Holds their GitHub ID, username, avatar, and OAuth access token (used by the Nudge Agent to post comments).

**`pull_requests`** - the processed state of each PR. Populated by the webhook processor. Key fields: `label` (ML classifier output), `ci_status`, `is_stale`, `days_open`, `agent_state`, `agent_summary`.

**`webhook_events`** - the raw event log. Every GitHub webhook payload is stored here before processing. This is the "SQS queue" in the local simulation - raw events land here first, then get processed asynchronously. Includes `delivery_id` with a UNIQUE constraint for idempotency.

## The Triage Logic

`routes/dashboard.py` contains `triage_pr()` - the function that decides which column a PR goes in:

```python
# Act Now:
- CI failed on your PR
- PR is stale (2+ days, no movement)
- CI just passed (ready to merge/review)

# Watch:
- CI is running
- PR opened today

# Ignore:
- Everything else
```

## ML Classifier

`classifier.py` trains a TF-IDF + Naive Bayes pipeline on startup using 28 labeled PR examples. Labels: `bug`, `feature`, `chore`, `blocked`.

Why not a transformer model? PR titles are short (10–15 words). TF-IDF achieves 85–90% accuracy at under 1ms inference vs 2–3 seconds for BERT, with 2MB RAM vs 400MB. This is the right tool at this scale.

## Auth Flow

1. `/auth/login` → redirect to GitHub OAuth
2. GitHub → `/auth/callback?code=...`
3. Exchange code for GitHub access token
4. Fetch GitHub user profile
5. Upsert user in DB
6. Issue 7-day JWT
7. Redirect to frontend with `?token=...`

All protected endpoints use `get_current_user` as a FastAPI dependency - it validates the JWT and returns the user object.

## Running Locally

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs`