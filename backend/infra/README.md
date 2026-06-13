# DevPulse - Infrastructure

Documents the AWS production architecture and explains how the local implementation maps to it.

## Structure

```
infra/
├── lambda_handler.py    # The Lambda function code (production pattern)
├── architecture.md      # AWS design decisions written out
└── sqs_config.md        # SQS vs Kinesis rationale
```

## Local vs AWS Mapping

The local implementation mirrors the AWS pattern exactly. Every component maps 1:1:

| Local | AWS Equivalent | Why |
|-------|---------------|-----|
| FastAPI webhook endpoint | API Gateway (HTTP API) | Receives GitHub webhook POSTs |
| `webhook_events` table | SQS Standard Queue | Buffers raw events before processing |
| FastAPI `BackgroundTasks` | Lambda Consumer | Processes events asynchronously |
| PostgreSQL (Railway) | RDS PostgreSQL | Primary data store |
| `infra/lambda_handler.py` | Deployed Lambda function | Same logic, AWS handler signature |

## The Core Pattern: Receive Fast, Process Separately

```
GitHub webhook arrives
       ↓
Endpoint stores raw event  →  responds 200 in < 1s   (fast)
       ↓
Background task processes it later                    (slow: classify + write)
```

This is critical because GitHub requires a response within 10 seconds or it marks the webhook as failed. The actual processing (ML classification, DB writes, CI log fetching) can take several seconds. Decoupling receive from process solves this cleanly.

## Why SQS over Kinesis

GitHub webhook events are:
- Discrete (not a continuous stream)
- Low volume (hundreds/day, not millions/second)
- Order-insensitive (processing order doesn't matter)

SQS Standard Queue gives us:
- **Decoupling** - webhook endpoint never waits for processing
- **Automatic retry** - failed Lambda invocations retry with exponential backoff
- **Dead-letter queue** - messages that fail after 3 retries go to DLQ for inspection
- **No ordering overhead** - Standard Queue, not FIFO

Kinesis is designed for high-throughput ordered streaming (clickstreams, logs, telemetry). It would be over-engineered and more expensive here.

## Why Lambda over Always-On EC2

The webhook consumer is:
- **Stateless** - no in-memory state needed between invocations
- **Fast** - completes in under 2 seconds (classify + DB write)
- **Irregular** - fires when GitHub sends events, not on a fixed schedule

Lambda's pay-per-invocation model means you pay for ~2 seconds of compute per event rather than running a server 24/7. Auto-scaling handles traffic spikes automatically. If processing ever needed more than 15 minutes or required persistent state, ECS Fargate would be the right choice instead.

## Idempotency Design

GitHub guarantees *at-least-once* delivery - the same event can arrive twice. Every webhook includes a unique `X-GitHub-Delivery` header. The system stores this as `delivery_id` with a UNIQUE database constraint. Duplicate deliveries are detected and rejected before processing begins.

This maps directly to SQS's at-least-once delivery guarantee. In production, the Lambda function would check the delivery ID before processing, same as the local implementation.

## Dead-Letter Queue Pattern

In production:
- Lambda retries failed invocations up to 3 times
- After 3 failures, the message moves to a DLQ (separate SQS queue)
- A CloudWatch alarm monitors DLQ depth
- SNS sends an alert when DLQ depth > 0

In the local implementation, failures are captured in `webhook_events.processing_error` - same concept, simpler implementation.

## Lambda Handler

`lambda_handler.py` shows what the production Lambda function looks like. Key differences from the local background task:

1. **Entry point** - `lambda_handler(event, context)` instead of a FastAPI BackgroundTask
2. **Event structure** - reads from `event['Records']` (SQS batch) instead of direct function args
3. **Partial batch failure** - returns `batchItemFailures` so SQS only retries failed records, not the whole batch
4. **Connection management** - creates a psycopg2 connection per invocation (Lambda doesn't have connection pooling by default; RDS Proxy handles this in production)

## Deploying to AWS (Production Path)

The local implementation is production-ready code - deploying to AWS means:

1. **API Gateway** - create HTTP API, add POST route pointing to Lambda
2. **SQS** - create Standard Queue, configure Lambda trigger with batch size 10
3. **Lambda** - zip `lambda_handler.py` + `classifier.py`, set env vars (RDS_HOST, etc.)
4. **RDS** - PostgreSQL instance in same VPC as Lambda
5. **DLQ** - second SQS queue, set as Lambda's dead-letter destination
6. **CloudWatch** - alarm on DLQ ApproximateNumberOfMessagesVisible > 0

The FastAPI app (auth, dashboard API, agent runner) would run on ECS Fargate or EC2 in the same VPC.