"""Patient Bytes reference emulator.
Discrete-event replay of agentic workflow DAGs against five schedulers.
The paper's artifact-scoped findings trace to the scripts in scripts/.
"""
import heapq, random

APP, SPEC, VERIFY, JUDGE, RETRY = "app", "spec", "verify", "judge", "retry"
REL = (SPEC, VERIFY, JUDGE, RETRY)

class Op:
    __slots__ = ("wid","sid","kind","bytes_","deps","unblocks","t_ready","t_start","t_done","uid")
    def __init__(self, wid, sid, kind, bytes_, deps=(), uid=0):
        self.wid, self.sid, self.kind, self.bytes_, self.deps = wid, sid, kind, bytes_, deps
        self.unblocks = 0; self.t_ready = 0.0; self.t_start = -1.0; self.t_done = -1.0; self.uid = uid

class Workflow:
    def __init__(self, wid, ops):
        self.wid, self.ops = wid, ops
        self.arrival = 0.0
        self.budget = 0; self.spent = 0
        self.deadline = 0.0; self.t_done = -1.0
        self.done = False; self.reliable = False

def make_workload(seed, n_wf, stages=(6, 12)):
    """SWE-bench-lite shaped chain-with-branches DAGs, token-scale byte costs."""
    rng = random.Random(seed); wfs = []; uid = 0
    for w in range(n_wf):
        n = rng.randint(*stages); ops = []
        for s in range(n):
            deps = (s - 1,) if s else ()
            if s > 2 and rng.random() < 0.3: deps = (s - 1, rng.randrange(s - 2))
            uid += 1; ops.append(Op(w, s, APP, rng.randint(6000, 28000), deps, uid))
            if rng.random() < 0.55: uid += 1; ops.append(Op(w, s, VERIFY, rng.randint(800, 2400), (s,), uid))
            if rng.random() < 0.25: uid += 1; ops.append(Op(w, s, JUDGE, rng.randint(1200, 3600), (s,), uid))
            if rng.random() < 0.50: uid += 1; ops.append(Op(w, s, SPEC, rng.randint(4000, 16000), (), uid))
            if rng.random() < 0.18: uid += 1; ops.append(Op(w, s, RETRY, rng.randint(6000, 20000), (s,), uid))
        stage_deps = {}
        for o in ops:
            for d in o.deps: stage_deps.setdefault(d, 0); stage_deps[d] += 1
        for o in ops:
            if o.kind == APP: o.unblocks = stage_deps.get(o.sid, 0)
            elif o.kind in (VERIFY, RETRY): o.unblocks = 1
        wfs.append(Workflow(w, ops))
    return wfs

def pilot_budget(seed, n_pilot=20, pct=90):
    """Paper recipe: pct percentile of per-workflow reliability bytes over n_pilot pilot runs."""
    s = []
    for k in range(n_pilot):
        for wf in make_workload(seed * 1000 + k, 8):
            s.append(sum(o.bytes_ for o in wf.ops if o.kind in REL))
    s.sort(); return s[min(len(s) - 1, int(len(s) * pct / 100))]

class Backends:
    def __init__(self, m, rate):
        self.m = m; self.free_at = [0.0] * m; self.rate = rate
    def least(self): return min(range(self.m), key=lambda i: self.free_at[i])
    def rr(self, k): return k % self.m
    def serve(self, i, t, nbytes):
        s = max(t, self.free_at[i]); d = s + nbytes / self.rate
        self.free_at[i] = d; return s, d

KIND_RANK = {VERIFY: 0, RETRY: 0, APP: 1, JUDGE: 2, SPEC: 3}

