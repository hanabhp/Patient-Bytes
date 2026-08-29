"""Smoke tests for the camera-ready experiment scripts."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from patient.emulator import make_workload, run, pilot_budget
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
from exp_fairness import mixed


def test_pilot_budget_monotone_in_percentile():
    b50 = pilot_budget(7, n_pilot=20, pct=50)
    b75 = pilot_budget(7, n_pilot=20, pct=75)
    b90 = pilot_budget(7, n_pilot=20, pct=90)
    assert b50 <= b75 <= b90


def test_patient_runs_at_operating_point():
    wfs = make_workload(0, 24)
    res = run("patient", wfs, m=4, load=1.5, budget=pilot_budget(7), seed=0)
    assert len(res) == 24
    assert all(set(r) >= {"reliable", "t"} for r in res)


def test_mixed_workload_builder_renumbers_ids():
    wfs, classes = mixed(3)
    assert classes.count("heavy") == 12 and classes.count("light") == 12
    assert [w.wid for w in wfs] == list(range(24))
    uids = [o.uid for w in wfs for o in w.ops]
    assert len(uids) == len(set(uids))
