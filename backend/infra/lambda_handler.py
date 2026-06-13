# infra/lambda_handler.py
# Production Lambda handler (documents the AWS deployment pattern)
import json
import psycopg2
import os
from app.classifier import classify_pr  # packaged with Lambda layer

rds_host = os.environ['RDS_HOST']
db_name = os.environ['DB_NAME']
db_user = os.environ['DB_USER']
db_password = os.environ['DB_PASSWORD']

def lambda_handler(event, context):
    """
    Triggered by SQS. Each record is a GitHub webhook event.
    Processes up to 10 messages per invocation (SQS batch size).
    """
    conn = psycopg2.connect(
        host=rds_host, dbname=db_name,
        user=db_user, password=db_password
    )

    processed = 0
    failed_records = []

    for record in event['Records']:
        try:
            body = json.loads(record['body'])
            event_type = body.get('event_type')
            payload = body.get('payload', {})

            if event_type == 'pull_request':
                process_pr_event(payload, conn)
            elif event_type == 'check_run':
                process_ci_event(payload, conn)

            processed += 1
        except Exception as e:
            print(f"Failed to process record: {e}")
            # Return to SQS for retry / DLQ
            failed_records.append({'itemIdentifier': record['messageId']})

    conn.close()
    print(f"Processed {processed}/{len(event['Records'])} records")

    # Partial batch failure reporting
    return {'batchItemFailures': failed_records}


def process_pr_event(payload, conn):
    pr = payload.get('pull_request', {})
    repo = payload.get('repository', {})

    classification = classify_pr(
        title=pr.get('title', ''),
        body=pr.get('body', '')
    )

    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO pull_requests (github_pr_id, repo_full_name, title, author, state, label, label_confidence)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (github_pr_id, repo_full_name)
            DO UPDATE SET title=EXCLUDED.title, state=EXCLUDED.state,
                          label=EXCLUDED.label, updated_at=NOW()
        """, (
            str(pr.get('number')), repo.get('full_name'),
            pr.get('title'), pr.get('user', {}).get('login'),
            pr.get('state'), classification['label'],
            str(classification['confidence'])
        ))
    conn.commit()