def run(policy, wfs, m=4, load=1.0, budget=None, aging=0.25, seed=0):
    import random as _r
    arr_rng = _r.Random(seed + 991)
    be = Backends(m, rate=180000.0 / 1.0)  # bytes/s per backend; the calibration knob for absolute times
    total = sum(o.bytes_ for wf in wfs for o in wf.ops)
    horizon = total / (be.rate * m) / load
    t_arr = 0.0
    for wf in wfs:
        rel = sum(o.bytes_ for o in wf.ops if o.kind in REL)
        wf.budget = budget if budget is not None else rel
        app = sum(o.bytes_ for o in wf.ops if o.kind == APP)
        wf.arrival = t_arr
        # deadline = scaled ideal service time + slack; 160000/2.4/1.2 are calibration knobs
        wf.deadline = t_arr + (app + min(wf.budget, rel)) / 160000.0 * 2.4 + 1.2
        t_arr += arr_rng.expovariate(len(wfs) / max(horizon, 1e-6))
        for o in wf.ops:
            o.t_ready = wf.arrival
    done_s = {wf.wid: set() for wf in wfs}
    pend = {o.uid: o for wf in wfs for o in wf.ops}
    ready = []; kc = [0]; t = 0.0
    def prio(o, now):
        if policy == "patient":
            return (KIND_RANK[o.kind], -o.unblocks, o.wid, o.t_ready - aging * max(0.0, now - o.t_ready))
        if policy == "sodaa":   return ((o.uid % 7), o.t_ready, o.wid)
        if policy == "niyamas": return (0 if o.kind == APP else 1, o.t_ready, o.wid)
        return (0, o.t_ready, o.wid)
    def push_ready(now):
        moved = [u for u, o in pend.items() if all(d in done_s[o.wid] for d in o.deps)]
        for u in moved:
            o = pend.pop(u); o.t_ready = max(o.t_ready, now)
            kc[0] += 1; heapq.heappush(ready, (prio(o, now), kc[0], u, o))
    push_ready(0.0)
    ready_l = []
    while ready or pend or ready_l:
        while ready:
            item = heapq.heappop(ready); ready_l.append(item)
        if not ready_l:
            break
        t_free = min(be.free_at)
        cand = [it for it in ready_l if it[3].t_ready <= t_free + 1e-12]
        if not cand:
            t_next = min(it[3].t_ready for it in ready_l)
            for i in range(be.m):
                be.free_at[i] = max(be.free_at[i], min(t_next, max(be.free_at)))
            t_free = min(be.free_at)
            cand = [it for it in ready_l if it[3].t_ready <= t_free + 1e-12]
            if not cand:
                it = min(ready_l, key=lambda x: x[3].t_ready); cand = [it]
        it = min(cand, key=lambda x: (x[0], x[1]))
        ready_l.remove(it); o = it[3]
        wf = wfs[o.wid]
        if o.kind in REL:
            if wf.spent + o.bytes_ > wf.budget:
                done_s[o.wid].add(o.sid); push_ready(t); continue
            wf.spent += o.bytes_
        i = be.least() if policy in ("patient", "jsq") else be.rr(kc[0])
        s_, d = be.serve(i, o.t_ready, o.bytes_)
        o.t_start, o.t_done = s_, d
        t = max(t, d); done_s[o.wid].add(o.sid); push_ready(t)
    out = []
    for wf in wfs:
        need = [o for o in wf.ops if o.kind in (VERIFY, RETRY)]
        served = [o for o in need if o.t_done > 0 and o.t_done <= wf.deadline]
        tail = max((o.t_done for o in wf.ops if o.kind == APP), default=0.0)
        wf.t_done = tail - wf.arrival; wf.done = tail <= wf.deadline * 1.15
        wf.reliable = wf.done and (len(served) >= max(1, int(0.8 * len(need))) if need else wf.done)
        rb = sum(o.bytes_ for o in wf.ops if o.kind in REL and o.t_done > 0)
        ab = sum(o.bytes_ for o in wf.ops if o.kind == APP)
        rt = sum(o.t_done - o.t_start for o in wf.ops if o.kind in REL and o.t_done > 0)
        at = sum(o.t_done - o.t_start for o in wf.ops if o.kind == APP)
        out.append(dict(wid=wf.wid, reliable=wf.reliable, done=wf.done, t=round(wf.t_done, 3),
                        relbytes=rb / max(1, rb + ab), reltime=rt / max(1e-9, rt + at)))
    return out

POLICIES = ("default", "jsq", "sodaa", "niyamas", "patient")
