# agents/nudge_agent.py
import httpx
from app.models import PullRequest, AgentState, User
from agents.state_machine import transition_state
from sqlalchemy.orm import Session


def run_nudge(pr: PullRequest, db: Session):
    """
    Nudge Agent: posts the triage summary as a GitHub comment.
    Uses the PR author's OAuth token.
    """
    print(f"[Nudge Agent] Posting comment on PR #{pr.github_pr_id}")

    # Get the user's GitHub token
    user = db.query(User).filter_by(username=pr.author).first()
    if not user or not user.access_token:
        print(f"[Nudge Agent] No token for {pr.author}, skipping")
        transition_state(pr, AgentState.skipped, db)
        return

    comment_body = f"""## 🤖 DevPulse Agent — Automated Triage

{pr.agent_summary}

---
*Posted automatically by [DevPulse](https://github.com/jagadish45/devpulse). This PR was flagged as needing attention.*
"""

    owner, repo_name = pr.repo_full_name.split("/")

    try:
        response = httpx.post(
            f"https://api.github.com/repos/{owner}/{repo_name}/issues/{pr.github_pr_id}/comments",
            json={"body": comment_body},
            headers={
                "Authorization": f"Bearer {user.access_token}",
                "Accept": "application/vnd.github.v3+json"
            },
            timeout=10.0
        )
        response.raise_for_status()
        print(f"[Nudge Agent] Comment posted successfully")
        transition_state(pr, AgentState.resolved, db)

    except Exception as e:
        print(f"[Nudge Agent] Failed to post comment: {e}")
        transition_state(pr, AgentState.skipped, db)