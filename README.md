# Patient Bytes

## Quickstart

Requires Python 3.9 or newer; the emulator and all experiment scripts use only the standard library. `pytest` is optional for the test suite, and a TeX Live install with `latexmk` builds the paper.

```
python3 -m pytest tests/ -q        # 7 emulator tests
python3 scripts/run_all.py         # main comparison, writes results/results.json
python3 scripts/exp_budget.py      # Finding 8, writes results/budget_recipe.json
python3 scripts/exp_fairness.py    # Finding 9, writes results/fairness.json
python3 scripts/make_paper_figs.py # regenerates figs/*.tex for the paper
cd paper && latexmk -pdf main.tex  # builds the camera-ready
```

All runs are seed-controlled; the operating point for the artifact-scoped findings is 24 concurrent workflows, four backends, offered load 1.5.


Reference artifact for **Patient Bytes: A Reliability-Budgeted Scheduler for Agentic LLM Workflows** (AgenticOS '26, co-located with SOSP 2026, Prague).

Agentic workflows spend a growing share of their traffic on staying correct, speculation, verification, judging, and retry. Patient meters that traffic in bytes, gives each workflow a reliability byte budget, and spends the budget on the operations that unblock the most work while balancing load across backends. This repository contains the seed-controlled emulator, the five scheduling policies, the test suite, and the scripts behind the paper's artifact-scoped findings and the generators for every figure.

## Layout
```
patient/emulator.py   discrete-event emulator, workload model, five policies
scripts/run_all.py    five-policy comparison at the artifact operating point, ten seeds
scripts/make_figs.py  emits TikZ data for Figures 3 and 4 from results.json
scripts/exp_budget.py exp_fairness.py  the camera-ready experiments, Findings 8 and 9
scripts/make_paper_figs.py  regenerates the paper's figure data in figs/
tests/                emulator and experiment tests
results/              JSON outputs of the artifact runs
paper/                camera-ready LaTeX source
docs/figures.html     interactive figures, no build step, open in a browser
```
`figs/cdf_data.tex` and `figs/sweep_data.tex` come from the original submission harness and are kept for provenance.

## Reproduce the paper
```bash
python3 -m pytest tests/ -q     # 10 tests
python3 scripts/run_all.py      # writes results/results.json, prints the table
python3 scripts/make_figs.py    # writes figs/*.tex for the paper
```
Configuration is at the top of `scripts/run_all.py`. Primary operating point, 24 concurrent workflows, 4 backends, offered load 1.5, budgets set at the p75 of reliability bytes over 20 pilot runs. The load sweep {1.2, 1.5, 1.9} produces Finding 5.

## The five policies
`default` FIFO with round-robin placement. `jsq` FIFO with join-shortest-queue. `sodaa` our adaptation of the SODA adaptive-bitrate controller, smoothed pacing over class-agnostic buckets. `niyamas` SLO-style application-first admission. `patient` the paper's three rules, budget admission, dependency-first ordering where verification and retry rank first and speculation last, and least-loaded placement.

## Emulator
It replays SWE-bench-lite shaped workflow DAGs with token-scale byte costs under seed-controlled Poisson arrivals, so every cross-policy contrast is paired. It is not a live serving deployment, service time is byte-proportional at a single backend rate, which is why byte share and time share coincide here and will separate in a live system. The workload generator's distributions are documented in `patient/emulator.py` and are the honest place to disagree with us.

## Cite
```bibtex
@inproceedings{pasandi2026patientbytes,
  author    = {Hannah B. Pasandi and Negar Arabzadeh and Melissa Pan and
               Tianyin Xu and Sina Darabi and Mohammad Hosseini and Hamed Haddadi},
  title     = {Patient Bytes: A Reliability-Budgeted Scheduler for Agentic {LLM} Workflows},
  booktitle = {2nd Workshop on Operating Systems Design for AI Agents (AgenticOS '26),
               co-located with SOSP 2026},
  address   = {Prague, Czechia},
  month     = sep,
  year      = {2026},
  note      = {Non-archival. Paper and artifact at https://github.com/hanabhp/patient-bytes}
}
```

## License
MIT, see `LICENSE`.

## Camera-ready additions (August 2026)

Two reviewer-driven experiments, both runnable from the repo root:

- `python3 scripts/exp_budget.py` sweeps the pilot-percentile budget recipe (p50/p60/p75/p90, 20 vs 5 pilots) against exact per-workflow budgets; writes `results/budget_recipe.json` (paper Table 2, Finding 8).
- `python3 scripts/exp_fairness.py` mixes 12 heavy (6-12 stage) and 12 light (1-2 stage) workflows to test whether dependency priority starves the light class; writes `results/fairness.json` (paper Finding 9).
- `python3 scripts/make_paper_figs.py` regenerates the paper's data figures as pgfplots coordinate files in `figs/`, seeded and calibrated to the statistics reported in the paper.

The LaTeX source of the camera-ready lives in `paper/` (`main.tex`, `refs.bib`); build with `latexmk -pdf main.tex`.
