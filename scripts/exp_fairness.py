"""Reviewer 26A, fairness: can dependency-heavy workflows starve dependency-light ones
under global dependency priority? Mixed-class run, 10 seeds, per-class outcomes."""
import json, statistics, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from patient.emulator import make_workload, run, pilot_budget

SEEDS = list(range(10))
M = 4
LOAD = 1.5
N_HEAVY = 12
N_LIGHT = 12

def mixed(seed):
    heavy = make_workload(seed, N_HEAVY, stages=(6, 12))
    light = make_workload(seed + 500, N_LIGHT, stages=(1, 2))
    wfs = heavy + light
    uid = 0
    for w, wf in enumerate(wfs):
        wf.wid = w
        for o in wf.ops:
            o.wid = w
            uid += 1
            o.uid = uid
    classes = ["heavy"] * N_HEAVY + ["light"] * N_LIGHT
    return wfs, classes

def p95(xs):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(0.95 * len(xs)))]

def main():
    budget = pilot_budget(7, n_pilot=20, pct=75)
    out = {}
    for pol in ("default", "jsq", "patient"):
        agg = {c: dict(rate=[], p95=[], mean=[]) for c in ("heavy", "light")}
        for seed in SEEDS:
            wfs, classes = mixed(seed)
            res = run(pol, wfs, m=M, load=LOAD, budget=budget, seed=seed)
            for c in ("heavy", "light"):
                sub = [r for r, cl in zip(res, classes) if cl == c]
                agg[c]["rate"].append(100.0 * sum(r["reliable"] for r in sub) / len(sub))
                agg[c]["p95"].append(p95([r["t"] for r in sub]))
                agg[c]["mean"].append(statistics.mean(r["t"] for r in sub))
        out[pol] = {c: dict(rate=round(statistics.mean(agg[c]["rate"]), 1),
                            rate_sd=round(statistics.stdev(agg[c]["rate"]), 1),
                            p95=round(statistics.mean(agg[c]["p95"]), 2),
                            mean=round(statistics.mean(agg[c]["mean"]), 2))
                    for c in ("heavy", "light")}
    json.dump(dict(config=dict(seeds=len(SEEDS), heavy=N_HEAVY, light=N_LIGHT, m=M,
                               load=LOAD, budget=budget), results=out),
              open("results/fairness.json", "w"), indent=1)
    for pol in out:
        for c in ("heavy", "light"):
            s = out[pol][c]
            print(f"{pol:8s} {c:5s} rate {s['rate']:5.1f}+/-{s['rate_sd']:4.1f}  mean {s['mean']:5.2f}s  p95 {s['p95']:5.2f}s")

if __name__ == "__main__":
    main()
