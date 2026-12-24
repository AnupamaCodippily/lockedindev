from common import *

DAY = 9
THEME = "AWS networking, events and OpenSearch queries"

EP = "aws --endpoint-url http://localhost:4566 --region us-east-1"

ITEMS = [
mcq("d9-01", "aws", "Security group vs NACL",
    "Inbound 443 is allowed in both the security group and the network ACL, but clients time out. The NACL has no outbound allow rule. Why does that matter?",
    ["Security groups inherit the NACL's outbound rules", "NACLs are stateless, so replies need their own rule",
     "NACLs are evaluated after the instance replies", "Outbound NACL rules control DNS for the subnet"],
    1, "Security groups are stateful, so return traffic is allowed automatically. A NACL needs an outbound rule for the ephemeral ports (1024-65535).", t=20, d=2),

mcq("d9-02", "aws", "What makes a subnet public",
    "What makes a subnet 'public'?",
    ["Its instances have public IP addresses", "Its route table sends 0.0.0.0/0 to an internet gateway",
     "Its NACL allows inbound traffic from 0.0.0.0/0", "It has a NAT gateway inside it"],
    1, "It's purely routing. An instance still needs a public IP and an open security group to be reachable. The NAT gateway lives in a public subnet to serve private ones.", t=15, d=1),

mcq("d9-03", "aws", "Cross-account access",
    "A role in account A must read a bucket in account B. The role's policy allows `s3:GetObject`. What else is needed?",
    ["Nothing, because identity policies cover any ARN", "The bucket policy in B must allow the role",
     "The bucket must be made public with a condition", "An SCP in B that allows account A"],
    1, "Within one account, either policy can grant access. Across accounts, both sides must allow. With SSE-KMS, the key policy must allow the role as well.", t=20, d=2),

mcq("d9-04", "aws", "Confused deputy",
    "A SaaS vendor assumes a role in your account. What does requiring `sts:ExternalId` prevent?",
    ["The vendor's stolen keys being used from another IP", "Another customer tricking the vendor into using your role",
     "The vendor holding the session for over an hour", "The vendor chaining into other roles in your account"],
    1, "Another customer could give the vendor your role ARN. A unique external ID per customer, checked in your trust policy, makes that attempt fail.", t=30, d=3),

mcq("d9-05", "aws", "API Gateway 504",
    "A REST API returns 504 after 29 seconds, but the Lambda finishes successfully at 45 seconds. Best design fix?",
    ["Raise the Lambda timeout to 60 seconds", "Return 202 with a job ID and process asynchronously",
     "Add provisioned concurrency to the function", "Retry the call from the client on 504"],
    1, "The integration timeout defaults to 29 s, whatever Lambda does. (Regional REST APIs can request a higher quota, but holding connections open is still fragile.) Client retries would start duplicate work.", t=25, d=2),

mcq("d9-06", "aws", "EventBridge or SQS",
    "OrderPlaced must reach four teams' services, each filtering on different fields, with more teams to come. What do producers publish to?",
    ["One SQS queue that all four services poll", "An EventBridge bus with a rule per consumer",
     "Four SQS queues, written by the producer", "A Kinesis stream with four shards"],
    1, "Consumers add their own rules without the producer changing. Usually each rule targets that team's SQS queue for buffering. One shared queue would deliver each message to only one consumer.", t=25, d=2),

mcq("d9-07", "aws", "Kinesis ordering",
    "In Kinesis Data Streams, records are ordered within what scope?",
    ["The whole stream", "A shard", "A consumer group", "A 24-hour retention window"],
    1, "The partition key picks the shard. Same key, same shard, ordered. A resharding needs care: consumers must finish the parent shard before its children (the KCL handles this).", t=12, d=1),

mcq("d9-08", "aws", "DynamoDB filter cost",
    "A Query reads 1 MB of items and a FilterExpression keeps 3 of them. What do you pay for?",
    ["The 3 returned items", "All the items read", "The 3 items plus one unit per filtered page", "Nothing extra, as filters run on an index"],
    1, "Filters apply after the read. Put the condition into the key schema or a (sparse) GSI. The 1 MB page limit also applies before filtering, so pages can come back empty.", t=20, d=2),

mcq("d9-09", "aws", "RDS Multi-AZ",
    "You enable RDS Multi-AZ with a single standby instance. What do you gain?",
    ["Read scaling from the standby", "Automatic failover to a synchronous copy",
     "A backup that survives accidental deletes", "Lower write latency across both zones"],
    1, "That standby isn't readable; use read replicas (asynchronous) for reads. (The Multi-AZ *cluster* option has two readable standbys.) A bad DELETE replicates at once, so you still need backups.", t=20, d=1),

mcq("d9-10", "aws", "Lambda and RDS connections",
    "Traffic spikes to 800 concurrent Lambdas and Postgres refuses connections. Best structural fix?",
    ["Open and close the connection in each invocation", "Put RDS Proxy between them",
     "Set the pool size to 10 in each function", "Raise max_connections to 5000"],
    1, "Each execution environment holds its own connection, so pools inside Lambda don't share. RDS Proxy multiplexes. Session state (such as SET) can pin connections, so check for that. Reserved concurrency is a useful cap too.", t=20, d=2),

mcq("d9-11", "aws", "ALB 502 after idle",
    "An ALB occasionally returns 502 on reused connections. The ALB idle timeout is 60s and the Node app's keep-alive timeout is 5s. Fix?",
    ["Lower the ALB idle timeout to 1 second", "Make the app's keep-alive longer than 60s",
     "Turn off cross-zone load balancing", "Raise the target group's deregistration delay"],
    1, "The app closes an idle connection just as the ALB sends a request on it. The backend must always outlive the load balancer's idle timeout.", t=25, d=3),

mcq("d9-12", "aws", "SNS to SQS body",
    "An SQS consumer subscribed to an SNS topic fails to parse the message: your JSON is a string inside a `Message` field. Which subscription setting removes the wrapper?",
    ["FilterPolicyScope=MessageBody", "RawMessageDelivery=true", "ContentBasedDeduplication=true", "RedrivePolicy with the raw flag"],
    1, "By default SNS wraps the payload in its own envelope. Raw delivery passes the body as is, and maps SNS message attributes to SQS ones.", t=15, d=2),

mcq("d9-13", "opensearch", "match vs term",
    "`term: { title: \"Running Shoes\" }` on a `text` field returns nothing, though the document exists. Why?",
    ["term queries only support numbers and dates", "The indexed tokens were analysed; the term query wasn't",
     "Title fields need `fielddata: true` for term", "term queries need the exact document ID"],
    1, "The index holds `running` and `shoes` in lower case. `term` looks for the exact token `Running Shoes`. Use `match` on text, or `term` on a `keyword` sub-field.", t=20, d=1),

mcq("d9-14", "opensearch", "Filter context",
    "Why put `status: active` in the `filter` clause of a bool query rather than `must`?",
    ["Filters run after scoring, on fewer documents", "It skips scoring and can be cached",
     "must clauses cannot use keyword fields", "Filters are applied on the coordinating node"],
    1, "Yes/no conditions don't affect relevance, so scoring them is wasted work and also distorts the scores.", t=15, d=1),

mcq("d9-15", "opensearch", "Deep pagination",
    "`from: 50000, size: 20` is rejected. What should an infinite-scroll UI use?",
    ["Raise index.max_result_window to 1,000,000", "search_after with a unique tiebreaker sort",
     "The scroll API, opened per user", "Several requests in parallel with smaller offsets"],
    1, "With from/size, each shard builds and sends from+size hits. `search_after` (with a point in time for a stable view) resumes from the last sort value. Scroll holds resources and suits exports.", t=25, d=2),

mcq("d9-16", "opensearch", "Mapping explosion",
    "Customers send arbitrary JSON attributes that you index with dynamic mapping. The cluster manager slows and mappings reach thousands of fields. Best fix?",
    ["Increase index.mapping.total_fields.limit", "Store the attributes in one `flat_object` field",
     "Give each customer their own index", "Turn on the `eager_global_ordinals` setting"],
    1, "Every new field grows the cluster state sent to all nodes. `flat_object` keeps the whole object under one mapping and still allows exact matches. An array of nested name/value pairs also works.", t=30, d=3),

mcq("d9-17", "opensearch", "Filtered vector search",
    "A k-NN query with k=10 plus a `post_filter` on tenant often returns 1-2 results. Why?",
    ["ef_search is too high for that tenant", "The filter removes neighbours after the top 10 were chosen",
     "HNSW cannot store the tenant field", "The vectors aren't normalised for each tenant"],
    1, "Use the engine's efficient filtering (a `filter` inside the `knn` clause on Lucene or Faiss), which applies the filter during the search. For very small tenants, exact scoring is fine.", t=25, d=3),

bug("d9-18", "aws", "Terraform review",
    "Click the lines you'd refuse to approve for production.",
    """
    resource "aws_security_group" "db" {
      ingress {
        from_port   = 5432
        to_port     = 5432
        protocol    = "tcp"
        cidr_blocks = ["0.0.0.0/0"]
      }
    }

    resource "aws_db_instance" "main" {
      engine                  = "postgres"
      instance_class          = "db.r6g.large"
      allocated_storage       = 200
      username                = "admin_user"
      password                = "Winter2026!"
      publicly_accessible     = true
      storage_encrypted       = false
      backup_retention_period = 0
      skip_final_snapshot     = true
      vpc_security_group_ids  = [aws_security_group.db.id]
    }
    """, "hcl", ['cidr_blocks = ["0.0.0.0/0"]', "Winter2026!", "publicly_accessible     = true", "storage_encrypted       = false",
                 ["backup_retention_period = 0", "skip_final_snapshot     = true"]],
    """The database is open to the internet twice over: the security group and `publicly_accessible`. Reference the app's security group instead. The password sits in git and in state: use `manage_master_user_password`. Encryption can't be switched on in place later; it needs a snapshot copy and restore. Zero retention disables automated backups and point-in-time recovery, and skipping the final snapshot makes a destroy unrecoverable.""", t=60, d=2),

bug("d9-19", "aws", "Trust policy",
    "GitHub Actions deploys using this role. Click the lines that let the wrong people in.",
    """
    {
      "Version": "2012-10-17",
      "Statement": [
        {
          "Effect": "Allow",
          "Principal": { "Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com" },
          "Action": "sts:AssumeRoleWithWebIdentity",
          "Condition": {
            "StringLike": {
              "token.actions.githubusercontent.com:sub": "repo:*"
            }
          }
        },
        {
          "Effect": "Allow",
          "Principal": { "AWS": "*" },
          "Action": "sts:AssumeRole"
        }
      ]
    }
    """, "json", ['"repo:*"', '"AWS": "*"'],
    """`repo:*` matches every repository on GitHub, so any workflow anywhere can assume your role. Pin it: `repo:my-org/my-repo:ref:refs/heads/main`, and check `aud` is `sts.amazonaws.com`. The second statement lets any AWS principal with sts:AssumeRole permission in their own account take the role.""", t=60, d=3),

bug("d9-20", "aws", "Lambda handler",
    "An SQS-triggered Lambda. Click the lines that cause lost messages, duplicates or slow runs.",
    """
    import json, boto3

    def handler(event, context):
        table = boto3.resource("dynamodb").Table("balances")
        for record in event["Records"]:
            try:
                msg = json.loads(record["body"])
                table.update_item(
                    Key={"account": msg["account"]},
                    UpdateExpression="ADD balance :amt",
                    ExpressionAttributeValues={":amt": msg["amount"]},
                )
            except Exception as e:
                print("failed", e)
        return {"statusCode": 200}
    """, "python", ["boto3.resource(", ["table.update_item(", "ADD balance"], ["except Exception", 'print("failed", e)', '"statusCode": 200']],
    """The client is built on every invocation: move it to module scope so warm starts reuse it. `ADD` isn't idempotent, and SQS can deliver twice: record the message ID in a transaction with the update. Swallowing the exception tells Lambda the batch succeeded, so failed messages are deleted: return `batchItemFailures` with ReportBatchItemFailures on.""", t=60, d=2),

bug("d9-21", "opensearch", "Slow product search",
    "This query is slow and ranks badly. Click the clauses responsible.",
    """
    {
      "from": 9000,
      "size": 50,
      "track_total_hits": true,
      "query": {
        "bool": {
          "must": [
            { "wildcard": { "name.keyword": "*shoe*" } },
            { "term": { "in_stock": true } },
            { "range": { "updated_at": { "gte": "now-30d" } } }
          ]
        }
      }
    }
    """, "json", ['"from": 9000', "wildcard", ["in_stock", "updated_at"]],
    """Deep `from` makes every shard collect 9,050 hits: use `search_after`. A leading wildcard scans every term in the field, and wildcards score constantly, so there's no useful ranking: use `match` on an analysed or n-gram field. The stock and date conditions belong in `filter`; rounding to `now-30d/d` also makes that filter cacheable. `track_total_hits: true` adds cost as well, so cap it if the UI doesn't need an exact count.""", t=60, d=2),

decision("d9-22", "aws", "Lambda or Fargate",
    "A service handles a steady 400 requests/s all day, at about 80 ms each, with a 300 MB ML library and a p99 target of 150 ms. Which compute?",
    ["Lambda with provisioned concurrency", "Fargate (or ECS on EC2) behind an ALB",
     "Lambda with SnapStart and more memory", "Step Functions Express with parallel branches"],
    1, "Steady load means you pay for constant use either way, and always-on containers are normally cheaper there, with no cold starts loading a large library. Lambda wins on spiky or low traffic.",
    ["Traffic shape drives the choice", "Cold-start cost of the library", "Rough cost comparison", "Says when Lambda would win"], t=60),

decision("d9-23", "aws", "Regional outage plan",
    "Leadership wants to survive losing a region. The business accepts 1 hour of downtime and 5 minutes of data loss. Budget is tight. What do you build?",
    ["Active-active in two regions with global tables", "Pilot light: replicated data, minimal compute, rehearsed failover",
     "Nightly backups copied to a second region", "Multi-AZ everywhere within the current region"],
    1, "RPO 5 min rules out nightly backups, and Multi-AZ doesn't cover a region. RTO 1 h doesn't justify active-active's cost and conflict handling. Pilot light works only if you practise it and the infrastructure is code.",
    ["Maps options to RTO and RPO", "Continuous data replication", "Infrastructure as code", "Regular failover drills", "DNS and quota prep"], t=75, d=3),

decision("d9-24", "opensearch", "Relevance complaints",
    "Support says 'search is bad'. A colleague wants to add vector search right away. What do you do first?",
    ["Add vectors, since semantic search covers most complaints", "Build a judged query set from logs and measure",
     "Boost the title field and see if complaints drop", "Move to a managed search vendor with better defaults"],
    1, "Without a baseline you can't tell whether any change helps. Mining zero-result and low-click queries often shows cheap fixes: synonyms, analysers, stock filters. Vectors then compete on the same metric.",
    ["Judgement list from real queries", "Metric such as NDCG or MRR", "Looks at zero-result queries", "Cheap lexical fixes first", "Online check afterwards"], t=60),

short("d9-25", "aws", "Private instance can't reach the internet",
    "An EC2 instance in a private subnet can't `curl https://pypi.org`. List what you check, in order.",
    """
    1. DNS: does the name resolve? (VPC DNS support on, resolver reachable.) A timeout and a resolution failure are different problems.
    2. Route table for this subnet: 0.0.0.0/0 to a NAT gateway? Is the subnet associated with the table you think it is?
    3. NAT gateway: available, in a public subnet whose own route table points to an internet gateway, with an Elastic IP.
    4. Security group egress on the instance: 443 allowed.
    5. NACLs on both subnets: outbound 443, inbound ephemeral ports 1024-65535.
    6. Evidence: Reachability Analyzer, or flow logs (REJECT, or no reply).
    7. The host: proxy variables, local firewall.
    """,
    ["DNS vs connection failure", "Default route to NAT", "NAT sits in a public subnet with an IGW route", "SG egress", "NACL ephemeral ports", "Flow logs or Reachability Analyzer"], t=150),

short("d9-26", "opensearch", "Cluster is yellow, then red",
    "Explain yellow and red cluster health, and your first steps when a cluster goes red.",
    """
    Yellow: all primaries are assigned, at least one replica isn't. Data is available, redundancy is reduced. Red: at least one primary is unassigned, so some data is unavailable and writes to it fail.
    1. `GET _cluster/health?level=indices` to find which indices are red.
    2. `GET _cluster/allocation/explain` gives the reason in words.
    3. Common causes: a node left (OOM, disk failure), disk watermarks exceeded, allocation filters, a corrupt shard.
    4. If a node dropped, bring it back first: its shard copy is the best data.
    5. If disk: free space or add nodes, then retry with `POST _cluster/reroute?retry_failed=true`.
    6. No copy left: restore that index from a snapshot. `allocate_stale_primary` / `allocate_empty_primary` accept data loss, so they come last.
    """,
    ["Yellow = replicas, red = primaries", "Uses allocation/explain", "Checks nodes and disk watermarks", "Recovers the lost node before forcing anything", "Snapshot restore", "Knows forced allocation loses data"], t=150),

config("d9-27", "aws", "Least-privilege worker policy",
    "Write an IAM policy for a worker that: consumes from the SQS queue `ingest` (us-east-1, account 123456789012), reads objects under `raw/` in bucket `acme-docs`, and puts items into the DynamoDB table `summaries`. Nothing more.",
    """
    {
      "Version": "2012-10-17",
      "Statement": [
        {
          "Sid": "ConsumeQueue",
          "Effect": "Allow",
          "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:ChangeMessageVisibility", "sqs:GetQueueAttributes"],
          "Resource": "arn:aws:sqs:us-east-1:123456789012:ingest"
        },
        {
          "Sid": "ReadRaw",
          "Effect": "Allow",
          "Action": "s3:GetObject",
          "Resource": "arn:aws:s3:::acme-docs/raw/*"
        },
        {
          "Sid": "WriteSummaries",
          "Effect": "Allow",
          "Action": "dynamodb:PutItem",
          "Resource": "arn:aws:dynamodb:us-east-1:123456789012:table/summaries"
        }
      ]
    }
    """,
    ["Receive and Delete on the one queue", "Remembers ChangeMessageVisibility", "Object ARN with the raw/ prefix, not the bucket ARN", "PutItem on the one table",
     "No wildcard actions or resources", "Can say when kms:Decrypt would also be needed"], t=240),

review("d9-28", "review", "MR: Terraform web stack", "terraform-web-stack",
    "Open the `drills/terraform-web-stack` MR. It creates the first production environment. Review it as if you'll be on call for it.",
    ["State kept locally, with no remote backend or locking",
     "SSH open to 0.0.0.0/0",
     "S3 bucket for customer files is publicly readable",
     "RDS password hard-coded",
     "Single AZ, for both the database and the instance",
     "No deletion protection, and the final snapshot is skipped",
     "EC2 instance role has AdministratorAccess",
     "IMDSv1 still allowed (http_tokens optional)",
     "AMI chosen by most_recent with no owner filter"],
    "All present. The AMI lookup is easy to miss: without an owner filter, anyone can publish a matching image name and you'd boot it, with an admin role attached.", t=900),

review("d9-29", "review", "MR: search API", "opensearch-query-api",
    "Open the `drills/opensearch-query-api` MR. It adds multi-tenant product search. Review it.",
    ["Tenant ID comes from a query parameter, so tenants can read each other's data",
     "User input goes straight into query_string",
     "Unbounded size and from (deep paging)",
     "Tenant filter applied as post_filter, after k-NN picks its results",
     "Conditions scored in `must` rather than `filter`",
     "Raw OpenSearch error returned to the client",
     "TLS verification off and admin credentials in code",
     "refresh called after every index operation",
     "No request timeout, so a slow cluster ties up the API"],
    "All present. The tenant parameter is the one that ends up in a breach notice: take the tenant from the authenticated session. `query_string` also lets users name any field and send very expensive regexes.", t=900),

lab("d9-30", "aws", "Fan-out with SNS and SQS",
    f"""Against the local emulator, create topic `orders-topic` and queues `billing` and `shipping`. Subscribe both with raw delivery, and make `shipping` receive only messages whose attribute `type` is `physical`. Publish one `digital` and one `physical` message.
    Shortcut: `alias awsl='{EP}'`.""",
    f"""
    {EP} sqs get-queue-attributes --queue-url $BQ --attribute-names ApproximateNumberOfMessages   # 2
    {EP} sqs get-queue-attributes --queue-url $SQ --attribute-names ApproximateNumberOfMessages   # 1
    """,
    ["Both subscriptions created", "Raw delivery on", "Filter policy on shipping only", "Counts are 2 and 1", "Knows real AWS also needs a queue policy allowing the topic"], t=420,
    model=f"""
    T=$({EP} sns create-topic --name orders-topic --query TopicArn --output text)
    BQ=$({EP} sqs create-queue --queue-name billing --query QueueUrl --output text)
    SQ=$({EP} sqs create-queue --queue-name shipping --query QueueUrl --output text)
    BA=$({EP} sqs get-queue-attributes --queue-url $BQ --attribute-names QueueArn --query Attributes.QueueArn --output text)
    SA=$({EP} sqs get-queue-attributes --queue-url $SQ --attribute-names QueueArn --query Attributes.QueueArn --output text)
    {EP} sns subscribe --topic-arn $T --protocol sqs --notification-endpoint $BA --attributes RawMessageDelivery=true
    {EP} sns subscribe --topic-arn $T --protocol sqs --notification-endpoint $SA --attributes '{{"RawMessageDelivery":"true","FilterPolicy":"{{\\"type\\":[\\"physical\\"]}}"}}'
    for K in digital physical; do
      {EP} sns publish --topic-arn $T --message "$K order" --message-attributes "{{\\"type\\":{{\\"DataType\\":\\"String\\",\\"StringValue\\":\\"$K\\"}}}}"
    done
    """),

lab("d9-31", "aws", "Optimistic locking in DynamoDB",
    """Create table `carts` (string key `id`). Put cart `c1` with `version` 1 and `total` 10. Update the total to 25 only if the version is still 1, bumping it to 2. Then run the same update again and watch it fail.""",
    f"""
    {EP} dynamodb get-item --table-name carts --key '{{"id":{{"S":"c1"}}}}'
    # total 25, version 2; the second update failed with ConditionalCheckFailedException
    """,
    ["Condition checks the version", "Version bumped in the same update", "Second run rejected", "Can explain what the caller does next: re-read, re-apply, retry a limited number of times"], t=300,
    model=f"""
    {EP} dynamodb create-table --table-name carts --attribute-definitions AttributeName=id,AttributeType=S --key-schema AttributeName=id,KeyType=HASH --billing-mode PAY_PER_REQUEST
    {EP} dynamodb put-item --table-name carts --item '{{"id":{{"S":"c1"}},"version":{{"N":"1"}},"total":{{"N":"10"}}}}'
    {EP} dynamodb update-item --table-name carts --key '{{"id":{{"S":"c1"}}}}' --update-expression 'SET #t = :t, #v = :new' --condition-expression '#v = :old' --expression-attribute-names '{{"#t":"total","#v":"version"}}' --expression-attribute-values '{{":t":{{"N":"25"}},":new":{{"N":"2"}},":old":{{"N":"1"}}}}'
    """),
]
