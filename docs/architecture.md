# Architecture

```
src/agentbench/
  cli.py          command surface (build | list | run | grade | selftest | doctor)
  config.py       Settings, workspace resolution, clean CODEX_HOME writer
  runner.py       per-model lanes, task isolation, timeouts, port injection
  grading.py      per-task graders -> report.json + markdown tables
  selftest.py     reference solutions must score 100 on their graders
  fixtures/       deterministic task builders (26)
  reference/      reference implementations used by builders and selftest
  data_meta.json  task -> category map
```

## Invariants

1. **Determinism.** Every fixture is generated from a fixed seed. `agentbench
   build` twice produces byte-identical tasks and answers.
2. **Isolation.** Graders and expected outputs live in `hidden/`, never inside
   the task directory the model receives.
3. **Reachability.** Every grader must return 100 for a reference solution
   (`agentbench selftest`), otherwise the task is unfair.
4. **No LLM judge.** Scores come from hidden tests, exact outputs, runtime or
   memory measurements, or keyword-keyed findings.
5. **Partial credit.** Graders report `k/n` so a model's score is proportional
   to the work it completed.

## Runner details

- One thread per model; tasks run sequentially inside a lane.
- Each task gets a fresh copy under `runs/<run>/<slug>/<task>/`.
- `{{PORT}}` tokens in `task.md` are replaced with a stable per-(model, task)
  port so parallel lanes never collide.
- `CODEX_HOME` is generated with the magpie provider and the Chrome DevTools
  MCP; no memories, no user hooks, no previous session state.
- `--timeout` kills the process group and records exit code 124.

## Grading contract

A grader is a script `hidden/<id>/check.py` that receives the task directory (and
optionally key files) and prints one line:

```
SCORE 7/10
```

or

```
SCORE 94/100
```

`grading.py` maps that to a 0-100 score, adds `[TIMEOUT]` when the run exited
with 124/142, and aggregates by category using `data_meta.json`.
