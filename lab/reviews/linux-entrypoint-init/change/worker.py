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
