"""Tiny Celery app for the prefetch-starvation drill (d3-21)."""
import os
import time

from celery import Celery

app = Celery("playground", broker=os.getenv("BROKER_URL", "redis://redis:6379/0"))
app.conf.task_acks_late = os.getenv("ACKS_LATE", "0") == "1"
app.conf.worker_hijack_root_logger = False


@app.task
def slow(enqueued_at: float) -> None:
    time.sleep(30)
    print(f"slow done  (waited {time.time() - enqueued_at - 30:5.1f}s before starting)", flush=True)


@app.task
def fast(n: int, enqueued_at: float) -> None:
    time.sleep(0.1)
    print(f"fast #{n:02d} done, end-to-end {time.time() - enqueued_at:5.1f}s", flush=True)
