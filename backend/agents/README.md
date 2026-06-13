# DevPulse - Multi-Agent System

The remediation layer that turns DevPulse from a passive dashboard into an active system. When PRs go stale or CI breaks, agents detect it, analyze it with Claude, and post a structured remediation comment on GitHub - automatically.

## Structure

```
agents/
├── orchestrator.py    # Scans DB, decides what needs attention, routes PRs
├── triage_agent.py    # Calls Claude API, generates structured summary
├── nudge_agent.py     # Posts triage summary as GitHub comment
├── state_machine.py   # Validates and applies state transitions
└── run_agents.py      # Entry point - opens DB session, runs orchestrator
```

## The Three Agents

### Orchestrator
Scans the database for PRs that are `open`, `agent_state = pending`, and either `is_stale = true` or `ci_status = failure`. Routes each qualifying PR to the Triage Agent. Does not process PRs itself - it only decides what gets worked on.

### Triage Agent
Takes one PR, builds a context string (title, CI status, days open, label, body), calls the Claude API, and stores a structured 3-part response:

```
**BLOCKING:** What is preventing this PR from merging
**ACTION:** Exactly what needs to happen and who needs to do it  
**SEVERITY:** low / medium / high
```

Uses `claude-haiku-4-5` - fast and cost-effective for this structured extraction task.

### Nudge Agent
Takes the triage summary and posts it as a comment on the actual GitHub PR using the PR author's stored OAuth token. If the repo is unreachable or the token is invalid, it transitions to `skipped` gracefully rather than crashing.

## State Machine

```
pending ──► triaging ──► nudging ──► resolved
   │            │            │
   └────────────┴────────────┴──────► skipped
```

Transitions are validated in `state_machine.py`. Invalid jumps are rejected. This ensures:
- A PR is never processed twice (`resolved` state blocks re-entry)
- A crashed mid-run PR is visibly stuck in `triaging` rather than silently lost
- You have a full audit trail via `agent_state` and `agent_ran_at` on each PR

**Why a state machine instead of a boolean flag?**
A boolean only tells you done/not done. The state machine tells you *where* in the pipeline a PR is, distinguishes "intentionally skipped" from "not yet started," and makes the system safely resumable after crashes.

## Running Manually

```bash
cd backend
source venv/bin/activate
python -m agents.run_agents
```

Expected output for a stale PR:
```
[Orchestrator] Found 2 PRs to triage
[Orchestrator] Routing PR #42 to triage
[Agent] PR #42: pending → triaging
[Triage Agent] Analyzing PR #42: fix: null pointer...
[Triage Agent] Summary written for PR #42
[Agent] PR #42: triaging → nudging
[Nudge Agent] Posting comment on PR #42
[Agent] PR #42: nudging → resolved
```

## Production Deployment

In production, `run_agents.py` is triggered on a schedule (cron job) separate from the web process. This decoupling is intentional - webhook receipt and dashboard serving happen in milliseconds, while agent processing can take 10–30 seconds (LLM calls). Keeping them separate means the UI is never blocked by agent work.

## Why the LLM Role is Contained

The agent uses Claude for exactly one thing: turning messy PR/CI context into a clean structured summary. It does not let the model take arbitrary actions. The model produces text; deterministic Python code decides what to do with it (write to DB, post a comment). This keeps the system predictable and auditable.