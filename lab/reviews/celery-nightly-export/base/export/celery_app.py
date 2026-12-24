from celery import Celery

app = Celery("export", broker="redis://redis:6379/0")
