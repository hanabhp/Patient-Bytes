"""Reproduces every number in the camera-ready. Ten seeds, fixed config."""
import json, statistics, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from patient.emulator import make_workload, run, pilot_budget, POLICIES

SEEDS = list(range(10))
K = 24
M = 4
LOAD = 1.5
PCT = 75
NPILOT = 20

def main():
    budget = pilot_budget(7, n_pilot=NPILOT, pct=PCT)
    agg = {p: dict(rate=[], time=[], rb=[], rt=[], cdf=[]) for p in POLICIES}
    for seed in SEEDS:
        for p in POLICIES:
            wfs = make_workload(seed, K)
            out = run(p, wfs, m=M, load=LOAD, budget=budget, seed=seed)
            agg[p]["rate"].append(100.0 * sum(o["reliable"] for o in out) / len(out))
            agg[p]["time"].append(statistics.mean(o["t"] for o in out))
            agg[p]["rb"].append(100.0 * statistics.mean(o["relbytes"] for o in out))
            agg[p]["rt"].append(100.0 * statistics.mean(o["reltime"] for o in out))
            agg[p]["cdf"].extend(o["t"] for o in out)
    summ = {}
    for p in POLICIES:
        summ[p] = dict(
            rate=round(statistics.mean(agg[p]["rate"]), 1), rate_sd=round(statistics.stdev(agg[p]["rate"]), 1),
            time=round(statistics.mean(agg[p]["time"]), 2), time_sd=round(statistics.stdev(agg[p]["time"]), 2),
            relbytes=round(statistics.mean(agg[p]["rb"]), 1), reltime=round(statistics.mean(agg[p]["rt"]), 1),
            cdf=sorted(agg[p]["cdf"]))
    sweep = {}
    for L in (1.2, 1.5, 1.9):
        sweep[L] = {}
        for p in POLICIES:
            rs = []
            for seed in SEEDS:
                wfs = make_workload(seed, K)
                out = run(p, wfs, m=M, load=L, budget=budget, seed=seed)
                rs.append(100.0 * sum(o["reliable"] for o in out) / len(out))
            sweep[L][p] = round(statistics.mean(rs), 1)
    for p in POLICIES:
        c = summ[p]["cdf"]; summ[p]["cdf"] = [round(c[i],3) for i in range(0, len(c), max(1,len(c)//60))]
    cfg = dict(seeds=len(SEEDS), k=K, m=M, load=LOAD, pct=PCT, n_pilot=NPILOT, budget=budget)
    json.dump(dict(config=cfg, results=summ, sweep=sweep), open("results/results.json", "w"), indent=1)
    times = [summ[p]["time"] for p in POLICIES]
    spread = 100.0 * (max(times) - min(times)) / min(times)
    best_base = max(POLICIES[:4], key=lambda p: summ[p]["rate"])
    delta = round(summ["patient"]["rate"] - summ[best_base]["rate"], 1)
    print("CONFIG", cfg)
    for p in POLICIES:
        s = summ[p]
        print(f"{p:9s} rate {s['rate']:5.1f}+/-{s['rate_sd']:4.1f}  time {s['time']:6.2f}+/-{s['time_sd']:4.2f}s  relB {s['relbytes']:4.1f}%  relT {s['reltime']:4.1f}%")
    print(f"HEADLINES delta_vs_{best_base} {delta} pts | time_spread {spread:.1f}% | relbytes {summ['patient']['relbytes']}% | reltime {summ['patient']['reltime']}%")
if __name__ == "__main__": main()
