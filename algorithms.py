"""
algorithms.py
Pure-Python simulations of classic distributed-systems algorithms.
"""
import bisect
import hashlib
import random


# ==========================================================================
# 1. Logical clocks (Lamport + Vector)
# ==========================================================================
def simulate_clocks(n, events):
    """
    events: list of ("local", p) or ("send", src, dst).
    A send is delivered immediately, producing a send event and a receive event.
    Returns a list of event dicts in real-time order.
    """
    lam = [0] * n
    vec = [[0] * n for _ in range(n)]
    log = []

    for e in events:
        if e[0] == "local":
            p = e[1]
            lam[p] += 1
            vec[p][p] += 1
            log.append({
                "kind": "local", "process": p, "lamport": lam[p],
                "vector": list(vec[p]), "desc": f"P{p}: local event", "link": None,
            })
        else:
            s, d = e[1], e[2]
            # --- send ---
            lam[s] += 1
            vec[s][s] += 1
            ts, vts = lam[s], list(vec[s])
            log.append({
                "kind": "send", "process": s, "lamport": lam[s],
                "vector": list(vec[s]), "desc": f"P{s}: send to P{d}", "link": None,
            })
            send_idx = len(log) - 1
            # --- receive ---
            lam[d] = max(lam[d], ts) + 1
            vec[d] = [max(a, b) for a, b in zip(vec[d], vts)]
            vec[d][d] += 1
            log.append({
                "kind": "receive", "process": d, "lamport": lam[d],
                "vector": list(vec[d]), "desc": f"P{d}: receive from P{s}", "link": send_idx,
            })
    return log


def vc_relation(a, b):
    """Compare two vector timestamps."""
    if a == b:
        return "identical"
    le = all(x <= y for x, y in zip(a, b))
    ge = all(x >= y for x, y in zip(a, b))
    if le:
        return "A happened-before B  (A -> B)"
    if ge:
        return "B happened-before A  (B -> A)"
    return "A and B are CONCURRENT  (A || B)"


# ==========================================================================
# 2. Bully leader election
# ==========================================================================
def bully_election(alive, initiator):
    """
    alive: dict {node_id: bool}
    Returns (leader_id, list_of_log_lines)
    """
    ids = sorted(alive.keys())
    log = []
    started = set()

    def start(i):
        if i in started:
            return
        started.add(i)
        log.append(f"Node {i} starts an ELECTION")
        responders = []
        for j in ids:
            if j > i:
                log.append(f"  Node {i} -> Node {j} : ELECTION")
                if alive[j]:
                    log.append(f"  Node {j} -> Node {i} : OK (I am higher, I take over)")
                    responders.append(j)
                else:
                    log.append(f"  Node {j} : no response (DOWN)")
        if not responders:
            log.append(f"Node {i} got no OK message -> it wins")
        for j in responders:
            start(j)

    start(initiator)
    leader = max(i for i in ids if alive[i])
    for j in ids:
        if j != leader and alive[j]:
            log.append(f"Node {leader} -> Node {j} : COORDINATOR (new leader is {leader})")
    return leader, log


# ==========================================================================
# 3. Consistent hashing
# ==========================================================================
RING_SIZE = 2 ** 32


def hash_key(s):
    return int(hashlib.md5(s.encode()).hexdigest(), 16) % RING_SIZE


def build_ring(nodes, vnodes):
    ring = []
    for n in nodes:
        for v in range(vnodes):
            ring.append((hash_key(f"{n}#{v}"), n))
    ring.sort()
    return ring


def ring_lookup(ring, key):
    hashes = [h for h, _ in ring]
    idx = bisect.bisect(hashes, hash_key(key)) % len(ring)
    return ring[idx][1]


def assign_consistent(keys, nodes, vnodes):
    ring = build_ring(nodes, vnodes)
    hashes = [h for h, _ in ring]
    out = {}
    for k in keys:
        idx = bisect.bisect(hashes, hash_key(k)) % len(ring)
        out[k] = ring[idx][1]
    return out


def assign_modulo(keys, nodes):
    return {k: nodes[hash_key(k) % len(nodes)] for k in keys}


def count_moved(before, after):
    return sum(1 for k in before if before[k] != after[k])


