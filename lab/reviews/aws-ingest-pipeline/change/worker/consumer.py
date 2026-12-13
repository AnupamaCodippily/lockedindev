import json
import time
import boto3

QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/123456789012/ingest-events"


def run():
    while True:
        sqs = boto3.client("sqs", region_name="us-east-1",
                           aws_access_key_id="AKIAIOSFODNN7EXAMPLE",
                           aws_secret_access_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY")
        resp = sqs.receive_message(QueueUrl=QUEUE_URL, MaxNumberOfMessages=10)
        for msg in resp.get("Messages", []):
            sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg["ReceiptHandle"])
            handle(json.loads(msg["Body"]))


def handle(event):
    s3 = boto3.client("s3")
    ddb = boto3.resource("dynamodb").Table("ingest-summaries")
    for rec in event["Records"]:
        bucket = rec["s3"]["bucket"]["name"]
        key = rec["s3"]["object"]["key"]
        body = s3.get_object(Bucket=bucket, Key=key)["Body"].read()
        # skip if we've seen this checksum before
        existing = ddb.scan(FilterExpression="checksum = :c",
                            ExpressionAttributeValues={":c": checksum(body)})
        if existing["Items"]:
            continue
        summary = enrich(body)   # ~2 minutes for big PDFs
        for attempt in range(5):
            try:
                ddb.put_item(Item={"key": key, "checksum": checksum(body), "summary": summary})
                break
            except Exception:
                time.sleep(0.1)
