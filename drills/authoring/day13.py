from common import *

DAY = 13
TRACK = "Linux systems"
THEME = "OverlayFS, container networking and debugging"

ITEMS = [
mcq("d13-01", "linux", "OverlayFS layers",
    "In an overlay mount, where does a file go when a container modifies one that came from the image?",
    ["It is changed in place in lowerdir", "It is copied to upperdir and changed there", "It is written to merged, which is stored in RAM", "It is written to workdir until the container stops"],
    1, "`lowerdir` (the image) is never written. `merged` is the combined view. `workdir` is scratch space the kernel uses to make copy-ups atomic. Delete the container and `upperdir` goes with it.", t=20, d=1),

mcq("d13-02", "linux", "Deleting an image file",
    "A container deletes `/etc/motd`, which came from the image. What does OverlayFS do?",
    ["Removes it from the image layer", "Creates a whiteout entry in upperdir", "Sets its size to zero in upperdir", "Refuses, since image layers are read-only"],
    1, "A whiteout is a 0/0 character device that hides the lower file. The bytes stay in the image, which is why `RUN rm secret` in a later Dockerfile layer hides nothing.", t=20, d=2),

mcq("d13-03", "linux", "Costly chmod",
    "`RUN chown -R app /opt/models` in a Dockerfile adds 3 GB to the image. Why?",
    ["chown rewrites file contents in chunks", "Changing metadata copies every file into the new layer", "The build cache permanently stores a before and an after version", "chown disables compression for the layer"],
    1, "Copy-up works on whole files, even if only the owner changed. Use `COPY --chown=app` so they are written once.", t=20, d=2),

mcq("d13-04", "linux", "Databases and the writable layer",
    "Why shouldn't Postgres keep its data in the container's writable layer?",
    ["OverlayFS can't store files over 4 GB", "Data is lost when the container is removed", "fsync isn't supported on overlay mounts", "The writable layer is held in memory"],
    1, "A volume or bind mount bypasses OverlayFS completely, and lives on after the container.", t=15, d=1),

mcq("d13-05", "linux", "What veth is",
    "What does a veth pair do for a container?",
    ["Encrypts traffic between two containers", "Acts as a cable joining two network namespaces", "Gives the container a slice of the physical NIC", "Maps container ports to host ports"],
    1, "One end becomes `eth0` in the container and the other plugs into a bridge such as `docker0` on the host. What goes in one end comes out of the other.", t=15, d=1),

mcq("d13-06", "linux", "Publishing a port",
    "In Docker's default setup, what does `-p 8080:80` add on the host?",
    ["A route to the container's subnet", "A DNAT rule rewriting the destination to the container's IP", "A veth pair dedicated to port 80", "A process inside the container that listens on 8080 and forwards"],
    1, "The packet's destination becomes `172.17.0.x:80`, and it's then forwarded over the bridge. Outbound traffic uses the reverse trick, masquerade (SNAT). Docker also runs a small userland proxy for some local cases.", t=20, d=2),

mcq("d13-07", "linux", "Listening on localhost",
    "The app logs 'listening on 127.0.0.1:8000'. The port is published, but clients get connection reset or refused. Why?",
    ["Docker needs an EXPOSE line before it can publish", "The container has its own separate loopback", "Port 8000 is reserved on the host", "The app needs NET_BIND_SERVICE"],
    1, "Forwarded traffic arrives on the container's `eth0`, not on its `lo`. Bind to `0.0.0.0`.", t=15, d=1),

mcq("d13-08", "linux", "Firewall that doesn't block",
    "ufw denies port 5432, but a Postgres container published with `-p 5432:5432` is still reachable from the internet. Why?",
    ["ufw rules only apply after a reboot", "Docker's DNAT sends packets through FORWARD, not INPUT", "Postgres opens the port as root, which overrides the firewall", "ufw ignores ports above 1024"],
    1, "ufw mostly filters INPUT, meaning traffic to the host itself. Publish on `127.0.0.1:5432:5432`, don't publish at all, or add rules to the `DOCKER-USER` chain.", t=25, d=3),

mcq("d13-09", "linux", "Refused or timed out",
    "`connect()` fails instantly with 'connection refused'. What does that tell you, compared with a timeout?",
    ["A firewall silently dropped the packet", "The host answered, but nothing is listening there", "DNS returned an old record that points to another host", "The server's accept queue is full"],
    1, "Refused means a RST came back, so the network path works: check the port, the bind address and whether the process is up. A timeout means no answer: a firewall, security group, route or dead host.", t=20, d=1),

mcq("d13-10", "linux", "Low 'free' memory",
    "`free -m` shows 200 MB free and 9,000 MB available. Is the machine short of memory?",
    ["Yes: free is under 5%, so add RAM", "No: most of it is cache that can be reclaimed", "Yes, unless swap is also in use", "It's impossible to say without the swap figures"],
    1, "Linux uses spare RAM as page cache. `available` estimates what programs can get without swapping. To see real pressure, read `/proc/pressure/memory`.", t=15, d=1),

mcq("d13-11", "linux", "Heap size for Elasticsearch",
    "An Elasticsearch node has 64 GB of RAM. Why give the heap about 30 GB, not 60?",
    ["Java can't address more than 32 GB", "Lucene also needs plenty of RAM as page cache",
     "The kernel reserves half of all RAM", "Garbage collection stops working on heaps larger than 32 GB"],
    1, "Lucene reads its index files through the page cache, so RAM outside the heap is what makes searches fast. Under roughly 32 GB, the JVM can use compressed 4-byte pointers.", t=25, d=2),

mcq("d13-12", "linux", "Disk full with space left",
    "Writes fail with 'No space left on device', but `df -h` shows 60% used. What do you check next?",
    ["Whether the disk is mounted read-only", "`df -i`, for inodes", "`ulimit -f`, for the file size limit", "`dmesg`, for a filesystem check"],
    1, "Every file needs an inode, and millions of tiny files (sessions, caches) use them up. A process holding deleted files is a different problem: there, `df -h` itself shows full.", t=15, d=2),

mcq("d13-13", "linux", "Debugging a distroless container",
    "A container has no shell and no tools. How do you list its listening sockets from the host?",
    ["docker exec with the host's PATH", "nsenter -t <pid> -n ss -ltnp", "chroot into its merged directory", "Restart it with a debug image"],
    1, "`-n` enters only the network namespace, so you still use the host's `ss`. In Kubernetes, `kubectl debug` attaches an ephemeral container for the same effect.", t=20, d=2),

mcq("d13-14", "linux", "Reading strace",
    "`strace -p <pid>` on a hung service shows only `futex(0x7f..., FUTEX_WAIT, ...` and then nothing. What does it suggest?",
    ["It's waiting for data from a socket or a slow database", "The thread is waiting on a lock or another thread", "It's in a tight loop in user code", "The kernel is swapping it out"],
    1, "A tight user-space loop shows no syscalls at all and 100% CPU. Socket waits show up as `read`, `recvfrom` or `epoll_wait`. Use `-f` to see every thread, then take a thread dump with jstack or py-spy. strace slows the target a lot.", t=25, d=2),

mcq("d13-15", "linux", "Privileged or one capability",
    "A container needs to change its own network routes. What's the least you should grant?",
    ["--privileged", "--cap-add=NET_ADMIN", "--network=host", "--user=root"],
    1, "Root's power is split into about 40 capabilities. `--privileged` grants them all, turns off seccomp and exposes the host's devices, which is close to no container at all.", t=12, d=1),

bug("d13-16", "linux", "Python service image",
    "Click the lines that bloat this image or leak data through its layers.",
    """
    FROM python:3.12-slim
    COPY id_rsa /root/.ssh/id_rsa
    RUN pip install git+ssh://git@github.com/acme/private-lib.git
    RUN rm /root/.ssh/id_rsa
    COPY models/ /opt/models/
    RUN chown -R 10001 /opt/models
    RUN apt-get update && apt-get install -y gcc
    RUN apt-get purge -y gcc && rm -rf /var/lib/apt/lists/*
    USER 10001
    CMD ["python", "-m", "app"]
    """, "dockerfile", [[2, 4], [5, 6], [7, 8]],
    """The key stays in the COPY layer; `rm` only adds a whiteout. Use `RUN --mount=type=ssh`. The `chown` copies every model into a second layer: use `COPY --chown=10001`. Installing and purging in separate RUNs keeps gcc in the image: do it in one RUN, or build in an earlier stage.""", t=60, d=2),

bug("d13-17", "linux", "Joining two namespaces",
    "`ping 10.0.0.1` from the `box` namespace fails. Click the lines at fault.",
    """
    ip netns add box
    ip link add veth0 type veth peer name veth1
    ip addr add 10.0.0.1/24 dev veth0
    ip link set veth0 up
    ip addr add 10.0.0.2/24 dev veth1
    ip link set veth1 netns box
    ip netns exec box ping -c1 10.0.0.1
    """, "bash", [[5, 6]],
    """Moving an interface to another namespace drops its addresses and sets it down. Move `veth1` first, then run `ip -n box addr add 10.0.0.2/24 dev veth1` and `ip -n box link set veth1 up`. Bring `lo` up too if the app needs localhost.""", t=60, d=3),

bug("d13-18", "linux", "Log shipper",
    "This shipper runs on every node. Disks fill up, and it eventually hits 'too many open files'. Click the lines responsible.",
    """
    import glob, subprocess, time

    while True:
        for path in glob.glob("/var/log/app/*.log"):
            f = open(path)
            HANDLES.append(f)
            subprocess.Popen(["gzip", "-k", path])
            send(f.read())
        time.sleep(10)
    """, "python", [[5, 6], ["subprocess.Popen", "send(f.read())"]],
    """Files are kept open forever: that leaks descriptors, and deleted logs still use disk because something holds them. Use `with open(path)`. `gzip -k` keeps the original, isn't waited for (zombies), and nothing records what was already sent, so each loop reads whole files again. Track an offset and inode, and let logrotate do the rotation.""", t=60, d=2),

decision("d13-19", "linux", "Fix vm.max_map_count",
    "Elasticsearch won't start: 'vm.max_map_count is too low'. A teammate sets `privileged: true` and runs sysctl in the entrypoint. What do you ask for?",
    ["Accept it, since the container can't start without that value", "Set it on the host or node, and drop the privilege",
     "Add only CAP_SYS_ADMIN to the container", "Turn off Elasticsearch's bootstrap checks"],
    1, "This sysctl isn't namespaced: changing it anywhere changes the whole host. It belongs in node configuration (`/etc/sysctl.d`, the node image, or a tightly scoped init step), not in an app that then keeps full host access.",
    ["Knows it's host-wide", "Least privilege", "Config managed with the node", "Explains why the check exists (mmap'd index files)"], t=60),

decision("d13-20", "linux", "What to learn next",
    "You know Python, Java and Node, and want solid systems knowledge in eight weeks. A friend says to learn Go first, because container tools are written in it. What do you do?",
    ["Learn Go first, then read the runc source", "Do the syscall labs in Python now, and learn Go later", "Read a kernel textbook from cover to cover before writing any code", "Take a Docker certification course"],
    1, "The ideas (processes, namespaces, cgroups, IO) are the hard part and don't depend on the language. Python reaches the same syscalls through `os` and `ctypes`. Once the model is solid, Go is mostly syntax.",
    ["Separates concepts from language", "Hands-on from week one", "One new thing at a time", "A way to check understanding"], t=45, d=1),

short("d13-21", "linux", "A packet's journey",
    "A client calls `host:8080`, published to port 80 in a container. Trace the request to the app and the reply back.",
    """
    1. The packet reaches the host's NIC. In PREROUTING, Docker's DNAT rule rewrites the destination from host:8080 to 172.17.0.2:80, and conntrack remembers it.
    2. The routing decision is that 172.17.0.0/16 is on the bridge, so the packet goes through FORWARD, not INPUT. IP forwarding must be on.
    3. The bridge passes it to the host end of the veth pair, and it comes out as eth0 in the container's network namespace.
    4. The app's socket receives it, if it's bound to 0.0.0.0 or the container's IP.
    5. The reply goes to the container's default gateway (the bridge). Conntrack undoes the DNAT, so the client sees host:8080.
    Outbound calls the container starts itself use MASQUERADE in POSTROUTING, to look like the host.
    """,
    ["DNAT in PREROUTING", "Forwarded over the bridge", "veth into the namespace", "Bind address matters", "conntrack reverses the reply", "MASQUERADE for outbound"], t=180, d=3),

short("d13-22", "linux", "First 60 seconds on a slow box",
    "You SSH into a slow Linux server. List the commands you run in the first minute, and what each one rules in or out.",
    """
    - `uptime`: load now, compared with 5 and 15 minutes ago. Getting worse or better?
    - `dmesg -T | tail`: OOM kills, disk errors, dropped connections.
    - `vmstat 1 5`: r (run queue) against cores; si/so (swapping); wa (IO wait); st (stolen by the hypervisor).
    - `mpstat -P ALL 1 3`: one hot core means a single-threaded bottleneck.
    - `pidstat 1 3` or `top`: which process?
    - `iostat -xz 1 3`: device await and queue size.
    - `free -m`: the available column, not free.
    - `ss -s` and `sar -n DEV 1 3`: socket counts and network throughput.
    For every resource, ask three things: utilisation, saturation, errors (Brendan Gregg's USE method).
    """,
    ["Kernel log checked early", "CPU: run queue and per-core view", "Memory: available and swapping", "Disk: latency and queue", "Network or sockets", "USE or another systematic method"], t=150),

short("d13-23", "linux", "Node on four cores",
    "A Node service has 4 vCPUs but never goes far above 25% CPU, and latency climbs under load. Explain it and give options.",
    """
    JavaScript runs on one thread, so one process can keep about one core busy: roughly 25% of four. The rest of the time requests queue behind the event loop. (libuv's 4-thread pool, for fs, dns.lookup and some crypto, and GC threads can use a bit more, so 25% isn't a hard cap.)
    Confirm: one thread at 100% in `top -H`, and rising event loop delay (`perf_hooks.monitorEventLoopDelay`).
    Options: run more replicas with 1 CPU each (simplest on Kubernetes); use the cluster module or PM2 on a VM; move CPU-heavy work to worker_threads or a queue; profile and remove blocking calls such as sync fs or huge JSON.parse.
    Set `--max-old-space-size` below the container limit for each process.
    """,
    ["Single JS thread", "25% is about one core of four", "Knows about libuv or GC threads", "Confirms with a per-thread view or loop delay", "Replicas or cluster", "Offloads CPU-heavy work"], t=150),

lab("d13-24", "linux", "Copy-on-write by hand",
    """No root needed. Make `lower/` with files `a` and `b`, plus empty `upper/`, `work/` and `merged/`. Mount an overlay inside `unshare -Urm`, change `a`, delete `b`, create `c`. Leave the namespace and look at each directory. Use a native Linux path; under WSL2 that means your home folder, not `/mnt/c`.""",
    """
    cat lower/a      # unchanged
    ls -la upper     # a (changed), b (character device 0,0 = whiteout), c
    ls merged        # empty: the mount existed only in that namespace
    """,
    ["lower untouched", "Copy-up seen in upper", "Whiteout seen for the deleted file", "Can explain why merged is empty outside", "Relates it to image layers"], t=420, d=2,
    model="""
    mkdir -p lower upper work merged
    echo base > lower/a; echo gone > lower/b
    unshare -Urm bash -c '
      mount -t overlay overlay -o lowerdir=lower,upperdir=upper,workdir=work merged
      echo changed > merged/a; rm merged/b; echo new > merged/c
      ls merged'
    cat lower/a; ls -la upper; ls merged
    """),

lab("d13-25", "linux", "Wire up a network namespace",
    """No root needed: `unshare -Urnm` gives you a private network to play in. Create a namespace `box`, join it with a veth pair on 10.9.0.0/24, and ping across. Then ping 1.1.1.1 from `box` and explain the error.""",
    """
    ip netns exec box ping -c1 10.9.0.1     # works
    ip netns exec box ping -c1 1.1.1.1      # Network is unreachable: no default route
    ip -n box route
    """,
    ["veth moved before it was given an address", "Both ends up", "Ping works across the pair", "Explained the missing route", "Can say what Docker adds: a bridge, forwarding, masquerade"], t=600, d=3,
    model="""
    unshare -Urnm bash
    # `ip netns` needs a writable /run/netns
    mount -t tmpfs tmpfs /run && mkdir /run/netns
    ip netns add box
    ip link add veth0 type veth peer name veth1
    ip link set veth1 netns box
    ip addr add 10.9.0.1/24 dev veth0 && ip link set veth0 up
    ip -n box addr add 10.9.0.2/24 dev veth1 && ip -n box link set veth1 up
    ip netns exec box ping -c1 10.9.0.1
    ip netns exec box ping -c1 1.1.1.1
    """),
]
