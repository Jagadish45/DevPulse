# agents/triage_agent.py
import anthropic
from app.models import PullRequest, AgentState
from agents.state_machine import transition_state
from sqlalchemy.orm import Session
import datetime

client = anthropic.Anthropic()


def run_triage(pr: PullRequest, db: Session):
    """
    Triage Agent: reads PR context, generates structured summary.
    Identifies: what's blocking, who needs to act, severity.
    """
    print(f"[Triage Agent] Analyzing PR #{pr.github_pr_id}: {pr.title}")

    # Build context for the agent
    context_parts = [
        f"PR Title: {pr.title}",
        f"Repository: {pr.repo_full_name}",
        f"Author: {pr.author}",
        f"CI Status: {pr.ci_status or 'unknown'}",
        f"Days open: {pr.days_open}",
        f"Is stale: {pr.is_stale}",
        f"Auto-label: {pr.label} (confidence: {pr.label_confidence})",
    ]

    if pr.ci_log_summary:
        context_parts.append(f"CI Log Summary: {pr.ci_log_summary}")

    if pr.body:
        context_parts.append(f"PR Description: {pr.body[:500]}")

    context = "\n".join(context_parts)

    prompt = f"""
You are a senior engineer triaging a pull request that needs attention.

Context:
{context}

Provide a triage summary in exactly this format:

**BLOCKING:** [One sentence: what is preventing this PR from merging]
**ACTION:** [One sentence: exactly what needs to happen and who needs to do it]
**SEVERITY:** [low / medium / high - based on CI status and days open]

Be specific and actionable. Reference actual details from the context.
"""

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}]
    )

    summary = response.content[0].text.strip()
    pr.agent_summary = summary
    db.commit()

    print(f"[Triage Agent] Summary written for PR #{pr.github_pr_id}")

    # Transition to nudging
    transition_state(pr, AgentState.nudging, db)

    # Pass to nudge agent
    from agents.nudge_agent import run_nudge
    run_nudge(pr, db)