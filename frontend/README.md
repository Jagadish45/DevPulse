# DevPulse - Frontend

React single-page application built with Vite, styled with Tailwind CSS v3 and shadcn/ui.

## Structure

```
frontend/
├── src/
│   ├── api/
│   │   └── client.js        # Axios instance with JWT interceptor
│   ├── pages/
│   │   ├── Login.jsx         # GitHub OAuth entry point
│   │   ├── Dashboard.jsx     # Three-column triage view
│   │   └── FocusView.jsx     # PR detail + agent panel
│   ├── components/
│   │   ├── PRCard.jsx        # PR tile with label + CI badges
│   │   ├── LabelBadge.jsx    # bug/feature/chore/blocked pill
│   │   ├── CIBadge.jsx       # CI pass/fail/pending indicator
│   │   ├── AgentTag.jsx      # Agent state indicator
│   │   └── Sidebar.jsx       # Nav + user avatar
│   ├── App.jsx               # Routing + JWT capture from URL
│   └── main.jsx
├── .env.local                # Local API URL (not committed)
├── .env.production           # Production API URL (not committed)
└── Dockerfile                # For Railway deployment
```

## Design System

GitHub dark theme throughout:

| Token | Value |
|-------|-------|
| Background | `#0D1117` |
| Card | `#161B22` |
| Border | `#30363D` |
| Text primary | `#E6EDF3` |
| Text secondary | `#8B949E` |
| Accent blue | `#58A6FF` |
| Success | `#3FB950` |
| Warning | `#D29922` |
| Error | `#F85149` |

## Auth Flow

The frontend delegates everything to GitHub - no password forms.

1. User clicks "Sign in with GitHub"
2. Browser hits `/auth/login` on the backend
3. Backend redirects to GitHub OAuth
4. GitHub redirects back to backend callback
5. Backend issues JWT, redirects to `frontend/?token=...`
6. `App.jsx` `useEffect` grabs the token from URL, saves to `localStorage`
7. All subsequent API calls include `Authorization: Bearer {token}`

## Pages

**Dashboard** - calls `/api/dashboard`, renders three pre-sorted columns. The triage logic lives entirely in the backend; the frontend just renders what it receives.

**FocusView** - URL-driven (`/pr/:owner/:repo/:number`). Shows CI failure root cause, blocking reasons, the Agent Triage Summary, and the state machine progress indicator.

## Running Locally

```bash
npm install
npm run dev     # serves on localhost:5173
```

Requires `frontend/.env.local`:
```
VITE_API_URL=http://localhost:8000
```

## Deploying

```bash
echo "VITE_API_URL=https://your-backend.up.railway.app" > .env.production
railway up
```

The `Dockerfile` uses Node 20 Alpine, builds the Vite app, and serves it with `serve`.