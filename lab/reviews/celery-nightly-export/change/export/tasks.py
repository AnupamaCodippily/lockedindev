import logging
from datetime import datetime, timedelta

import redis
from celery.schedules import crontab

from . import sftp
from .celery_app import app
from .models import Customer

log = logging.getLogger(__name__)
r = redis.Redis(host="redis")

app.conf.beat_schedule = {
    "nightly-export": {"task": "export.tasks.nightly_export", "schedule": crontab(hour=1, minute=0)},
}


@app.task(bind=True, max_retries=None)
def nightly_export(self):
    if not r.setnx("export-lock", "1"):
        log.info("export already running")
        return "ok"

    yesterday = (datetime.now() - timedelta(days=1)).date()
    customers = [c for c in list(Customer.objects.all()) if c.created_at.date() == yesterday]
    try:
        for c in customers:
            line = f"{c.id},{c.name},{c.email},{c.phone},{c.date_of_birth}"
            log.info("exporting %s", line)
            sftp.append(f"/in/customers-{yesterday}.csv", line)
    except ConnectionError as e:
        r.delete("export-lock")
        raise self.retry(exc=e, countdown=0)
    except Exception as e:
        log.warning("export problem: %s", e)
    r.delete("export-lock")
    return "ok"
