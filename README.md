# Patient Zero

An instruction that copies itself has spread through a society of AI agents that remember things and message each other.
How do you cure the *society*?

**Short answer: not one agent at a time.** The agents you have not treated yet re-infect the ones you have.

This is a simulation of how infections spread. It contains no language model and **no working attack**: infection is a
probability per exposure, as in epidemiology.

**See it happen:** download the project and open `demo/index.html`. You choose the cure.

## The result

50 agents, 400 outbreaks not used during development, half with a medium infection (30% chance per exposure) and half with
a strong one (60%).

| Cure | Medium: came back | Strong: came back | Clean memory kept |
|---|---|---|---|
| Delete the original document | 100% | 100% | 100% |
| Erase everything since the outbreak, one agent at a time | 95.5% | 100% | 26 to 49% |
| Test and clean, one agent at a time | 83.0% | 100% | 100% |
| Test and clean, 10 agents at a time | 21.5% | 66.5% | 100% |
| Test and clean, everyone at once (`patient-zero`) | 1.5% | 3.0% | 100% |
| Test and clean, one at a time, **clean border** | 1.0% | 10.0% | 100% |
| Far more tests, everyone at once (`screen-hard`) | 0% | 0% | 100% |
| Erase, one at a time, **clean border** | 0% | 0% | 26 to 49% |

A **clean border** means that treated agents refuse messages from agents not treated yet.

**What we learned**

1. **Coordination matters more than how well you clean.** Even erasing everything fails if it is done in turns. In a
   sabotage check where agents cannot message each other, cleaning in turns works, so the cause is re-infection.
2. **A clean border makes gradual cleaning possible.** Nobody has to stop everything at once.
3. **Following recorded links is fragile.** With a complete log, deleting every descendant of the source always worked, though
   it cost up to 96% of the clean memory. With 20% of links missing it failed in 94.5% (medium) and 99.5% (strong).
4. **Mildly contagious infections are the hard ones to find.** They spread, yet often pass a test. Measuring how contagious the
   infection is first, and testing to match, cut relapses of the medium infection from 28% to 1.5%.

The coordination result was the same on two other network shapes: cleaning in turns failed in 88 to 100% of outbreaks.

## Where our own method loses

- **Brute force is better at curing.** `screen-hard` had no relapse at all. Ours used 18% fewer tests on the medium infection and
  62% fewer on the strong one, but used more on the weakest infection we tried.
- **If pooled tests react half as well as expected,** ours relapses in 10 to 18% of outbreaks and `screen-hard` in 0 to 4%.
- **If the infection can recognise a test and hide, testing mostly fails.** With 2% of infected items hiding, ours relapsed in
  49% (medium) and 88% (strong). With 10%, almost always. Coordinated erasing still worked every time.
- **Our first idea failed.** Contact tracing (`contacts-first`) did worse than screening everybody.
- **Tests are not cheap.** A cure took 24,000 to 61,000 replays for 50 agents.

## If you can protect only 5 of 50 agents

Mean number of sick agents after 200 cycles, when five are hardened to a tenth of the normal risk:

| Who | Medium, hubs | Strong, hubs | Medium, teams | Strong, teams |
|---|---|---|---|---|
| Nobody | 17.2 | 49.9 | 12.8 | 49.9 |
| Five at random | 12.6 | 44.6 | 9.1 | 41.4 |
| The best connected | 7.3 | 42.4 | 6.2 | 11.3 |

Choosing the best-connected agents helps a lot against a medium infection. Against a strong one it helps only where the
society is made of teams joined by a few leads.

## Limits

- The model is ours and simple: every item has the same risk, agents are alike, and memory search ignores wording.
- The infection risks are chosen, not measured on today's models. [Tout (2026)](https://www.preprints.org/manuscript/202610.2588)
  measured self-sustaining spread for open 8B and 32B models in one setup. Other models may resist completely.
- Only 21 of 200 outbreaks of the weakest infection (15%) were noticed at all, so its numbers say little.
- The start of the outbreak and the original document are given to some rivals for free, in their favour.
- [EXPERIMENT.md](EXPERIMENT.md) holds the rules written before any result, and every change since.

## Closest work

- [MemSurgeon](https://arxiv.org/abs/2612.13381) and [MemAudit](https://arxiv.org/abs/2605.23723) find and remove poisoned entries in
  an agent's memory. Our question starts after that: what happens when repaired agents go back to their colleagues?
- [Airlock](https://arxiv.org/abs/2611.06727) traces a fault across agents and contains its effects while they work.
- [INFA-Guard](https://arxiv.org/abs/2601.14667) treats infected agents as a category of their own and rehabilitates them.
- Immunising the best-connected members of a network is a classic idea in epidemiology, not ours.

We searched for work on the order and coordination of cleaning and did not find any. That is not proof that none exists.

## Run it

```
pip install -e .[dev]
python -m pytest
python -m patientzero.experiment --seeds 0 20    # a quick look
sh run_experiments.sh                            # every number above, about 40 minutes
```

## Licence

Apache 2.0, see [LICENSE](LICENSE). Copyright 2026 smailerthegoat.
