"""MR scenarios for the Linux systems track (days 11-13). Run through reviews.py."""


def write_all(w, meta):
    s = "linux-entrypoint-init"
    meta(s, "Run the worker and its metrics helper in one container", "feat/entrypoint",
    """Packages the PDF worker 📦

    - `entrypoint.sh` starts the metrics helper and the worker, and restarts the worker if it crashes
    - cleans up on exit
    - raised the open-files limit, since we kept hitting 'too many open files' after a day or so

    Jobs take 20-40 seconds each. The container has been up for 3 days without a restart, so it's stable.""")
    w(s, "base", "README.md", "# pdf-worker\n\nTakes jobs from a queue and renders PDFs. A job that is interrupted has to be cleaned up by hand.\n")
    w(s, "base", "metrics_helper.py", "# exposes queue metrics on :9100\n")
    w(s, "change", "Dockerfile", """
        FROM python:3.12-slim
        WORKDIR /app
        COPY . .
        RUN chmod +x entrypoint.sh
        HEALTHCHECK CMD grep -q entrypoint /proc/*/cmdline || exit 1
        ENTRYPOINT ./entrypoint.sh
        """)
    w(s, "change", "entrypoint.sh", """
        #!/bin/bash

        cleanup() {
          kill -9 $(jobs -p)
        }
        trap cleanup EXIT

        python metrics_helper.py &

        while true; do
          python worker.py
          echo "worker stopped, restarting"
          sleep 1
        done

        exit 0
        """)
    w(s, "change", "worker.py", """
        import subprocess

        from jobs import next_job


        def main():
            while True:
                job = next_job()
                log = open(f"/var/log/jobs/{job.id}.log", "w")
                job.log = log
                RUNNING.append(job)
                subprocess.Popen(["wkhtmltopdf", job.url, job.output], stdout=log, stderr=log)
                job.mark_done()


        RUNNING = []

        if __name__ == "__main__":
            main()
        """)
    w(s, "change", "docker-compose.yml", """
        services:
          worker:
            build: .
            restart: unless-stopped
            stop_grace_period: 5s
            ulimits:
              nofile: 1048576
        """)

    s = "jvm-search-limits"
    meta(s, "Containerise search + gateway with resource limits", "feat/search-limits",
    """Puts the search node (JVM, Lucene) and the Node.js gateway into containers with proper limits.

    - search kept getting OOM-killed in testing, so I turned the killer off for it
    - gave the gateway 4 CPUs, because it was slow under load
    - the sysctl from the Elasticsearch docs is set at startup

    Host: 16 cores, 64 GB RAM, 8 GB swap.""")
    w(s, "base", "README.md", "# search\n\n`search-node` is a Lucene-based JVM service that mmaps its index. `gateway` is a single-process Express app.\n")
    w(s, "change", "docker-compose.yml", """
        services:
          search:
            build: ./search
            privileged: true
            mem_limit: 4g
            cpus: 2
            oom_kill_disable: true
            environment:
              JAVA_TOOL_OPTIONS: "-Xms4g -Xmx4g -XX:-UseContainerSupport"
              SEARCH_THREADS: "64"
              INDEX_THREADS: "64"
            volumes:
              - search-data:/data

          gateway:
            build: ./gateway
            mem_limit: 512m
            cpus: 4
            environment:
              NODE_OPTIONS: "--max-old-space-size=1024"
            command: ["node", "server.js"]
            ports:
              - "8080:8080"

        volumes:
          search-data:
        """)
    w(s, "change", "search/Dockerfile", """
        FROM eclipse-temurin:21-jre
        COPY search-node.jar /app/search-node.jar
        COPY start.sh /app/start.sh
        ENTRYPOINT ["/bin/bash", "/app/start.sh"]
        """)
    w(s, "change", "search/start.sh", """
        #!/bin/bash
        set -e
        sysctl -w vm.max_map_count=262144
        exec java -jar /app/search-node.jar
        """)
