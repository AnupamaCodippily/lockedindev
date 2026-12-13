from celery import Celery

app = Celery("billing", broker="redis://redis:6379/0", backend="redis://redis:6379/1")
app.conf.task_acks_late = True
# visibility_timeout left at default (1 hour)
