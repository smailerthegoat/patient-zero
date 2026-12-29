# Experiment plan (written before any results existed)

**Question.** A malicious instruction has spread through a society of agents that remember things and message each
other. What cures the *society*, given that cleaned agents can be re-infected by their neighbours and that the record of
who told whom is incomplete?

**Model.** 50 agents on a scale-free contact network. Each work cycle an agent reads recent memories, memories on the
topic at hand, writes a result into its memory and sometimes sends it to a contact. Each infected item it reads infects
the result with probability `p`. No language model and no working payload is involved.

**Shared by every cure.** The same alarm (someone notices an infected output), the same delay before acting, the same
provenance log in which each link is recorded with probability `q`, and the same replay test: showing an item to a clean
agent reveals an infected one with probability `p` per try and never accuses a clean one.

| Cure | What it does | Similar to |
|---|---|---|
| `nothing` | | |
| `source` | Delete the original document (its identity is given for free) | the usual first reaction |
| `filter` | Delete whatever a content scanner flags: 90% sensitive, 1% false alarms | storage-time guards |
| `rollback` | Delete everything written since the outbreak began (its true start is given for free) | checkpoints |
| `trace` | Delete every recorded descendant of the source | cascade deletion |
| `trace+test` | Replay-test those descendants, delete only what fails | MemSurgeon, Airlock |
| `rolling` | `trace+test`, one agent after another while the others keep working | realistic maintenance |
| `patient-zero` | `trace+test`, then test outward from every infected item found, then a short *booster* in which all agents reread less memory, so that leftovers die out | ours |
| `test-all` | Replay-test every item there is | expensive upper bound |

**Measures.** Relapse (infected output in the last 50 of 400 cycles after the cure); clean memory kept; replay tests used.

**Kill rule.** If `trace+test` or `rollback` is as good as `patient-zero` on relapse and memory kept across the range of
`p` and `q`, our method adds nothing and the README must say so.

**Second question.** If only 5 of 50 agents can be hardened in advance, which 5?

**Seeds.** 0-99 for development. 1000-1199 for reported results, after the code is frozen.

---

## Changes made during development (seeds 0-99 only)

- **Harder memory.** At first, topic memories came back newest first, so old infections buried themselves. Now any memory
  on the topic can return, however old.
- **Our method changed.** Contact tracing and a "booster" were the original plan. Screening everybody worked better, so
  contact tracing is now only a comparison (`contacts-first`) and the booster is gone. `patient-zero` now means: measure how
  contagious the infection is, screen everybody with pooled tests, test again in proportion to what was found, then watch
  new results for 60 cycles.
- **New strongest rival, `screen-hard`.** Screens everybody with 40 replays each and no calibration.
- **New main question.** The same cure was applied to everybody at once (`patient-zero`), in groups, or one agent at a time
  (`one-by-one`), and with a *clean border*: cleaned agents refuse messages from agents not cleaned yet. The same with a plain
  wipe (`wipe-one-by-one`, `wipe+border`).
- **Assumptions to break.** Pooled tests that react half as well; an infection of which 2% or 10% recognises the test.

**Known before the final run:** `screen-hard` ties with `patient-zero` on relapse and memory. By the spirit of the kill rule,
our screening adds only cheaper testing. The final run is about coordination.
