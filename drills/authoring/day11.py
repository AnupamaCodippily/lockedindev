from common import *

DAY = 11
TRACK = "Linux systems"
THEME = "Processes, signals and PID 1"

ITEMS = [
mcq("d11-01", "linux", "fork and exec",
    "Your shell runs `ls`. Which pair of steps starts it?",
    ["exec creates a new process, then fork loads ls into it", "fork copies the shell, then exec replaces the copy with ls",
     "fork loads ls into the shell, then wait restores the shell", "The kernel starts ls directly from its inode"],
    1, "`fork` makes a child that is a copy of the caller. `execve` replaces the program inside an existing process and keeps its PID. The gap between the two is where the shell sets up redirects and pipes, and where a container runtime sets up isolation.", t=25, d=1),

mcq("d11-02", "linux", "What fork returns",
    "How many lines does this print?",
    ["1", "2", "3", "4"],
    3, "Each fork doubles the number of processes: 1, 2, 4. All four then run the print.", t=20, d=1,
    code="""
    import os
    os.fork()
    os.fork()
    print("hi", flush=True)
    """, lang="python"),

mcq("d11-03", "linux", "Copy-on-write",
    "A Redis process using 10 GB forks to write a snapshot. Why doesn't memory jump to 20 GB straight away?",
    ["The child starts out with an empty heap", "Parent and child share pages until one writes to them",
     "The kernel compresses the child's pages until they are first read", "fork only copies the stack and the registers"],
    1, "Pages are shared read-only, and a page is copied only when either side writes to it. A write-heavy workload during the snapshot can still push memory up a lot, so leave headroom.", t=20, d=2),

mcq("d11-04", "linux", "SIGTERM and SIGKILL",
    "What is the real difference between SIGTERM and SIGKILL?",
    ["SIGTERM stops one thread; SIGKILL stops all threads", "A process can handle or ignore SIGTERM, but never SIGKILL",
     "SIGKILL frees the process's memory; SIGTERM leaves it allocated", "SIGTERM needs the same user; SIGKILL always needs root"],
    1, "SIGTERM is a request, so the app can finish requests and flush data. SIGKILL is carried out by the kernel and the process never sees it. SIGSTOP can't be caught either. Memory is freed in both cases.", t=15, d=1),

mcq("d11-05", "linux", "Exit codes",
    "A shell reports exit status 143. What happened?",
    ["The command wasn't found", "The process was ended by SIGTERM", "The process was ended by SIGKILL", "The program called exit(143) after an error"],
    1, "Shells and Docker report 128 + signal number: 143 = 128+15 (SIGTERM), 137 = 128+9 (SIGKILL), 139 = 128+11 (SIGSEGV). 127 means not found and 126 means not executable.", t=15, d=1),

mcq("d11-06", "linux", "Why PID 1 is special",
    "A program with no SIGTERM handler runs as PID 1 in a container. `docker stop` sends SIGTERM. What happens?",
    ["It exits at once with code 143", "Nothing, until Docker sends SIGKILL 10 seconds later",
     "The kernel forwards the signal to its children", "The container restarts, because PID 1 received a signal it didn't expect"],
    1, "For PID 1 in a namespace, the kernel drops signals that have no handler installed, instead of applying the default action. The same program under any other PID would just die.", t=20, d=1),

mcq("d11-07", "linux", "Does exec fix it?",
    "The entrypoint is `sleep 100 & wait`, and `docker stop` takes 10 seconds. A colleague changes it to `exec sleep 100`. What does `docker stop` do now?",
    ["Stops at once, as sleep now gets the signal", "Still takes 10 seconds", "Fails, because sleep can't be PID 1", "Stops at once with exit code 0"],
    1, "`exec` makes sleep PID 1, so the signal reaches it, but sleep has no SIGTERM handler and the kernel drops the signal. `exec` fixes this only for programs that handle SIGTERM (nginx, the JVM, gunicorn). Otherwise use `--init`/tini or a trap.", t=30, d=3),

mcq("d11-08", "linux", "What a zombie is",
    "`ps` shows a process in state Z. What is it?",
    ["A process stuck waiting for a disk", "One that has exited but not yet been waited for",
     "One whose parent has died, leaving it running as an orphan", "A process stopped by a debugger or by Ctrl-Z"],
    1, "Only a process table entry remains, holding the exit status. `kill -9` does nothing because it's already dead. Fix the parent (it must call `wait`), or end the parent so that init adopts and reaps it.", t=20, d=1),

mcq("d11-09", "linux", "Orphans",
    "A process dies while its child is still running. Who becomes the child's parent?",
    ["The dead process's own parent, its grandparent", "PID 1 of its namespace, or a nearer subreaper", "Nobody: its PPID becomes 0", "The kernel kills the child as well"],
    1, "In a container that's your app, which probably never calls `wait` for children it didn't start. That's how zombies pile up, and why tini exists.", t=20, d=2),

mcq("d11-10", "linux", "When PID 1 exits",
    "PID 1 of a container exits while three background processes are still working. What happens to them?",
    ["They are adopted by the host's init", "The kernel sends them all SIGKILL", "They keep running until they finish", "They receive SIGTERM and a grace period"],
    1, "When a PID namespace loses its init, the kernel kills everything in it with no chance to clean up. So PID 1 must stop its children and wait for them before it exits.", t=20, d=2),

mcq("d11-11", "linux", "Unkillable process",
    "A process ignores even `kill -9` and shows state D. Why?",
    ["It has installed a SIGKILL handler", "It's stuck in an uninterruptible kernel call",
     "It belongs to another user's session", "It's a zombie, and its parent process is asleep"],
    1, "D is uninterruptible sleep: the signal stays pending until the call returns. Think of a hung NFS mount or a failing disk. Fix the IO, not the process. These tasks also count towards load average.", t=20, d=2),

mcq("d11-12", "linux", "High load, idle CPU",
    "Load average is 40 on an 8-core box, but the CPU is 90% idle. Most likely?",
    ["The load average is a stale 15-minute value", "Many tasks are blocked in uninterruptible IO",
     "The CPU governor has lowered the clock speed", "There are too many zombie processes"],
    1, "Linux load counts runnable tasks plus those in state D. Check with `ps -eo state,pid,wchan:30,comm | grep ^D`, then `iostat -x` or `/proc/pressure/io`.", t=25, d=2),

mcq("d11-13", "linux", "Ctrl-C and process groups",
    "You press Ctrl-C while `./run.sh` is running a Python child. Which processes get SIGINT?",
    ["Only the shell script", "Every process in the foreground group", "Only the most recent child", "The terminal emulator, which kills the script"],
    1, "The terminal driver signals the whole foreground process group. `kill <pid>` reaches only one process, which is why scripts that work with Ctrl-C can leave children behind under systemd or Docker. `kill -- -<pgid>` signals a group.", t=20, d=2),

mcq("d11-14", "linux", "SIGHUP for daemons",
    "`kill -HUP $(cat /run/nginx.pid)`: what does nginx do?",
    ["Exits, since the terminal hung up", "Reloads its configuration", "Rotates its logs and exits", "Dumps its worker state to the error log"],
    1, "SIGHUP's default action is to end the process, and originally meant that the terminal went away. Daemons have no terminal, so by convention they use it for reload. That's up to each program, so check before you send it.", t=12, d=1),

mcq("d11-15", "linux", "Deleted but still using space",
    "You delete a 40 GB log, but `df` shows no change and `du` can't find it. Why?",
    ["Deleted blocks are freed by a nightly job", "A process still holds the file open", "The file moved to the trash folder", "The journal keeps a copy until the next reboot"],
    1, "`rm` removes the name; the data goes only when the last open descriptor closes. Find it with `lsof +L1`. Restart or signal the process, or truncate it through `/proc/<pid>/fd/<n>`.", t=20, d=1),

mcq("d11-16", "linux", "Too many open files",
    "A service fails with EMFILE. `ulimit -n` in your SSH session says 65535. Why doesn't that settle it?",
    ["ulimit reports a value in kilobytes", "Limits belong to each process; the service has its own",
     "EMFILE is about disk inodes, not descriptors", "SSH sessions report the hard limit; services use the soft one"],
    1, "Look at `/proc/<pid>/limits` and count `/proc/<pid>/fd`. For systemd, set `LimitNOFILE=`. If the count only ever climbs, it's a leak, and a higher limit just delays the failure.", t=25, d=2),

bug("d11-17", "linux", "Entrypoint script",
    "This is a container's ENTRYPOINT. Shutdown takes 10 seconds, and a crashed app leaves the container running. Click the lines responsible.",
    """
    #!/bin/bash
    set -e

    envsubst < /etc/app/config.tmpl > /etc/app/config.yml

    java -jar /app/app.jar &
    tail -f /var/log/app/app.log
    """, "bash", ["java -jar /app/app.jar &", "tail -f"],
    """The JVM runs as a background child, so bash (PID 1) gets SIGTERM and never passes it on, and nothing notices when the JVM dies. `tail -f` keeps the container alive regardless. Log to stdout, and make the last line `exec java -jar /app/app.jar`. `exec` is enough here because the JVM installs its own SIGTERM handler.""", t=45, d=2),

bug("d11-18", "linux", "A small init",
    "This Python program is meant to run as PID 1, start the app and behave like tini. Click the lines that are wrong.",
    """
    import os, signal, sys

    child = os.fork()
    if child == 0:
        os.execvp(sys.argv[1], sys.argv[1:])

    def forward(num, frame):
        os.kill(child, signal.SIGKILL)

    signal.signal(signal.SIGTERM, forward)

    os.waitpid(child, 0)
    sys.exit(0)
    """, "python", ["signal.SIGKILL", "os.waitpid(child, 0)", "sys.exit(0)"],
    """It turns a polite SIGTERM into SIGKILL, so the app can't clean up: forward `num`. It waits only for its own child, so adopted orphans stay zombies: loop on `os.wait()` until the child's PID comes back. It always exits 0, which hides crashes from the restart policy: pass on the child's status.""", t=60, d=3),

bug("d11-19", "linux", "Python worker shutdown",
    "Deploys leave half-processed jobs. Click the lines responsible.",
    """
    import signal, sys, subprocess

    def stop(num, frame):
        sys.exit(0)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGKILL, stop)

    while True:
        job = queue.get()
        queue.ack(job)
        subprocess.Popen(["convert", job.path, job.out])
    """, "python", ["sys.exit(0)", "signal.SIGKILL", "queue.ack(job)", "subprocess.Popen"],
    """The handler exits in the middle of a job: set a flag and leave the loop between jobs. Registering a SIGKILL handler raises OSError at startup, since it can't be caught. The job is acknowledged before the work is done, so an interruption loses it. `Popen` is never waited on: failures go unnoticed, and the children die with the container.""", t=60, d=2),

decision("d11-20", "linux", "Nginx plus app in one container",
    "A teammate wants nginx and a Python app in one container, started by a bash script. How do you respond?",
    ["Approve, if the script ends with `wait`", "Two containers sharing a pod or network, one process each",
     "Approve, with a cron job that restarts whichever process has died", "Run systemd in the container to manage both"],
    1, "With one main process per container, the platform sees crashes, restarts the right part, sends signals to the right place and separates logs and limits. If they really must share, use a proper supervisor (s6, supervisord) that forwards signals and reaps.",
    ["Failure visibility", "Signal handling", "Separate limits and logs", "Says when one container is acceptable"], t=60),

short("d11-21", "linux", "What happens when you type `ls | wc -l`",
    "Explain what the shell and kernel do from Enter to the next prompt. Name the system calls.",
    """
    1. The shell parses the line and calls `pipe()`, which gives a read end and a write end.
    2. It forks twice. Child 1 points stdout at the write end with `dup2`, child 2 points stdin at the read end, and each closes the pipe ends it doesn't need.
    3. Each child calls `execve`: the PID stays the same, the program is replaced, and descriptors 0-2 carry over.
    4. The shell closes both of its pipe ends. If it didn't, `wc` would never see end-of-file.
    5. ls writes and exits. The last write end closes, so wc reads EOF, prints and exits.
    6. The kernel sends SIGCHLD; the shell collects both with `waitpid` and shows the prompt. `$?` is the status of the last command, unless `pipefail` is set.
    """,
    ["pipe before fork", "fork per command", "dup2 to redirect descriptors", "exec keeps the PID and descriptors", "Unused pipe ends closed, so EOF works", "wait collects the exit status"], t=180),

short("d11-22", "linux", "Explain the 10-second stop",
    "`docker stop` always takes 10 seconds on your service. Explain why to a junior engineer, and list how you'd find the cause and fix it.",
    """
    `docker stop` sends SIGTERM to PID 1 in the container, waits 10 seconds, then sends SIGKILL. A full 10 seconds means PID 1 never acted on SIGTERM.
    Two different causes:
    a) PID 1 is a shell (shell-form CMD, or a script without `exec`). It got the signal and didn't pass it on.
    b) PID 1 is the app, but it has no SIGTERM handler, and the kernel doesn't apply default actions to PID 1.
    Find it: `docker exec <c> ps -ef` (or read `/proc/1/cmdline`). `SigCgt` in `/proc/1/status` shows which signals are caught.
    Fix (a): exec-form CMD, or `exec` in the script. Fix (b): handle SIGTERM, or run with `--init`. Exit code 137 turning into 143 or 0 confirms it.
    """,
    ["SIGTERM, wait, SIGKILL", "Cause a: a shell that doesn't forward", "Cause b: no handler, and PID 1 gets no defaults", "Checks what PID 1 is", "Right fix for each cause", "Confirms with timing or the exit code"], t=150),

config("d11-23", "linux", "Write a mini tini",
    "From memory, write a Python init that starts the command in `sys.argv[1:]`, forwards SIGTERM and SIGINT, reaps every child, and exits with the main child's status.",
    """
    import os, signal, sys

    child = os.fork()
    if child == 0:
        os.execvp(sys.argv[1], sys.argv[1:])

    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda num, _: os.kill(child, num))

    while True:
        pid, status = os.wait()              # also reaps adopted orphans
        if pid == child:
            code = os.waitstatus_to_exitcode(status)
            sys.exit(code if code >= 0 else 128 - code)   # -15 becomes 143
    """,
    ["fork, then exec in the child", "Forwards the signal it received", "Loops on wait for any child", "Stops only when the main child exits", "Turns death by signal into 128+N"], t=300, d=3),

review("d11-24", "review", "MR: container entrypoint", "linux-entrypoint-init",
    "Open the `drills/linux-entrypoint-init` MR. It packages a Python worker with a helper process. Think about what is PID 1, and what happens to signals and child processes.",
    ["Shell-form ENTRYPOINT (use exec form, so no extra shell sits in front)",
     "SIGTERM never reaches the worker: it's cut off in the middle of a job",
     "A crashed worker is hidden: the restart loop never gives up or exits",
     "The worker's children are never waited for (zombies)",
     "Jobs are marked done before the PDF is rendered",
     "The health check only proves that a process name exists",
     "stop_grace_period is shorter than a job takes",
     "`kill -9` in cleanup prevents a graceful finish",
     "ulimit raised to hide a descriptor leak (files are opened but never closed)"],
    "All present. The restart loop is the one that hurts at 3 am: the platform sees a healthy container while the worker crashes every second. A subtle one: `docker stop` is fast here, because bash reacts to SIGTERM when an EXIT trap is set. Fast isn't graceful: bash exits, and the kernel kills everything else in the namespace.", t=900),

lab("d11-25", "linux", "Reproduce the PID 1 bug",
    """Works in any Linux shell, including WSL2, without root or Docker. `unshare` gives your script its own PID namespace, just like a container.
    1. Create `a.sh` containing `sleep 100 & wait`. Run `unshare -Urpf --mount-proc --kill-child bash a.sh &`.
    2. Find the inner bash: `C=$(pgrep -P $!)`. Send `kill -TERM $C`. Is it still there?
    3. Predict, then test: does changing the script to `exec sleep 100` help?
    4. Fix it with a trap. Then fix it without touching the script, using the mini init you wrote earlier today.
    With Docker: `docker run -d --name t ubuntu bash -c 'sleep 100 & wait'`, then `time docker stop t`. Repeat with `--init`.""",
    """
    kill -0 $C && echo "still alive: SIGTERM was dropped"
    # original: alive.  exec sleep: also alive.  trap or init: gone within about 100 ms
    """,
    ["Saw SIGTERM ignored by PID 1", "Predicted the `exec sleep` result before running it", "Can explain why exec alone didn't help", "Fixed it with a trap", "Fixed it with an init"], t=600, d=2,
    model="""
    printf 'trap "exit 0" TERM\\nsleep 100 & wait\\n' > fixed.sh
    unshare -Urpf --mount-proc --kill-child bash fixed.sh &
    sleep 1; C=$(pgrep -P $!)
    kill -TERM $C; sleep 0.2
    kill -0 $C 2>/dev/null || echo "gone"

    # Why `& wait`? bash runs a trap only after the foreground command ends.
    # `wait` can be interrupted by a signal; a plain `sleep 100` can't.
    """),

lab("d11-26", "linux", "Make a zombie, then reap it",
    """In Python, fork a child that exits at once with status 3, and don't wait for it. Look at its state, try `kill -9`, then reap it and read its exit status.""",
    """
    ps -o pid,ppid,stat,comm -p <child pid>     # STAT starts with Z, both before and after kill -9
    """,
    ["Saw state Z", "kill -9 changed nothing", "Reaped it with waitpid", "Read back exit status 3"], t=240, d=1,
    model="""
    import os, subprocess, time
    pid = os.fork()
    if pid == 0:
        os._exit(3)
    time.sleep(0.2)
    subprocess.run(["ps", "-o", "pid,ppid,stat,comm", "-p", str(pid)])
    os.kill(pid, 9)
    time.sleep(0.2)
    subprocess.run(["ps", "-o", "pid,ppid,stat,comm", "-p", str(pid)])
    print(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]))
    """),
]
