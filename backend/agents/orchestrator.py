# agents/orchestrator.py
from app.models import PullRequest, AgentState
from agents.state_machine import transition_state
from sqlalchemy.orm import Session


def run_orchestrator(db: Session):
    """
    Orchestrator: scans DB for PRs that need agent intervention.
    Routing logic:
    - Stale open PRs (2+ days, no movement) -> triage
    - PRs with failed CI -> triage
    Skips PRs already processed by agents.
    """
    print("[Orchestrator] Scanning for PRs needing attention...")

    # DEBUG — show everything in DB
    all_prs = db.query(PullRequest).all()
    print(f"[Debug] Total PRs in DB: {len(all_prs)}")
    for pr in all_prs:
        print(f"[Debug] PR #{pr.github_pr_id} state={pr.state} is_stale={pr.is_stale} agent_state={pr.agent_state} ci_status={pr.ci_status}")

    candidates = db.query(PullRequest).filter(
        PullRequest.state == "open",
        PullRequest.agent_state == AgentState.pending,
    ).all()
    actionable = [
        pr for pr in candidates
        if pr.is_stale or pr.ci_status == "failure"
    ]

    print(f"[Orchestrator] Found {len(actionable)} PRs to triage")

    for pr in actionable:
        print(f"[Orchestrator] Routing PR #{pr.github_pr_id} ({pr.repo_full_name}) to triage")
        transitioned = transition_state(pr, AgentState.triaging, db)
        if transitioned:
            from agents.triage_agent import run_triage
            run_triage(pr, db)

    print("[Orchestrator] Done.")
    return {"processed": len(actionable)}