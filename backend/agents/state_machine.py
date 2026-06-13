# agents/state_machine.py
from app.models import AgentState, PullRequest
from sqlalchemy.orm import Session
import datetime

def transition_state(pr: PullRequest, new_state: AgentState, db: Session):
    """
    State machine transitions:
    pending -> triaging -> nudging -> resolved
    Any state -> skipped (if agent decides not to act)
    """
    valid_transitions = {
        AgentState.pending:  [AgentState.triaging, AgentState.skipped],
        AgentState.triaging: [AgentState.nudging, AgentState.skipped],
        AgentState.nudging:  [AgentState.resolved, AgentState.skipped],
        AgentState.resolved: [],
        AgentState.skipped:  [],
    }

    if new_state not in valid_transitions.get(pr.agent_state, []):
        print(f"Invalid transition: {pr.agent_state} -> {new_state} for PR {pr.github_pr_id}")
        return False

    print(f"[Agent] PR #{pr.github_pr_id}: {pr.agent_state} → {new_state}")
    pr.agent_state = new_state
    pr.agent_ran_at = datetime.datetime.utcnow()
    db.commit()
    return True