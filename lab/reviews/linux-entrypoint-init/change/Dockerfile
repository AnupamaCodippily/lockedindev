FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN chmod +x entrypoint.sh
HEALTHCHECK CMD grep -q entrypoint /proc/*/cmdline || exit 1
ENTRYPOINT ./entrypoint.sh
