from common import *

DAY = 4
THEME = "AWS building blocks + OpenSearch"

EP = "aws --endpoint-url http://localhost:4566 --region us-east-1"
QDLQ = f"$({EP} sqs get-queue-url --queue-name orders-dlq --query QueueUrl --output text)"
QORD = f"$({EP} sqs get-queue-url --queue-name orders --query QueueUrl --output text)"

ITEMS = [
mcq("d4-01", "aws", "SQS visibility timeout",
    "SQS consumer takes ~90s per message; queue visibility timeout is 30s. Symptom?",
    ["Messages are lost", "The same message is processed by multiple consumers (it reappears after 30s)",
     "SQS throttles the consumer", "Messages go straight to the DLQ"],
    1, "Visibility timeout must exceed processing time (AWS suggests ~6× your Lambda timeout for Lambda triggers), or extend it with ChangeMessageVisibility as you work.", t=20, d=1),

mcq("d4-02", "aws", "Standard vs FIFO",
    "Which statement is correct?",
    ["Standard queues guarantee exactly-once delivery", "FIFO queues give ordering per MessageGroupId and dedup within a 5-minute window, at lower throughput than standard",
     "FIFO orders across all groups globally with unlimited throughput", "Standard queues preserve order"],
    1, "Standard: at-least-once, best-effort order, near-unlimited throughput. FIFO: ordered per group, exactly-once *processing* within the dedup window. Parallelism in FIFO = number of active groups.", t=25, d=2),

mcq("d4-03", "aws", "DLQ redrive",
    "What sends a message to the dead-letter queue?",
    ["A consumer exception", "Its ReceiveCount exceeding `maxReceiveCount` in the source queue's RedrivePolicy",
     "Message age > retention", "Visibility timeout expiry"],
    1, "SQS only knows receives; it doesn't see your exceptions. Not deleting the message → it's received again → after maxReceiveCount it moves to the DLQ. Alarm on DLQ depth.", t=20, d=1),

bug("d4-04", "aws", "SQS consumer",
    "Click the lines that cause message loss, cost or slowness.",
    """
    import boto3

    def poll(queue_url):
        while True:
            sqs = boto3.client("sqs", aws_access_key_id="AKIA...", aws_secret_access_key="...")
            resp = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=1, WaitTimeSeconds=0)
            for m in resp.get("Messages", []):
                sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=m["ReceiptHandle"])
                try:
                    process(m["Body"])
                except Exception:
                    pass
    """, "python", [5, 6, 8, [11, 12]],
    """5: client created every loop (slow) with hard-coded credentials — use one client and the default credential chain/IAM role. 6: short polling (WaitTimeSeconds=0) with batch size 1 burns requests and money — use 20s long polling, up to 10 messages. 8: deleting *before* processing → a crash or failure loses the message. 11–12: swallowing errors means you'd never retry or DLQ anyway.""", t=75),

mcq("d4-05", "aws", "S3 consistency",
    "You PUT a new object then immediately GET it from another service. Result?",
    ["Might 404 (eventual consistency)", "Returns the new object — S3 has strong read-after-write consistency for PUTs and DELETEs",
     "Returns the previous version", "Only consistent in us-east-1"],
    1, "Since Dec 2020 S3 is strongly consistent for object reads, writes, deletes and LIST. Bucket config changes are still eventually consistent.", t=15, d=1),

mcq("d4-06", "aws", "S3 request rate",
    "A batch job writes 20,000 objects/sec all under `s3://bucket/2026-12-14/`. You see 503 SlowDown. Why and what helps?",
    ["Bucket limit of 1,000 req/s", "Per-prefix rates (~3,500 PUT/s and ~5,500 GET/s per partitioned prefix); spread keys across more prefixes and retry with backoff",
     "Need S3 Transfer Acceleration", "Versioning is on"],
    1, "S3 scales by prefix partitioning and adapts over time; a burst to one prefix hits SlowDown. Use multiple prefixes (e.g. hashed shards) and exponential backoff.", t=25, d=2),

mcq("d4-07", "aws", "DynamoDB hot partition",
    "Table PK is `status` (`PENDING`/`DONE`). Writes throttle at a fraction of provisioned capacity. Why?",
    ["Too many GSIs", "Low-cardinality partition key concentrates traffic on a couple of partitions; use a high-cardinality key (e.g. order_id) or write sharding",
     "Item size too large", "Need DAX"],
    1, "Throughput is per partition. Adaptive capacity helps but can't fix 2 keys taking all traffic.", t=20, d=1),

mcq("d4-08", "aws", "GSI reads",
    "You write an item and immediately Query a GSI for it with `ConsistentRead=True`. Result?",
    ["Strongly consistent result", "ValidationException — GSIs support only eventually consistent reads",
     "Always empty", "Works on on-demand tables only"],
    1, "GSIs are asynchronously maintained. Design flows that need read-your-writes against the base table (or an LSI).", t=20, d=2),

decision("d4-09", "aws", "DynamoDB vs Aurora",
    "New order service: ~2k writes/s peak, access by order_id and by customer_id+date, and finance wants ad-hoc SQL reporting weekly. Team knows Postgres well. Choose.",
    ["DynamoDB for everything, Scan for reports",
     "Aurora Postgres (well-indexed); export/replica for reporting — revisit DynamoDB only if scale/latency needs outgrow it",
     "DynamoDB + Athena over exports for reports, chosen mainly for resume value",
     "S3 + Athena only"],
    1, "2k writes/s is comfortable for Aurora; access patterns are simple but ad-hoc SQL and team skills favour relational. DynamoDB + export-to-S3/Athena is also defensible if you need its scale — a staff answer names the deciding factors, not a favourite.",
    ["Uses the numbers", "Access patterns + reporting needs", "Team skill / ops cost", "Revisit trigger"], t=90),

mcq("d4-10", "aws", "IAM evaluation",
    "Identity policy allows `s3:*` on the bucket; the bucket policy has an explicit Deny for `s3:DeleteObject` from that role. Can the role delete?",
    ["Yes — identity policy wins", "No — an explicit Deny always wins", "Only with MFA", "Depends on policy order"],
    1, "Explicit deny > explicit allow > implicit deny. Same for SCPs and permission boundaries limiting the max.", t=15, d=1),

bug("d4-11", "aws", "IAM policy review",
    "This policy is attached to the ingest Lambda role, which only needs to read objects from `ingest-raw` and send to one SQS queue. Click the over-broad lines.",
    """
    {
      "Version": "2012-10-17",
      "Statement": [
        {
          "Effect": "Allow",
          "Action": "s3:*",
          "Resource": "arn:aws:s3:::ingest-raw/*"
        },
        {
          "Effect": "Allow",
          "Action": "sqs:*",
          "Resource": "*"
        },
        {
          "Effect": "Allow",
          "Action": "iam:PassRole",
          "Resource": "*"
        }
      ]
    }
    """, "json", [6, [11, 12], [16, 17]],
    """6: needs only `s3:GetObject`. 11–12: should be `sqs:SendMessage` on the one queue ARN. 16–17: `iam:PassRole` on `*` is a privilege-escalation path (pass an admin role to a new resource) and isn't needed at all.""", t=60),

mcq("d4-12", "aws", "Lambda concurrency knobs",
    "Which setting keeps pre-initialised execution environments warm to cut cold starts?",
    ["Reserved concurrency", "Provisioned concurrency", "Memory size", "Timeout"],
    1, "Reserved concurrency caps/guarantees *capacity* (and can throttle); provisioned keeps instances initialised. SnapStart (Java/Python/.NET) is another cold-start lever.", t=15, d=1),

mcq("d4-13", "aws", "Lambda + SQS partial failures",
    "SQS-triggered Lambda gets batches of 10; one bad message makes the whole batch retry, re-processing 9 good ones. Fix?",
    ["Batch size 1", "Enable `ReportBatchItemFailures` and return `batchItemFailures` with the failed message IDs",
     "Catch all exceptions and return success", "Use FIFO"],
    1, "Partial batch response retries only the failures; still make processing idempotent. Batch size 1 works but costs throughput.", t=20, d=2),

mcq("d4-14", "aws", "Lambda limits",
    "A re-indexing job takes ~40 minutes. Lambda?",
    ["Fine with timeout 60 min", "No — max timeout is 15 minutes; use Step Functions to chunk it, or ECS/Fargate/Batch",
     "Fine with provisioned concurrency", "Only with 10 GB memory"],
    1, "Hard 15-minute limit. Chunk + orchestrate, or run a container task.", t=15, d=1),

mcq("d4-15", "opensearch", "Bulk loading an index",
    "Initial load of 200M docs into a new OpenSearch index is slow. Which settings help most during the load?",
    ["refresh_interval=1s, replicas=2", "refresh_interval=-1 and number_of_replicas=0 during load, restore after; use _bulk with ~5–15 MB requests",
     "Force merge after every bulk", "Index docs one by one with refresh=true"],
    1, "Refreshes create segments; replicas double indexing work. Turn both down for the load, then restore and let replicas recover from primaries.", t=25, d=2),

mcq("d4-16", "opensearch", "Shard sizing",
    "AWS guidance for OpenSearch shard size is roughly:",
    ["1–2 GB", "10–30 GB for search-heavy, 30–50 GB for logs/write-heavy", "200 GB", "As many shards as nodes × 10"],
    1, "Too many small shards waste heap/cluster-state; huge shards slow recovery. Also watch shards per GiB of JVM heap.", t=15, d=2),

mcq("d4-17", "opensearch", "HNSW knobs",
    "In a k-NN HNSW index, raising `ef_search` mainly…",
    ["Reduces memory", "Improves recall at the cost of query latency", "Speeds up indexing", "Changes the vector dimension"],
    1, "`m` and `ef_construction` affect graph build (memory, index time, recall ceiling); `ef_search` trades query latency for recall. Measure recall@k against exact search.", t=20, d=2),

short("d4-18", "opensearch", "Hybrid score normalisation",
    "BM25 scores range 0–40, cosine k-NN scores 0–1. How do you combine them in OpenSearch hybrid search so neither dominates?",
    """
    Use a `hybrid` query with a search pipeline containing the `normalization-processor`: normalize each sub-query's scores (e.g. `min_max` or `l2`), then combine (`arithmetic_mean` with weights like [0.3, 0.7], or `harmonic_mean`/`geometric_mean`). Newer versions also offer RRF (rank-based) which avoids score scales entirely.
    Tune weights offline against a judged query set (nDCG@10 / recall@k), not by eyeballing.
    """,
    ["Hybrid query + search pipeline", "Normalization technique named", "Weighted combination",
     "Mentions RRF as rank-based alternative", "Offline evaluation to tune"], t=120, d=3),

decision("d4-19", "aws", "Exactly-once-ish consumer",
    "SNS → SQS → worker writes a ledger entry. Duplicates appear a few times a day. Fix?",
    ["Switch to FIFO everywhere",
     "Dedupe at the consumer: conditional put of the message/event ID (`attribute_not_exists(pk)`) in the same write as the ledger entry, or a unique constraint",
     "Lower the visibility timeout",
     "Delete messages before processing"],
    1, "At-least-once delivery is the contract; idempotency at the sink is the fix. FIFO dedup only covers 5 minutes and one queue.",
    ["Accepts at-least-once", "Idempotent sink keyed by event ID", "Atomic with the business write"], t=60),

lab("d4-20", "aws", "Queue + DLQ in under 3 minutes",
    f"""Against the local AWS emulator, create `orders-dlq` and `orders` where `orders` redrives to the DLQ after 3 receives and has a 120s visibility timeout. Use the CLI only, from memory.
    Shortcut: `alias awsl='{EP}'`.""",
    f"""
    {EP} sqs get-queue-attributes --queue-url {QORD} --attribute-names RedrivePolicy VisibilityTimeout
    # expect maxReceiveCount 3 and the DLQ ARN, VisibilityTimeout 120
    """,
    ["DLQ created first", "Got the DLQ ARN", "RedrivePolicy JSON correct", "VisibilityTimeout 120", "Under 3 minutes"], t=180,
    model=f"""
    {EP} sqs create-queue --queue-name orders-dlq
    DLQ_ARN=$({EP} sqs get-queue-attributes --queue-url {QDLQ} --attribute-names QueueArn --query Attributes.QueueArn --output text)
    cat > attrs.json <<EOF
    {{"VisibilityTimeout":"120","RedrivePolicy":"{{\\"deadLetterTargetArn\\":\\"$DLQ_ARN\\",\\"maxReceiveCount\\":\\"3\\"}}"}}
    EOF
    {EP} sqs create-queue --queue-name orders --attributes file://attrs.json
    """),

lab("d4-21", "aws", "Prove the DLQ works",
    """Send one message to `orders`, receive it 4 times *without deleting* (use `--visibility-timeout 0` on receive to skip waiting), then show it in `orders-dlq`.""",
    f"""
    {EP} sqs receive-message --queue-url {QDLQ}
    """,
    ["Understood receives drive redrive (not errors)", "Message visible in DLQ"], t=180,
    model=f"""
    Q={QORD}
    {EP} sqs send-message --queue-url $Q --message-body poison
    for i in 1 2 3 4; do {EP} sqs receive-message --queue-url $Q --visibility-timeout 0; done
    """),

lab("d4-22", "aws", "Idempotent writes with DynamoDB",
    """Create table `ledger` (PK `event_id` string, on-demand). Put item `evt-1` with `attribute_not_exists(event_id)`; run the same put again and observe the failure. That failure *is* your dedupe signal.""",
    f"""
    {EP} dynamodb put-item --table-name ledger --item '{{"event_id":{{"S":"evt-1"}},"amount":{{"N":"10"}}}}' --condition-expression 'attribute_not_exists(event_id)'
    # second run must fail with ConditionalCheckFailedException
    """,
    ["Table with correct key schema", "Conditional put", "Saw ConditionalCheckFailedException", "Can explain how a consumer treats it as 'already done'"], t=300,
    model=f"""
    {EP} dynamodb create-table --table-name ledger --attribute-definitions AttributeName=event_id,AttributeType=S --key-schema AttributeName=event_id,KeyType=HASH --billing-mode PAY_PER_REQUEST
    """),

lab("d4-23", "aws", "S3 versioning + presigned URL",
    """Create bucket `reports`, enable versioning, upload `a.txt` twice with different content, list both versions, then generate a 5-minute presigned GET URL and fetch it with curl.""",
    f"""
    {EP} s3api list-object-versions --bucket reports --prefix a.txt --query 'Versions[].VersionId'
    curl -s "$( {EP} s3 presign s3://reports/a.txt --expires-in 300 )"
    """,
    ["Versioning enabled", "Two versions listed", "Presigned URL works"], t=300,
    model=f"""
    {EP} s3 mb s3://reports
    {EP} s3api put-bucket-versioning --bucket reports --versioning-configuration Status=Enabled
    echo v1 > a.txt && {EP} s3 cp a.txt s3://reports/a.txt
    echo v2 > a.txt && {EP} s3 cp a.txt s3://reports/a.txt
    """),

review("d4-24", "review", "MR: ingest pipeline", "aws-ingest-pipeline",
    "Open `drills/aws-ingest-pipeline` MR in GitLab and review. Tick what you caught.",
    ["Message deleted before processing",
     "Visibility timeout shorter than processing time",
     "No DLQ / redrive policy",
     "boto3 client created per message",
     "Wildcard IAM policy",
     "DynamoDB Scan in the hot path",
     "Hard-coded credentials / region",
     "No retry backoff on throttling"],
    "All present. Delete-before-process + no DLQ means silent data loss.", t=900),

mcq("d4-25", "systems", "Why jitter?",
    "Why add jitter to exponential backoff?",
    ["To make retries faster", "To spread retries of many clients so they don't hit the recovering service in synchronised waves",
     "AWS requires it", "To reduce log volume"],
    1, "Without jitter, all clients that failed together retry together (thundering herd). 'Full jitter' = random(0, base·2^n).", t=15, d=1),

mcq("d4-26", "aws", "Lambda in a VPC can't reach S3",
    "A Lambda in private subnets (no NAT) times out calling S3 and DynamoDB. Cheapest fix?",
    ["Public IP on the Lambda", "Gateway VPC endpoints for S3 and DynamoDB (route-table based, no hourly charge)",
     "Interface endpoints for both", "Move Lambda to a public subnet"],
    1, "Gateway endpoints exist only for S3 and DynamoDB and are free; other services need interface endpoints or a NAT gateway.", t=20, d=2),
]
