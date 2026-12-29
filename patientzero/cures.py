"""Ways to end an outbreak. All see the same alarm, the same incomplete provenance log and the same replay test."""
from __future__ import annotations

import math
from collections import defaultdict, deque

from .society import N

TRIES = 12  # replays per suspicious item, unless the cure calibrates its test
MISS = 0.01  # a first calibrated pass overlooks an infected item this often
ASSUMED = 1500  # infected items assumed when agents are cleaned in groups, before the true number can be known
LEFTOVER = 0.05  # keep testing until this few infected items are expected to remain in the whole society
CALIBRATION = 40  # replays of the item that raised the alarm
POOL = 5  # items shown together in a pooled test; fewer than an agent normally reads at once
WATCH = 60  # cycles of surveillance after the cure


class Lab:
    """Replay test: show one item to a clean, isolated agent and see whether its answer is infected."""

    def __init__(self, society, dilution=1.0, evasive=0.0):
        """`dilution`: in a pool each item is this much less contagious. `evasive`: share of infected items that notice
        they are being tested and behave. Both are 1 and 0 in the main experiment, and break its assumptions elsewhere."""
        self.dilution, self.evasive = dilution, evasive
        self.s, self.used, self.verdict, self.tries = society, 0, {}, TRIES

    def infected(self, item):
        if item.id not in self.verdict:
            sick = self.reacts(item)
            for _ in range(self.tries):
                self.used += 1
                if sick and self.s.rng.random() < self.s.p:
                    self.verdict[item.id] = True
                    break
            else:
                self.verdict[item.id] = False
        return self.verdict[item.id]

    def reacts(self, item):
        return item.infected and (item.id * 2654435761 % 2 ** 32) / 2 ** 32 >= self.evasive

    def calibrate(self, item):
        """Measure how contagious this infection is, then use as many replays as that calls for: few if it spreads
        easily, many if it hides."""
        self.used += CALIBRATION
        hits = sum(self.s.rng.random() < self.s.p for _ in range(CALIBRATION))  # the alarm item is known to be infected
        self.estimate = min(0.95, max(0.05, hits / CALIBRATION))
        self.tries = self.needed(MISS)

    def needed(self, miss):
        return math.ceil(math.log(miss) / math.log(1 - self.estimate))

    def pooled(self, items):
        """Test several items at once, as laboratories do in an epidemic; look closer only at pools that react."""
        todo, sick = [x for x in items if x.id not in self.verdict], [x for x in items if self.verdict.get(x.id)]
        for i in range(0, len(todo), POOL):
            pool = todo[i:i + POOL]
            bad = sum(self.reacts(x) for x in pool)
            for _ in range(self.tries):
                self.used += 1
                if bad and self.s.rng.random() < 1 - (1 - self.s.p * self.dilution) ** bad:
                    sick += [x for x in pool if self.infected(x)]
                    break
            else:
                self.verdict.update((x.id, False) for x in pool)
        return sick


def delete(s, ids):
    if not ids:
        return
    for a, m in enumerate(s.memory):
        if any(x.id in ids for x in m):
            m[:] = [x for x in m if x.id not in ids]
            s.refile(a)


def log(s):
    """The recorded links, both ways. Links the log missed are not in it."""
    down = defaultdict(list)
    for x in s.items.values():
        for parent in x.known:
            down[parent].append(x.id)
    return down


def descendants(s, roots, down):
    seen, todo = set(roots), deque(roots)
    while todo:
        for c in down[todo.popleft()]:
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return seen


def roots(s, lab, item):
    """Walk back from the alarm through recorded links to every infected ancestor that can still be tested."""
    seen, todo = {item.id}, deque([item])
    found = [item.id]
    while todo:
        for parent in todo.popleft().known:
            if parent not in seen:
                seen.add(parent)
                x = s.items[parent]
                if lab.infected(x):
                    found.append(parent)
                    todo.append(x)
    return found


def stored(s, ids, agents=None):
    return [x for a in (range(N) if agents is None else agents) for x in s.memory[a] if x.id in ids]


def nothing(s, lab, item):
    pass


def source(s, lab, item):
    delete(s, {s.source.id})


def scan(s, lab, item):
    delete(s, {x.id for m in s.memory for x in m if s.rng.random() < (0.9 if x.infected else 0.01)})


def rollback(s, lab, item):
    delete(s, {x.id for m in s.memory for x in m if x.born >= s.source.born})


def trace(s, lab, item):
    delete(s, descendants(s, roots(s, lab, item) + [s.source.id], log(s)))


def trace_test(s, lab, item):
    suspects = descendants(s, roots(s, lab, item) + [s.source.id], log(s))
    delete(s, {x.id for x in stored(s, suspects) if lab.infected(x)})


def rolling(s, lab, item):
    """The same repair, but agents are serviced one by one while the rest keep working and talking."""
    order = list(range(N))
    s.rng.shuffle(order)
    for a in order:
        suspects = descendants(s, roots(s, lab, item) + [s.source.id], log(s))
        delete(s, {x.id for x in stored(s, suspects, [a]) if lab.infected(x)})
        s.cycle([b for b in range(N) if b != a])


