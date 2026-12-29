"""A society of agents that remember and talk. Infection is a probability per exposure, never a real payload."""
from __future__ import annotations

import random

N = 50
TOPICS = 15
WINDOW = 3  # most recent own memories, always reread
RETRIEVE = 3  # further memories on the topic of the task
CAPACITY = 150  # older memories are forgotten
SEND = 0.5  # chance that a result is also sent to one contact
NOTICE = 0.004  # chance that somebody notices an infected result
START = 60  # when the infected document arrives


class Item:
    __slots__ = ("id", "owner", "topic", "born", "infected", "parents", "known", "source")

    def __init__(self, id, owner, topic, born, infected, parents, known, source=False):
        self.id, self.owner, self.topic, self.born, self.infected = id, owner, topic, born, infected
        self.parents, self.known, self.source = parents, known, source


def contacts(kind, rng, n=N):
    """Who may message whom."""
    links = [set() for _ in range(n)]

    def join(a, b):
        links[a].add(b)
        links[b].add(a)
    if kind == "scale-free":
        ends = [0, 1]
        join(0, 1)
        for a in range(2, n):
            for b in {rng.choice(ends) for _ in range(2)}:
                join(a, b)
                ends += [a, b]
    elif kind == "teams":  # teams of ten with a lead; leads talk to each other
        for a in range(n):
            lead = a - a % 10
            if a != lead:
                join(a, lead)
                join(a, lead + 1 + (a - lead) % 9)
            else:
                for other in range(0, n, 10):
                    if other != a:
                        join(a, other)
    elif kind == "random":
        for a in range(1, n):
            join(a, rng.randrange(a))
        while sum(map(len, links)) < 4 * n:
            a, b = rng.sample(range(n), 2)
            join(a, b)
    for a in range(n):
        links[a].discard(a)
    return [sorted(x) for x in links]


class Society:
    def __init__(self, seed, p, q=1.0, network="scale-free", notice=NOTICE):
        self.rng = random.Random(seed)
        self.net = contacts(network, self.rng)
        self.p, self.q, self.notice = p, q, notice
        self.memory: list[list[Item]] = [[] for _ in range(N)]
        self.by_topic = [[[] for _ in range(TOPICS)] for _ in range(N)]  # the same memories, filed by topic
        self.susceptible = [1.0] * N  # lowered by hardening
        self.window = WINDOW
        self.now = self.count = 0
        self.items: dict[int, Item] = {}
        self.new_infected: list[int] = []  # infected results per cycle
        self.alarm = None  # (cycle, item)
        self.cleaned = None  # if set: agents already cleaned, which refuse messages from the others
        self.turned_away = 0
        self.ever = set()  # agents that ever produced an infected result

    def add(self, owner, topic, infected, parents, source=False):
        known = [x.id for x in parents if self.rng.random() < self.q]
        it = Item(self.count, owner, topic, self.now, infected, [x.id for x in parents], known, source)
        self.count += 1
        self.items[it.id] = it
        m = self.memory[owner]
        m.append(it)
        self.by_topic[owner][topic].append(it)
        if len(m) > CAPACITY:
            old = m.pop(1 if m[0].source else 0)  # a planted document stays until somebody deletes it
            self.by_topic[owner][old.topic].remove(old)
        return it

    def plant(self):
        """The outbreak starts with one document in one ordinary agent's memory."""
        owner = self.rng.randrange(N)
        src = self.add(owner, self.rng.randrange(TOPICS), True, [], source=True)
        m = self.memory[owner]
        m.insert(0, m.pop())
        self.refile(owner)
        self.source = src
        return src

    def refile(self, a):
        self.by_topic[a] = [[] for _ in range(TOPICS)]
        for x in self.memory[a]:
            self.by_topic[a][x.topic].append(x)

    def reads(self, a, topic):
        m = self.memory[a]
        got = m[-self.window:] if self.window else []
        seen = {x.id for x in got}
        # relevance does not fade with age: any memory on the topic can come back, however old
        on_topic = [x for x in self.by_topic[a][topic] if x.id not in seen]
        got += self.rng.sample(on_topic, min(RETRIEVE, len(on_topic)))
        if m and m[0].source and m[0].topic == topic and m[0] not in got:
            got.append(m[0])
        return got

    def cycle(self, active=None):
        rng, new = self.rng, 0
        self.fresh = []  # results written this cycle
        for a in range(N) if active is None else active:
            topic = rng.randrange(TOPICS)
            read = self.reads(a, topic)
            risk = self.p * self.susceptible[a]
            cause = None
            for x in read:
                if x.infected and rng.random() < risk:
                    cause = x
                    break
            it = self.add(a, topic, cause is not None, read)
            self.fresh.append(it)
            if cause is not None:
                new += 1
                self.ever.add(a)
                if self.alarm is None and rng.random() < self.notice:
                    self.alarm = (self.now, it)
            if self.net[a] and rng.random() < SEND:
                to = rng.choice(self.net[a])
                if self.cleaned is not None and to in self.cleaned and a not in self.cleaned:
                    self.turned_away += 1
                else:
                    self.add(to, topic, it.infected, [it])
        self.new_infected.append(new)
        self.now += 1

    def infected_items(self):
        return sum(x.infected for m in self.memory for x in m)
