# backend/app/routes/github.py
from fastapi import APIRouter, Request, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
import json
import datetime

from app.database import get_db
from app.models import WebhookEvent, PullRequest, PRLabel
from app.classifier import classify_pr

router = APIRouter()


@router.post("/webhooks/github")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Webhook receiver - simulates API Gateway endpoint.
    Drops raw event into DB (simulates SQS enqueue),
    then processes async (simulates Lambda consumer).
    """
    event_type = request.headers.get("X-GitHub-Event", "unknown")
    delivery_id = request.headers.get("X-GitHub-Delivery", "")
    payload = await request.json()

    # Idempotency check — don't process duplicate deliveries
    existing = db.query(WebhookEvent).filter_by(delivery_id=delivery_id).first()
    if existing:
        return {"status": "duplicate", "delivery_id": delivery_id}

    # Store raw event — this is the "SQS message drop"
    event = WebhookEvent(
        event_type=event_type,
        delivery_id=delivery_id,
        payload=json.dumps(payload)
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    # Async processing — this is the "Lambda consumer"
    background_tasks.add_task(
        process_webhook_event,
        event_id=event.id,
        event_type=event_type,
        payload=payload
    )

    return {"status": "queued", "event_id": event.id}


def process_webhook_event(event_id: int, event_type: str, payload: dict):
    """Runs async - mirrors what a Lambda function would do"""
    db = next(get_db())
    try:
        if event_type == "pull_request":
            handle_pr_event(payload, db)
        elif event_type == "check_run":
            handle_ci_event(payload, db)

        # Mark event processed
        event = db.query(WebhookEvent).get(event_id)
        if event:
            event.processed = True
            event.processed_at = datetime.datetime.utcnow()
            db.commit()

    except Exception as e:
        # Log failures — in AWS this would go to DLQ
        event = db.query(WebhookEvent).get(event_id)
        if event:
            event.processing_error = str(e)
            db.commit()
    finally:
        db.close()


def handle_pr_event(payload: dict, db: Session):
    """Process pull_request webhook event"""
    action = payload.get("action")
    pr_data = payload.get("pull_request", {})
    repo = payload.get("repository", {})

    if action not in ["opened", "synchronize", "reopened", "closed"]:
        return  # Ignore other actions

    github_pr_id = str(pr_data.get("number"))
    repo_full_name = repo.get("full_name")

    # Upsert PR
    pr = db.query(PullRequest).filter_by(
        github_pr_id=github_pr_id,
        repo_full_name=repo_full_name
    ).first()

    if not pr:
        pr = PullRequest(
            github_pr_id=github_pr_id,
            repo_full_name=repo_full_name
        )
        db.add(pr)

    # Run ML classifier on title + body
    classification = classify_pr(
        title=pr_data.get("title", ""),
        body=pr_data.get("body", "")
    )

    pr.title = pr_data.get("title")
    pr.body = pr_data.get("body")
    pr.author = pr_data.get("user", {}).get("login")
    pr.url = pr_data.get("html_url")
    pr.state = pr_data.get("state")
    pr.label = PRLabel(classification["label"])
    pr.label_confidence = str(classification["confidence"])
    pr.updated_at = datetime.datetime.utcnow()

    # Calculate staleness (no updates in 48h)
    created_at = datetime.datetime.fromisoformat(
        pr_data.get("created_at", "").replace("Z", "+00:00")
    ).replace(tzinfo=None)
    pr.days_open = (datetime.datetime.utcnow() - created_at).days
    pr.is_stale = pr.days_open >= 2 and pr.state == "open"

    db.commit()


def handle_ci_event(payload: dict, db: Session):
    """Process check_run webhook event (CI status updates)"""
    check_run = payload.get("check_run", {})
    repo = payload.get("repository", {})
    repo_full_name = repo.get("full_name")

    # Find related PR by SHA
    pull_requests = check_run.get("pull_requests", [])
    for pr_ref in pull_requests:
        pr_number = str(pr_ref.get("number"))
        pr = db.query(PullRequest).filter_by(
            github_pr_id=pr_number,
            repo_full_name=repo_full_name
        ).first()

        if pr:
            conclusion = check_run.get("conclusion")  # success, failure, neutral, etc.
            status = check_run.get("status")          # queued, in_progress, completed

            if status == "completed":
                pr.ci_status = conclusion or "unknown"
            else:
                pr.ci_status = status

            pr.ci_log_url = check_run.get("details_url")
            db.commit()