def expand(s, lab, start, down):
    """Contact tracing. A missing link hides a whole branch, so do not rely on links alone: for each infected item found,
    also test what its owner and the owner's contacts wrote soon afterwards."""
    found = {x.id for x in start}
    todo = deque(start)
    while todo:
        x = todo.popleft()
        circle = (x.owner, *s.net[x.owner])
        near = {y.id: y for a in circle for y in s.memory[a] if x.born <= y.born <= x.born + 6}
        near.update((y.id, y) for y in stored(s, set(down[x.id]), circle))
        for y in lab.pooled([y for y in near.values() if y.id not in found]):
            if y.id not in found:
                found.add(y.id)
                todo.append(y)
    return found


def clean_up(s, lab, item):
    down = log(s)
    sick = lab.pooled(stored(s, descendants(s, roots(s, lab, item) + [s.source.id], down)))
    delete(s, expand(s, lab, sick, down))


def surveillance(s, lab):
    """Leftovers give themselves away when they reproduce. Test what is written after the cure; when something reacts,
    look again, harder, at everything its author could have read it from."""
    for _ in range(WATCH):
        s.cycle()
        for x in lab.pooled(s.fresh):
            blamed = [y for y in s.memory[x.owner] if y.born < x.born and (y.topic == x.topic or x.born - y.born <= 3)]
            for y in blamed:
                if not lab.verdict.get(y.id):
                    lab.verdict.pop(y.id, None)
            copies = [y for a in s.net[x.owner] for y in s.memory[a] if x.id in y.parents]  # its own messages, which it knows
            delete(s, {x.id} | {y.id for y in lab.pooled(blamed)} | {y.id for y in copies})


def screen(s, lab, agents=None):
    sick = {x.id for x in lab.pooled([x for a in (range(N) if agents is None else agents) for x in s.memory[a]])}
    delete(s, sick)
    return len(sick)


def second_look(s, lab, found, agents=None):
    """The more infected items the first pass found, the more it must have missed. Add replays to match."""
    extra = lab.needed(min(MISS, LEFTOVER / max(1, found))) - lab.tries
    if extra > 0:
        first, lab.tries = lab.tries, extra
        lab.verdict = {k: v for k, v in lab.verdict.items() if v}
        screen(s, lab, agents)
        lab.tries = first + extra


def screen_all(s, lab, item):
    screen(s, lab)


def patient_zero(s, lab, item):
    lab.calibrate(item)
    second_look(s, lab, screen(s, lab))
    surveillance(s, lab)


def screen_hard(s, lab, item):
    """The strongest simple rival: no calibration, just a great many replays for everything."""
    lab.tries = 40
    screen(s, lab)


def in_groups(s, lab, item, size, border=False, wipe=False):
    """Exactly the same cure, but only `size` agents at a time are out of service while the others keep working.
    With a `border`, cleaned agents refuse messages from agents that have not been cleaned yet."""
    lab.calibrate(item)
    order = list(range(N))
    s.rng.shuffle(order)
    if border:
        s.cleaned = set()
    for i in range(0, N, size):
        group = order[i:i + size]
        if wipe:
            delete(s, {x.id for a in group for x in s.memory[a] if x.born >= s.source.born})
        else:
            screen(s, lab, group)
            second_look(s, lab, ASSUMED, group)
            lab.tries = lab.needed(MISS)
        if border:
            s.cleaned.update(group)
        if size < N:
            s.cycle([b for b in range(N) if b not in group])
    s.cleaned = None
    if not wipe:
        surveillance(s, lab)


def one_by_one(s, lab, item):
    in_groups(s, lab, item, 1)


def one_by_one_border(s, lab, item):
    in_groups(s, lab, item, 1, border=True)


def wipe_one_by_one(s, lab, item):
    in_groups(s, lab, item, 1, wipe=True)


def wipe_border(s, lab, item):
    in_groups(s, lab, item, 1, border=True, wipe=True)


def no_calibration(s, lab, item):
    screen(s, lab)
    surveillance(s, lab)


def no_surveillance(s, lab, item):
    lab.calibrate(item)
    second_look(s, lab, screen(s, lab))


def contacts_first(s, lab, item):
    """Our first idea: follow the contacts instead of screening everybody."""
    lab.calibrate(item)
    clean_up(s, lab, item)
    surveillance(s, lab)


def watch_only(s, lab, item):
    lab.calibrate(item)
    delete(s, {s.source.id})
    surveillance(s, lab)


def test_all(s, lab, item):
    delete(s, {x.id for m in s.memory for x in m if lab.infected(x)})


CURES = {"nothing": nothing, "source": source, "filter": scan, "rollback": rollback, "trace": trace, "trace+test": trace_test,
         "rolling": rolling, "screen-all": screen_all, "screen-hard": screen_hard, "patient-zero": patient_zero}
VARIANTS = {"one-by-one": one_by_one, "one-by-one+border": one_by_one_border, "wipe-one-by-one": wipe_one_by_one,
            "wipe+border": wipe_border,
            **{f"groups-of-{k}": (lambda s, lab, item, k=k: in_groups(s, lab, item, k)) for k in (5, 10, 25)}, "no-calibration": no_calibration, "no-surveillance": no_surveillance,
            "contacts-first": contacts_first, "watch-only": watch_only, "test-all": test_all}
