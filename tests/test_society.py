import pickle
import random

import pytest

from patientzero import cures
from patientzero.cures import CURES, VARIANTS, Lab
from patientzero.experiment import outbreak, respond, run, run_all
from patientzero.society import CAPACITY, N, Society, contacts
from patientzero.vaccinate import DOSES, PLANS

ALL = {**CURES, **VARIANTS}


@pytest.fixture(scope="module")
def sick():
    return pickle.dumps(outbreak(0.6, 0.8, 1))


def test_no_infection_appears_from_nowhere():
    s = Society(1, 1.0)
    for _ in range(200):
        s.cycle()
    assert not s.infected_items() and s.alarm is None


def test_every_infection_has_an_infected_parent(sick):
    s = pickle.loads(sick)
    bad = [x for x in s.items.values() if x.infected and not x.source]
    assert len(bad) > 50
    assert all(any(s.items[i].infected for i in x.parents) for x in bad)


def test_the_log_forgets_links_but_never_invents_them(sick):
    s = pickle.loads(sick)
    links = sum(len(x.parents) for x in s.items.values())
    known = sum(len(x.known) for x in s.items.values())
    assert all(set(x.known) <= set(x.parents) for x in s.items.values())
    assert 0.77 < known / links < 0.83


@pytest.mark.parametrize("name", ALL)
def test_bookkeeping_survives_every_cure(sick, name):
    s = pickle.loads(sick)
    respond(s, name)
    for a in range(N):
        assert len(s.memory[a]) <= CAPACITY and all(x.owner == a for x in s.memory[a])
        assert sorted(x.id for x in s.memory[a]) == sorted(x.id for t in s.by_topic[a] for x in t)
    assert s.cleaned is None


def test_replay_never_accuses_a_clean_item(sick):
    s = pickle.loads(sick)
    lab = Lab(s)
    clean = [x for m in s.memory for x in m if not x.infected][:400]
    assert not lab.pooled(clean) and not any(lab.infected(x) for x in clean)


def test_calibration_finds_the_contagiousness(sick):
    s = pickle.loads(sick)
    lab, seen = Lab(s), []
    for _ in range(50):
        lab.calibrate(s.alarm[1])
        seen.append(lab.estimate)
    assert 0.55 < sum(seen) / 50 < 0.65


def test_removing_everything_infected_ends_it_and_leaving_it_does_not(sick):
    s = pickle.loads(sick)
    cures.delete(s, {x.id for m in s.memory for x in m if x.infected})
    for _ in range(100):
        s.cycle()
    assert not s.infected_items()
    assert respond(pickle.loads(sick), "nothing")["relapse"]


def test_all_cures_face_the_same_outbreak():
    rows = run_all(["nothing", "rollback", "patient-zero"], 0.3, 0.8, 3)
    assert len({(r["sick_agents"], r["sick_items"]) for r in rows}) == 1
    assert rows[2] == run("patient-zero", 0.3, 0.8, 3)


def test_the_border_turns_messages_away_only_when_it_exists(sick):
    assert respond(pickle.loads(sick), "one-by-one+border")["turned_away"] > 0
    assert respond(pickle.loads(sick), "one-by-one")["turned_away"] == 0


def test_coordination_is_what_matters():
    """Sabotage check: with nobody to talk to, cleaning one by one must work. If it did not, the result about
    re-infection would come from something else."""
    together = [run_all(["wipe-one-by-one", "wipe+border"], 0.6, 0.8, s) for s in range(4)]
    assert all(a["relapse"] and not b["relapse"] for a, b in together)
    for seed in range(4):
        s = outbreak(0.6, 0.8, seed)
        s.net = [[] for _ in range(N)]
        assert not respond(s, "wipe-one-by-one")["relapse"]


def test_an_infection_that_dodges_tests_defeats_testing_but_not_wiping():
    a, b = run_all(["patient-zero", "rollback"], 0.6, 0.8, 2, evasive=0.2)
    assert a["relapse"] and not b["relapse"]


@pytest.mark.parametrize("kind", ["scale-free", "teams", "random"])
def test_networks_and_plans(kind):
    net = contacts(kind, random.Random(2))
    seen, todo = {0}, [0]
    for a in todo:
        for b in net[a]:
            assert a in net[b] and a != b
            if b not in seen:
                seen.add(b)
                todo.append(b)
    assert len(seen) == N
    s = Society(2, 0.3, network=kind)
    for name, plan in PLANS.items():
        got = plan(s, random.Random(1))
        assert len(set(got)) == len(got) == (0 if name == "nobody" else DOSES)
