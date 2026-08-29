"""Reviewers 26A and 26B, budget provenance: how the budget is set and how sensitive
Patient is to the recipe. Pilot-percentile sweep plus a per-workflow exact-budget
reference, 10 seeds at the primary operating point."""
import json, statistics, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from patient.emulator import make_workload, run, pilot_budget

SEEDS = list(range(10))
K = 24
M = 4
LOAD = 1.5

def score(budget):
    rates, times = [], []
    for seed in SEEDS:
        wfs = make_workload(seed, K)
        res = run("patient", wfs, m=M, load=LOAD, budget=budget, seed=seed)
        rates.append(100.0 * sum(r["reliable"] for r in res) / len(res))
        times.append(statistics.mean(r["t"] for r in res))
    return round(statistics.mean(rates), 1), round(statistics.stdev(rates), 1), round(statistics.mean(times), 2)

def main():
    rows = []
    for pct in (50, 60, 75, 90):
        b = pilot_budget(7, n_pilot=20, pct=pct)
        r, sd, t = score(b)
        rows.append(dict(recipe=f"p{pct}/20 pilots", budget=b, rate=r, rate_sd=sd, time=t))
    for npi in (5,):
        b = pilot_budget(7, n_pilot=npi, pct=75)
        r, sd, t = score(b)
        rows.append(dict(recipe=f"p75/{npi} pilots", budget=b, rate=r, rate_sd=sd, time=t))
    r, sd, t = score(None)  # per-workflow exact reliability bytes, the oracle-budget reference
    rows.append(dict(recipe="exact per-workflow", budget=-1, rate=r, rate_sd=sd, time=t))
    json.dump(dict(config=dict(seeds=len(SEEDS), k=K, m=M, load=LOAD), rows=rows),
              open("results/budget_recipe.json", "w"), indent=1)
    for row in rows:
        print(f"{row['recipe']:20s} B={row['budget']:>7}  rate {row['rate']:5.1f}+/-{row['rate_sd']:4.1f}  time {row['time']:5.2f}s")

if __name__ == "__main__":
    main()
