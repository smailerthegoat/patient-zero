"""python -m patientzero.experiment --seeds 0 40"""
import argparse
import csv
import os
import pickle
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

from . import cures
from .cures import CURES, VARIANTS, Lab
from .society import NOTICE, START, Society

DELAY = 10  # cycles between the alarm and the response
AFTER = 400


def outbreak(p, q, seed, network="scale-free", notice=NOTICE):
    """A society from its first day to the moment the response begins, or None if nobody ever noticed anything."""
    s = Society(seed, p, q, network, notice)
    for _ in range(START):
        s.cycle()
    s.plant()
    while s.alarm is None and s.now < START + 600:
        s.cycle()
    if s.alarm is None:
        return None
    for _ in range(DELAY):
        s.cycle()
    return s


def respond(s, cure, dilution=1.0, evasive=0.0):
    clean = {x.id for m in s.memory for x in m if not x.infected}
    sick, sick_agents, began, lost = s.infected_items(), len(s.ever), s.now, set()
    lab, original = Lab(s, dilution, evasive), cures.delete

    def counted(society, ids):  # only what the cure deletes is a loss, not what is forgotten anyway
        lost.update(ids & clean)
        original(society, ids)
    cures.delete = counted
    try:
        {**CURES, **VARIANTS}[cure](s, lab, s.alarm[1])
    finally:
        cures.delete = original
    left = s.infected_items()
    while s.now < began + AFTER:
        s.cycle()
    return {"sick_agents": sick_agents, "sick_items": sick, "left": left, "relapse": int(sum(s.new_infected[-50:]) > 0),
            "kept": round(100 * (1 - len(lost) / len(clean)), 1), "tests": lab.used, "turned_away": s.turned_away}


def run_all(names, p, q, seed, network="scale-free", notice=NOTICE, dilution=1.0, evasive=0.0):
    """Every cure faces the very same outbreak, frozen at the moment of the response."""
    base = {"p": p, "q": q, "seed": seed, "network": network, "dilution": dilution, "evasive": evasive}
    s = outbreak(p, q, seed, network, notice)
    if s is None:
        return [{"cure": c, **base, "outbreak": 0} for c in names]
    frozen = pickle.dumps(s, pickle.HIGHEST_PROTOCOL)
    return [{"cure": c, **base, "outbreak": 1, **respond(pickle.loads(frozen), c, dilution, evasive)} for c in names]


def run(cure, *a, **k):
    return run_all([cure], *a, **k)[0]


def _go(a):
    return run_all(*a)


def pooled_map(f, jobs):
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", max(1, (os.cpu_count() or 2) - 4)))) as pool:
        return list(pool.map(f, jobs, chunksize=1))


def report(rows, cures, ps, qs):
    cell = defaultdict(list)
    for r in rows:
        if r["outbreak"]:
            cell[r["cure"], r["p"], r["q"]].append(r)
    heads = [(p, q) for p in ps for q in qs]
    for name, f in (("relapse %", lambda c: 100 * sum(r["relapse"] for r in c) / len(c)), ("clean memory kept %", lambda c: sum(r["kept"] for r in c) / len(c)),
                    ("sick agents when the cure starts", lambda c: sum(r["sick_agents"] for r in c) / len(c)),
                    ("replay tests", lambda c: sum(r["tests"] for r in c) / len(c))):
        print(f"\n{name}\n{'':18}" + "".join(f"p{p} q{q}".rjust(11) for p, q in heads))
        for cure in cures:
            print(f"{cure:18}" + "".join((f"{f(cell[cure, p, q]):.1f}" if cell[cure, p, q] else "-").rjust(11) for p, q in heads))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--seeds", nargs=2, type=int, default=(0, 40))
    a.add_argument("--p", nargs="+", type=float, default=[0.15, 0.3, 0.6])
    a.add_argument("--q", nargs="+", type=float, default=[1.0, 0.8, 0.5])
    a.add_argument("--cures", nargs="+", default=list(CURES))
    a.add_argument("--network", default="scale-free")
    a.add_argument("--notice", type=float, default=NOTICE)
    a.add_argument("--dilution", type=float, default=1.0)
    a.add_argument("--evasive", type=float, default=0.0)
    a.add_argument("--out")
    a = a.parse_args()
    jobs = [(a.cures, p, q, s, a.network, a.notice, a.dilution, a.evasive) for p in a.p for q in a.q for s in range(*a.seeds)]
    rows = [r for group in pooled_map(_go, jobs) for r in group]
    if a.out:
        with open(a.out, "w", newline="") as f:
            w = csv.DictWriter(f, max(rows, key=len).keys())
            w.writeheader()
            w.writerows(rows)
    report(rows, a.cures, a.p, a.q)


if __name__ == "__main__":
    main()
