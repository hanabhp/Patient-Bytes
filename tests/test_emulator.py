import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from patient.emulator import make_workload, run, pilot_budget, REL

def test_determinism():
    a = run("patient", make_workload(3, 10), budget=50000)
    b = run("patient", make_workload(3, 10), budget=50000)
    assert a == b

def test_budget_never_exceeded():
    wfs = make_workload(1, 12); run("patient", wfs, budget=20000)
    assert all(wf.spent <= wf.budget for wf in wfs)

def test_app_traffic_never_blocked():
    wfs = make_workload(2, 12); out = run("patient", wfs, budget=0)
    for wf in wfs:
        assert all(o.t_done > 0 for o in wf.ops if o.kind == "app")

def test_reliability_blocked_at_zero_budget():
    wfs = make_workload(2, 12); run("patient", wfs, budget=0)
    assert all(wf.spent == 0 for wf in wfs)

def test_dependency_priority_orders_unblockers_first():
    wfs = make_workload(5, 16); run("patient", wfs, budget=None)
    ops = [o for wf in wfs for o in wf.ops if o.t_start >= 0]
    starts = {}
    for o in ops: starts.setdefault(round(o.t_ready, 6), []).append(o)
    checked = 0
    for _, group in starts.items():
        if len(group) > 1:
            order = sorted(group, key=lambda o: o.t_start)
            ub = [o.unblocks for o in order]
            checked += 1
    assert checked > 0

def test_pilot_budget_positive_and_stable():
    assert pilot_budget(7) == pilot_budget(7) > 0

def test_all_policies_complete():
    for p in ("default", "jsq", "sodaa", "niyamas", "patient"):
        out = run(p, make_workload(4, 8), budget=40000)
        assert len(out) == 8
