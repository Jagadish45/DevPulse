# backend/app/routes/dashboard.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc
import datetime

from app.database import get_db
from app.models import PullRequest, AgentState
from app.auth import get_current_user, User

router = APIRouter()


def triage_pr(pr: PullRequest) -> str:
    """
    Core triage logic - determines which column a PR goes in.
    This is the business logic that makes DevPulse useful.
    """
    if pr.state != "open":
        return "ignore"

    # Act Now conditions:
    # 1. CI failed on your own PR
    if pr.ci_status == "failure":
        return "act_now"
    # 2. PR is stale (no movement in 48h+)
    if pr.is_stale:
        return "act_now"
    # 3. CI just passed - ready to merge/review
    if pr.ci_status == "success" and pr.days_open > 0:
        return "act_now"

    # Watch conditions:
    # CI running, or recently opened
    if pr.ci_status in ["pending", "in_progress"]:
        return "watch"
    if pr.days_open == 0:
        return "watch"

    return "ignore"


@router.get("/dashboard")
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns triaged PR lists and summary stats.
    This is the main dashboard endpoint.
    """
    # Get all open PRs for this user
    prs = db.query(PullRequest).filter(
        PullRequest.author == current_user.username
    ).order_by(desc(PullRequest.updated_at)).all()

    act_now, watch, ignore = [], [], []

    for pr in prs:
        bucket = triage_pr(pr)
        pr_data = format_pr(pr)
        if bucket == "act_now":
            act_now.append(pr_data)
        elif bucket == "watch":
            watch.append(pr_data)
        else:
            ignore.append(pr_data)

    # Stats
    all_prs = db.query(PullRequest).filter(
        PullRequest.author == current_user.username
    ).all()

    return {
        "columns": {
            "act_now": act_now,
            "watch": watch,
            "ignore": ignore
        },
        "stats": {
            "open_prs": len([p for p in all_prs if p.state == "open"]),
            "failing_ci": len([p for p in all_prs if p.ci_status == "failure"]),
            "stale": len([p for p in all_prs if p.is_stale]),
            "merged_today": len([
                p for p in all_prs
                if p.state == "closed"
                and p.updated_at
                and p.updated_at.date() == datetime.date.today()
            ])
        }
    }


@router.get("/pr/{repo_owner}/{repo_name}/{pr_number}")
def get_pr_detail(
    repo_owner: str,
    repo_name: str,
    pr_number: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Focus View endpoint - returns full PR detail including agent summary"""
    repo_full_name = f"{repo_owner}/{repo_name}"
    pr = db.query(PullRequest).filter_by(
        github_pr_id=pr_number,
        repo_full_name=repo_full_name
    ).first()

    if not pr:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="PR not found")

    return {
        **format_pr(pr),
        "body": pr.body,
        "ci_log_url": pr.ci_log_url,
        "ci_log_summary": pr.ci_log_summary,
        "agent_summary": pr.agent_summary,
        "agent_state": pr.agent_state,
        "agent_ran_at": pr.agent_ran_at.isoformat() if pr.agent_ran_at else None,
        "triage_bucket": triage_pr(pr),
        "blocking_reasons": get_blocking_reasons(pr)
    }


@router.get("/agent-log")
def get_agent_log(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns all PRs that have been touched by agents"""
    agent_prs = db.query(PullRequest).filter(
        PullRequest.author == current_user.username,
        PullRequest.agent_state != AgentState.pending
    ).order_by(desc(PullRequest.agent_ran_at)).limit(20).all()

    return {"events": [format_pr(pr) for pr in agent_prs]}


def format_pr(pr: PullRequest) -> dict:
    return {
        "id": pr.id,
        "github_pr_id": pr.github_pr_id,
        "repo": pr.repo_full_name,
        "title": pr.title,
        "author": pr.author,
        "url": pr.url,
        "state": pr.state,
        "ci_status": pr.ci_status,
        "label": pr.label,
        "label_confidence": pr.label_confidence,
        "is_stale": pr.is_stale,
        "days_open": pr.days_open,
        "agent_state": pr.agent_state,
        "updated_at": pr.updated_at.isoformat() if pr.updated_at else None
    }


def get_blocking_reasons(pr: PullRequest) -> list:
    reasons = []
    if pr.ci_status == "failure":
        reasons.append("CI pipeline is failing")
    if pr.is_stale:
        reasons.append(f"No activity for {pr.days_open} days")
    if not pr.ci_status or pr.ci_status == "pending":
        reasons.append("Waiting for CI to complete")
    return reasons