# ==========================================================================
# 4. Quorum replication
# ==========================================================================
class QuorumStore:
    """N replicas holding (value, version). Write -> W replicas, read -> R replicas."""

    def __init__(self, n):
        self.n = n
        self.replicas = [{"value": None, "version": 0} for _ in range(n)]
        self.latest_version = 0
        self.latest_value = None

    def write(self, value, w, down):
        alive = [i for i in range(self.n) if i not in down]
        if len(alive) < w:
            return False, [], f"WRITE FAILED: only {len(alive)} replicas alive, need W={w}"
        chosen = random.sample(alive, w)
        self.latest_version += 1
        self.latest_value = value
        for i in chosen:
            self.replicas[i] = {"value": value, "version": self.latest_version}
        return True, chosen, f"WRITE OK: '{value}' (v{self.latest_version}) acknowledged by replicas {sorted(chosen)}"

    def read(self, r, down):
        alive = [i for i in range(self.n) if i not in down]
        if len(alive) < r:
            return None, [], f"READ FAILED: only {len(alive)} replicas alive, need R={r}"
        chosen = random.sample(alive, r)
        best = max(chosen, key=lambda i: self.replicas[i]["version"])
        rep = self.replicas[best]
        stale = rep["version"] < self.latest_version
        msg = f"READ from replicas {sorted(chosen)} -> '{rep['value']}' (v{rep['version']})"
        msg += "  STALE DATA!" if stale else "  (fresh)"
        return rep, chosen, msg

    def sync_all(self, down):
        """Anti-entropy: copy newest value to every alive replica."""
        if self.latest_version == 0:
            return
        for i in range(self.n):
            if i not in down:
                self.replicas[i] = {"value": self.latest_value, "version": self.latest_version}

    def stale_probability(self, r, down, trials=1000):
        alive = [i for i in range(self.n) if i not in down]
        if len(alive) < r or self.latest_version == 0:
            return None
        stale = 0
        for _ in range(trials):
            chosen = random.sample(alive, r)
            if max(self.replicas[i]["version"] for i in chosen) < self.latest_version:
                stale += 1
        return stale / trials


# ==========================================================================
# 5. Two-phase commit
# ==========================================================================
def two_phase_commit(votes, coordinator_crash=False):
    """
    votes: dict {participant_name: "YES" | "NO" | "CRASH"}
    coordinator_crash: coordinator dies after collecting votes, before deciding.
    Returns (log_lines, final_states dict, decision)
    """
    log = ["=== PHASE 1: VOTING ==="]
    states = {}
    collected = {}
    for p, v in votes.items():
        log.append(f"Coordinator -> {p} : PREPARE")
        if v == "CRASH":
            log.append(f"  {p} : no reply (crashed) -> coordinator times out")
            collected[p] = "TIMEOUT"
            states[p] = "DOWN"
        elif v == "YES":
            log.append(f"  {p} -> Coordinator : VOTE-COMMIT  (p is now READY, logs prepare)")
            collected[p] = "YES"
            states[p] = "READY"
        else:
            log.append(f"  {p} -> Coordinator : VOTE-ABORT   (p aborts locally)")
            collected[p] = "NO"
            states[p] = "ABORTED"

    if coordinator_crash:
        log.append("")
        log.append("!!! COORDINATOR CRASHED before sending the decision !!!")
        for p in votes:
            if states[p] == "READY":
                log.append(f"  {p} is in READY state - cannot commit or abort alone -> BLOCKED")
                states[p] = "BLOCKED (uncertain)"
        return log, states, "NONE (coordinator crashed)"

    decision = "COMMIT" if all(v == "YES" for v in collected.values()) else "ABORT"
    log.append("")
    log.append("=== PHASE 2: DECISION ===")
    log.append(f"Coordinator decides : GLOBAL-{decision}")
    for p in votes:
        if states[p] == "DOWN":
            log.append(f"Coordinator -> {p} : GLOBAL-{decision} (p is down, will learn on recovery)")
            continue
        log.append(f"Coordinator -> {p} : GLOBAL-{decision}")
        if states[p] == "READY":
            states[p] = "COMMITTED" if decision == "COMMIT" else "ABORTED"
        log.append(f"  {p} -> Coordinator : ACK")
    return log, states, decision


# ==========================================================================
# 6. Load balancing
# ==========================================================================
LB_ALGOS = ["Round Robin", "Weighted Round Robin", "Random", "Least Connections", "IP Hash"]


def simulate_lb(algo, n_servers, weights, n_requests, seed=1, slow_first=False):
    rng = random.Random(seed)
    active = [[] for _ in range(n_servers)]
    counts = [0] * n_servers
    peak = [0] * n_servers
    wlist = []
    for i, w in enumerate(weights):
        wlist.extend([i] * int(w))
    rr = 0

    for _ in range(n_requests):
        # time tick: finish requests
        for i in range(n_servers):
            active[i] = [x - 1 for x in active[i] if x - 1 > 0]

        ip = f"192.168.{rng.randint(0, 255)}.{rng.randint(1, 254)}"
        base = rng.randint(1, 10)

        if algo == "Round Robin":
            i = rr % n_servers
            rr += 1
        elif algo == "Weighted Round Robin":
            i = wlist[rr % len(wlist)]
            rr += 1
        elif algo == "Random":
            i = rng.randrange(n_servers)
        elif algo == "Least Connections":
            i = min(range(n_servers), key=lambda s: len(active[s]))
        else:  # IP Hash
            i = hash_key(ip) % n_servers

        dur = base * 3 if (slow_first and i == 0) else base
        active[i].append(dur)
        counts[i] += 1
        peak[i] = max(peak[i], len(active[i]))

    return counts, peak
