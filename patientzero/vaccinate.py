"""If only a few agents can be hardened in advance, which ones?  python -m patientzero.vaccinate --seeds 0 40"""
import argparse
import csv
import random
from collections import defaultdict

from .society import N, START, Society

DOSES, STRENGTH, SPREAD = 5, 0.1, 200  # agents hardened; how susceptible they remain; cycles until we count the sick


def nobody(s, r):
    return []


def anybody(s, r):
    return r.sample(range(N), DOSES)


def best_connected(s, r):
    return sorted(range(N), key=lambda a: -len(s.net[a]))[:DOSES]


def friends(s, r):
    """Ask random agents to name a contact, and harden the contact. Needs no map: well-connected agents get named more."""
    chosen = []
    while len(chosen) < DOSES:
        a = r.choice(s.net[r.randrange(N)])
        if a not in chosen:
            chosen.append(a)
    return chosen


def bridges(s, r):
    """Agents on the most shortest paths."""
    score = [0.0] * N
    for src in range(N):
        order, paths, back, dist = [], [0] * N, [[] for _ in range(N)], [-1] * N
        paths[src], dist[src], queue = 1, 0, [src]
        for v in queue:
            order.append(v)
            for w in s.net[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    queue.append(w)
                if dist[w] == dist[v] + 1:
                    paths[w] += paths[v]
                    back[w].append(v)
        share = [0.0] * N
        for w in reversed(order):
            for v in back[w]:
                share[v] += paths[v] / paths[w] * (1 + share[w])
            if w != src:
                score[w] += share[w]
    return sorted(range(N), key=lambda a: -score[a])[:DOSES]


PLANS = {"nobody": nobody, "random": anybody, "best-connected": best_connected, "bridges": bridges, "named by others": friends}


def run(plan, network, p, seed):
    s = Society(seed, p, 1.0, network, notice=0)
    for a in PLANS[plan](s, random.Random(seed + 10 ** 6)):
        s.susceptible[a] = STRENGTH
    for _ in range(START):
        s.cycle()
    s.plant()
    for _ in range(SPREAD):
        s.cycle()
    return {"plan": plan, "network": network, "p": p, "seed": seed, "sick_agents": len(s.ever)}


def _go(a):
    return run(*a)


def main():
    from .experiment import pooled_map
    a = argparse.ArgumentParser()
    a.add_argument("--seeds", nargs=2, type=int, default=(0, 40))
    a.add_argument("--p", nargs="+", type=float, default=[0.3, 0.45])
    a.add_argument("--out")
    a = a.parse_args()
    networks = ("scale-free", "teams", "random")
    rows = pooled_map(_go, [(k, n, p, s) for k in PLANS for n in networks for p in a.p for s in range(*a.seeds)])
    if a.out:
        with open(a.out, "w", newline="") as f:
            w = csv.DictWriter(f, rows[0].keys())
            w.writeheader()
            w.writerows(rows)
    cell = defaultdict(list)
    for r in rows:
        cell[r["plan"], r["network"], r["p"]].append(r["sick_agents"])
    heads = [(n, p) for n in networks for p in a.p]
    print("mean number of sick agents (of 50)\n" + " " * 17 + "".join(f"{n} {p}".rjust(16) for n, p in heads))
    for k in PLANS:
        print(f"{k:17}" + "".join(f"{sum(cell[k, n, p]) / len(cell[k, n, p]):.1f}".rjust(16) for n, p in heads))


if __name__ == "__main__":
    main()
