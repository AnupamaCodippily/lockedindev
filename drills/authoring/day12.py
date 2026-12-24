from common import *

DAY = 12
TRACK = "Linux systems"
THEME = "Namespaces, cgroups and the OOM killer"

ITEMS = [
mcq("d12-01", "linux", "What a container is",
    "From the kernel's point of view, what is a running container?",
    ["A lightweight virtual machine with its own kernel", "Ordinary processes with restricted views and limits",
     "A chroot directory managed by the Docker daemon", "A single kernel object that groups an image and its state"],
    1, "The kernel has no 'container' object. A runtime combines namespaces (what you can see), cgroups (how much you can use), a root filesystem, and capabilities/seccomp (what you may do). `ps` on the host shows the processes.", t=20, d=1),

mcq("d12-02", "linux", "Namespaces or cgroups",
    "Which statement is right?",
    ["cgroups hide other processes; namespaces cap memory and CPU", "Namespaces limit what you see; cgroups limit what you use",
     "Both limit resources, at different levels", "Namespaces are the v2 replacement for cgroups"],
    1, "They're independent. You can have a PID namespace with no limits, or a memory limit with no isolation; systemd uses the second for every service.", t=12, d=1),

mcq("d12-03", "linux", "Counting namespaces",
    "Many guides list seven namespace types: pid, net, mnt, uts, ipc, user, cgroup. Which one was added in Linux 5.6?",
    ["disk", "time", "cpu", "syslog"],
    1, "Time namespaces give a container its own boot and monotonic clocks, useful for migrating it to another host. They don't change the wall clock. See them all in `/proc/self/ns`.", t=15, d=2),

mcq("d12-04", "linux", "Why unshare needs a fork",
    "A process calls `unshare(CLONE_NEWPID)`, then `getpid()`. What has changed?",
    ["It is now PID 1", "Nothing: only its future children enter the new namespace", "getpid() returns 0 until the process calls exec to load a new program", "Its PID is random in the new namespace"],
    1, "A process's PID never changes during its life. The first child it forks becomes PID 1 in the new namespace. That's why the command line tool has `--fork`.", t=20, d=2),

mcq("d12-05", "linux", "Why remount /proc",
    "Inside a new PID namespace, `ps aux` still lists every host process. Why?",
    ["ps uses an older syscall that ignores PID namespaces", "ps reads /proc, which is still the host's mount",
     "PID namespaces only hide processes from kill", "You need a user namespace as well"],
    1, "`/proc` shows the PID namespace it was mounted from. Mount a new one inside a new mount namespace. `unshare --mount-proc` does both.", t=20, d=1),

mcq("d12-06", "linux", "Root in a container",
    "By default (no user namespace), who is UID 0 inside a Docker container on the host?",
    ["An unprivileged user made by Docker", "UID 0, with fewer capabilities", "The user who ran docker run", "A UID from /etc/subuid"],
    1, "It is the real root user, held back by dropped capabilities, seccomp and namespaces. If it escapes, or a host directory is mounted, it acts as root. Run as non-root, or use user namespaces/rootless mode.", t=20, d=2),

mcq("d12-07", "linux", "Reading cpu.max",
    "`cat cpu.max` prints `50000 100000`. What does it mean?",
    ["Between 50% and 100% of all CPUs", "At most 50 ms of CPU time in each 100 ms period", "50,000 shares out of a total of 100,000", "Pinned to CPU 0, and allowed to run half of the time"],
    1, "That's half a CPU. The quota is shared by all threads in the group. `200000 100000` would be two CPUs; `max 100000` is unlimited.", t=20, d=1),

mcq("d12-08", "linux", "Limits and weights",
    "In Kubernetes, a CPU *request* and a CPU *limit* map to which cgroup v2 files?",
    ["cpu.max and cpu.weight", "cpu.weight and cpu.max", "cpu.stat and cpu.max", "cpuset.cpus and cpu.weight"],
    1, "Weight only matters when CPUs are contended: it's your share of what's there. `cpu.max` is a hard cap that applies even when the machine is idle.", t=20, d=2),

mcq("d12-09", "linux", "Proving throttling",
    "Which file tells you for certain that a container was CPU throttled?",
    ["/proc/loadavg", "cpu.stat, field nr_throttled", "cpu.pressure, field avg300", "/proc/<pid>/status, field State"],
    1, "`nr_throttled` counts the periods in which the group ran out of quota, and `throttled_usec` the time lost. CPU pressure also rises when neighbours compete with you, so it isn't proof on its own.", t=20, d=2),

mcq("d12-10", "linux", "memory.high or memory.max",
    "What happens when a cgroup goes over `memory.high`, while staying below `memory.max`?",
    ["The OOM killer runs at once", "Its processes are slowed and memory is reclaimed", "New allocations return NULL", "Nothing, apart from a warning line in the kernel log"],
    1, "`memory.high` is a soft ceiling: the kernel throttles and reclaims. `memory.max` is the hard one: if reclaim can't keep up, the OOM killer runs.", t=20, d=3),

mcq("d12-11", "linux", "Does page cache count?",
    "A container reads a 5 GB file with a 1 GB memory limit. What happens?",
    ["It is OOM-killed once 1 GB has been read", "Usage sits near 1 GB as old cache pages are dropped",
     "Page cache is charged to the host, so nothing changes", "Reads fail with ENOMEM after 1 GB"],
    1, "Page cache is charged to the cgroup, but clean pages can be reclaimed. So usage near the limit isn't a problem by itself: look at `anon` in `memory.stat`, or the working set.", t=25, d=2),

mcq("d12-12", "linux", "malloc that never fails",
    "A process allocates 2 GB under a 100 MB limit, and the allocation succeeds. When does it die?",
    ["At the next garbage collection", "When it writes to more pages than the limit allows", "When the allocation is freed", "After the kernel's 5-second OOM grace period"],
    1, "Allocation only reserves address space. Physical pages are charged on first touch. That's why the crash often appears far from the code that allocated.", t=20, d=2),

mcq("d12-13", "linux", "Exit code 0 after an OOM kill",
    "A container's bash script runs a Python job that gets OOM-killed. The script carries on and exits 0. What does the container's exit code show?",
    ["137, since something was OOM-killed", "0, as only PID 1's status counts", "143, passed up from the child", "1, the default for a killed child"],
    1, "The OOM killer picked the child, not PID 1. Look at `oom_kill` in `memory.events` or the kernel log. Use `set -e` or check the child's status. Setting `memory.oom.group` kills the whole group together.", t=25, d=3),

mcq("d12-14", "linux", "--memory without --memory-swap",
    "You test an OOM with `docker run --memory=100m`, but the program gets to about 200 MB before dying. Why?",
    ["The limit is only checked every few seconds", "Docker also allows the same amount of swap by default",
     "The first 100 MB belongs to the image layers", "The limit applies per process, and the container is running two"],
    1, "If only `--memory` is set and the host has swap, the container may use that much swap again. Set `--memory-swap` to the same value to turn swap off for the test.", t=25, d=2),

mcq("d12-15", "linux", "Who gets killed",
    "Inside one memory cgroup, how does the OOM killer mostly choose its victim?",
    ["The newest process", "The one using the most memory, adjusted by oom_score_adj", "The one whose allocation failed, along with all of its children", "PID 1, so that the container restarts"],
    1, "The process that triggered the OOM is often not the one killed. `oom_score_adj` runs from -1000 (never) to 1000.", t=20, d=1),

mcq("d12-16", "linux", "cpu_count in a container",
    "gunicorn uses `os.cpu_count() * 2 + 1` workers. The pod has a 1-CPU limit on a 64-core node. How many workers start?",
    ["3", "129", "2", "65"],
    1, "`os.cpu_count()` reports the machine, not the cgroup quota. 129 workers fight over one CPU and use 129 workers' memory. Set the count explicitly from the limit. The JVM, by contrast, reads the quota.", t=25, d=2),

bug("d12-17", "linux", "Container from scratch",
    "This should start a shell as PID 1 with its own hostname and process list, leaving the host untouched. Run as root, it doesn't. Click the lines that are wrong.",
    """
    import ctypes, os, subprocess
    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    NEWNS, NEWUTS, NEWPID = 0x00020000, 0x04000000, 0x20000000

    libc.unshare(NEWUTS | NEWPID)
    libc.sethostname(b"box", 3)
    subprocess.run(["mount", "-t", "proc", "proc", "/proc"])
    os.execvp("/bin/sh", ["/bin/sh"])
    """, "python", ["libc.unshare(NEWUTS | NEWPID)", '"mount", "-t", "proc"', "os.execvp"],
    """`NEWNS` is missing, so the mount lands on the host's `/proc`; the return value isn't checked either, so a failure goes unnoticed. The mount runs in a short-lived child that is PID 1 of the new namespace: once it exits, that namespace is dead. Also make mounts private first, or they propagate back. There's no `fork`, so the shell stays in the old PID namespace. The order is: unshare, fork, then mount and exec in the child.""", t=75, d=3),

bug("d12-18", "linux", "JVM pod sizing",
    "This Elasticsearch-style JVM pod gets OOMKilled and has latency spikes. Click the lines responsible.",
    """
    containers:
      - name: search
        image: registry.example.com/search:8.4.1
        env:
          - name: JAVA_TOOL_OPTIONS
            value: "-Xms4g -Xmx4g -XX:ActiveProcessorCount=16"
        resources:
          requests:
            cpu: "2"
            memory: 1Gi
          limits:
            cpu: "2"
            memory: 4Gi
    """, "yaml", ["-Xmx4g", [10, 13]],
    """A 4 GB heap in a 4 GB limit leaves nothing for metaspace, thread stacks, code cache and direct buffers, so the kernel kills it. `ActiveProcessorCount=16` sizes GC and pools for 16 CPUs against a quota of 2, which burns the quota and gets throttled. A 1 Gi request for a pod that always uses 4 lets the scheduler overcommit the node. Give it about twice the heap: Lucene needs the page cache.""", t=60, d=2),

bug("d12-19", "linux", "Memory monitor",
    "This script warns when a container nears its memory limit. It gives false alarms, and then misses real ones. Click the lines responsible.",
    """
    import os, psutil

    limit = psutil.virtual_memory().total

    def check(cg="/sys/fs/cgroup"):
        used = int(open(f"{cg}/memory.current").read())
        if used > 0.9 * limit:
            os.system("kill -9 1")
        return used / limit
    """, "python", ["psutil.virtual_memory().total", "memory.current", "kill -9 1"],
    """`virtual_memory()` reports the host's RAM: read `memory.max` (which may be the word `max`). `memory.current` includes reclaimable page cache, so it sits near the limit on any busy disk reader: use `anon` from `memory.stat`, or `memory.pressure`. And SIGKILL sent to PID 1 from inside its own namespace is ignored; it isn't a graceful restart anyway.""", t=60, d=3),

decision("d12-20", "linux", "CPU limits: keep or remove?",
    "Latency-sensitive pods are throttled while their nodes sit at 35% CPU. Every pod has CPU requests set properly. What do you change?",
    ["Double the CPU limit on every pod, and the requests to match", "Remove the CPU limit on these pods, and keep the requests",
     "Remove both the requests and the limits", "Move the pods to nodes with faster CPUs"],
    1, "Requests (weights) still protect the neighbours when the CPU is contended, and without a cap these pods can use idle CPU for bursts. Keep limits for untrusted or batch work, or where you need predictable cost. Memory is different: always limit it, since it can't be taken back.",
    ["Requests still give fairness", "Idle CPU is wasted by hard caps", "Memory limits stay", "Says when a CPU limit is right", "Checks nr_throttled before and after"], t=75, d=3),

short("d12-21", "linux", "Why -Xmx1g dies in a 1 GB container",
    "A service with `-Xmx1g` is OOMKilled in a container limited to 1 GB, and there's no OutOfMemoryError in the logs. Explain, and size it properly.",
    """
    `-Xmx` caps only the Java heap. The kernel counts all the memory the process touches: heap, metaspace, code cache, thread stacks (about 1 MB reserved per thread), direct buffers (Netty, Lucene), GC structures and malloc overhead.
    When the total passes the cgroup limit, the kernel sends SIGKILL. The JVM gets no chance to throw or log; OutOfMemoryError only happens when the JVM hits its own limit.
    Size it: container limit = heap + non-heap measured under load. A typical start is a heap of 50-75% of the limit (`-XX:MaxRAMPercentage`), and about 50% for Elasticsearch, which needs page cache.
    Measure with `-XX:NativeMemoryTracking=summary` and `jcmd <pid> VM.native_memory`. Cap direct memory with `-XX:MaxDirectMemorySize`.
    """,
    ["Heap is only part of the process", "Names three or more non-heap areas", "Kernel kill vs JVM error", "Heap as a share of the limit", "Measures with NMT", "Page cache for Lucene"], t=150),

short("d12-22", "linux", "Build a container, in words",
    "List the steps a container runtime takes between `docker run` and your process starting. Name the kernel feature behind each one.",
    """
    1. Prepare the root filesystem: stack the image layers read-only with a writable layer on top (OverlayFS).
    2. Create a cgroup and write the limits (`memory.max`, `cpu.max`, `pids.max`).
    3. Clone a process into new namespaces: pid, mnt, net, uts, ipc, cgroup, and maybe user.
    4. Network: create a veth pair, move one end into the net namespace, attach the other to a bridge, set the address and route.
    5. Inside: make mounts private, mount /proc, /sys and /dev, then `pivot_root` to the new root and unmount the old one.
    6. Set the hostname; drop capabilities; set `no_new_privs`; load the seccomp filter; switch to the target user.
    7. `execve` your command, which becomes PID 1.
    """,
    ["OverlayFS root", "cgroup limits", "clone/unshare namespaces", "veth and bridge", "Fresh /proc and pivot_root (or chroot)", "Capabilities/seccomp dropped", "exec comes last"], t=210, d=3),

review("d12-23", "review", "MR: search service in containers", "jvm-search-limits",
    "Open the `drills/jvm-search-limits` MR. It moves a JVM search service and its Node gateway into containers with limits. Review the resource settings.",
    ["Heap equal to the container memory limit",
     "Container support turned off, so the JVM sizes itself from the host",
     "Swap left available to a JVM (no memswap_limit)",
     "OOM killer disabled for the container (oom_kill_disable)",
     "Thread pools hard-coded to 64 on a 2-CPU quota",
     "One Node process given 4 CPUs, with no cluster or replicas",
     "Node heap limit is above its container limit",
     "vm.max_map_count set inside the container, but it's a host-wide setting",
     "Runs privileged just to set a sysctl"],
    "All present. Disabling the OOM killer is the worst idea in the file: at the limit, processes hang instead of dying, so nothing restarts them. (On cgroup v2 Docker ignores the option with a warning, so there it does nothing at all.) For Node, one process runs JavaScript on a single core; GC and the libuv pool use a little more, but most of the 4 CPUs sit idle.", t=900),

lab("d12-24", "linux", "A container in 25 lines of Python",
    """No root and no Docker needed: a user namespace lets you be root inside your own box. Write `box.py` so that `python3 box.py sh` gives a shell with its own hostname, its own process list, and PID 1.
    Steps: `unshare` user+mount+uts+pid through `ctypes`; write `setgroups`, `uid_map` and `gid_map`; fork; in the child, make mounts private, mount `/proc`, set the hostname, exec. Check every return value.""",
    """
    python3 box.py sh -c 'hostname; echo $$; id -u; ps -ef'
    # box, 1, 0, and only your own processes. Then `hostname` outside: unchanged.
    """,
    ["All four namespaces unshared", "Mapped to UID 0 inside", "Forked before mounting /proc", "Return values checked", "Host hostname unchanged", "Can name what's missing: root filesystem, cgroup, network, seccomp"], t=1500, d=3,
    model="""
    import ctypes, os, sys

    libc = ctypes.CDLL(None, use_errno=True)
    NEWNS, NEWUTS, NEWUSER, NEWPID = 0x00020000, 0x04000000, 0x10000000, 0x20000000
    MS_REC, MS_PRIVATE = 0x4000, 0x40000

    def check(ret, what):
        if ret != 0:
            e = ctypes.get_errno()
            raise OSError(e, f"{what}: {os.strerror(e)}")

    uid, gid = os.getuid(), os.getgid()
    check(libc.unshare(NEWUSER | NEWNS | NEWUTS | NEWPID), "unshare")
    open("/proc/self/setgroups", "w").write("deny")
    open("/proc/self/uid_map", "w").write(f"0 {uid} 1")
    open("/proc/self/gid_map", "w").write(f"0 {gid} 1")

    pid = os.fork()                 # only children enter the new PID namespace
    if pid == 0:
        check(libc.mount(None, b"/", None, MS_REC | MS_PRIVATE, None), "make private")
        check(libc.mount(b"proc", b"/proc", b"proc", 0, None), "mount /proc")
        check(libc.sethostname(b"box", 3), "sethostname")
        os.execvp(sys.argv[1], sys.argv[1:])
    _, status = os.waitpid(pid, 0)
    code = os.waitstatus_to_exitcode(status)
    sys.exit(code if code >= 0 else 128 - code)
    """),

lab("d12-25", "linux", "Trigger and inspect an OOM kill",
    """On a systemd machine with cgroup v2 (WSL2 Ubuntu works), no root needed. `systemd-run --user --scope` puts a command in its own cgroup.
    1. Run Python under a 100 MB limit with swap off, adding 10 MB at a time until it dies. Note the exit code.
    2. Now have a bash script start the hungry process as a child. What's the script's own exit code? Add `-p OOMPolicy=continue`, or systemd stops the whole scope after the first OOM kill.
    3. Find the kernel's record of the kill.
    With Docker: `docker run --memory=100m --memory-swap=100m ...`, then `docker inspect -f '{{.State.OOMKilled}} {{.State.ExitCode}}' <id>`.""",
    """
    journalctl -k | grep -i 'out of memory' | tail -2     # or: sudo dmesg -T | grep -i oom
    # step 1 exits with 137. In step 2 the child gets 137 and the script exits 0.
    """,
    ["Exit code 137", "Swap turned off, and knows why", "Read oom_kill in memory.events", "Saw the parent survive with exit 0", "Found CONSTRAINT_MEMCG or 'Memory cgroup out of memory' in the log"], t=600, d=2,
    model="""
    cat > hog.py <<'X'
    b = []
    while True:
        b.append(bytearray(10 << 20)); print(len(b) * 10, "MB", flush=True)
    X
    systemd-run --user --scope -q -p MemoryMax=100M -p MemorySwapMax=0 python3 hog.py; echo "exit $?"

    cat > parent.sh <<'X'
    python3 hog.py; echo "child exit $?"
    cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.events
    X
    systemd-run --user --scope -q -p MemoryMax=100M -p MemorySwapMax=0 -p OOMPolicy=continue bash parent.sh; echo "parent exit $?"
    """),

lab("d12-26", "linux", "Watch CPU throttling happen",
    """Run a busy loop in a cgroup limited to 20% of one CPU. Compare wall time with CPU time, then prove the difference from `cpu.stat`.""",
    """
    # cpu.max shows 20000 100000; real is about 5x user; nr_throttled is above 0
    """,
    ["Quota visible in cpu.max", "Real time several times the user time", "nr_throttled and throttled_usec read", "Can explain why average CPU graphs hide this"], t=300, d=2,
    model="""
    cat > busy.sh <<'X'
    cg=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)
    cat $cg/cpu.max
    time (i=0; while [ $i -lt 200000 ]; do i=$((i+1)); done)
    grep -E 'nr_|throttled' $cg/cpu.stat
    X
    systemd-run --user --scope -q -p CPUQuota=20% bash busy.sh
    """),
]
