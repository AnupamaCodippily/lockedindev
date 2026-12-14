# A reference "good" Dockerfile: pinned base, deps layer first, non-root, exec form.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
# kombu's redis transport imports `packaging`, which newer kombu releases
# no longer pull in, so install it explicitly.
RUN pip install --no-cache-dir "celery[redis]==5.4.0" "packaging>=24"
COPY tasks.py enqueue.py ./
RUN useradd --system --uid 10001 app
USER 10001
CMD ["sh", "-c", "exec celery -A tasks worker --loglevel=INFO --concurrency=1 $CELERY_ARGS"]
