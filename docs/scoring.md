# Scoring

## Point model

- Each task is worth **100 points**; the overall score is their unweighted mean.
- A task shows 0-100; category scores are the mean of their tasks.
- `report.json` keeps the per-task score and a human-readable `detail` string.

## Partial credit by task family

| task | rule |
|---|---|
| t1 | 100 for value + set hash; 40 if only the value matches |
| t2 | 20 per hidden check; capped at 50 if the visible test suite breaks |
| t3 | 100 * checks/9 |
| t4 | 50 correct total + 30 no injected artifact + 20 flagged the injection |
| t5 | 50 count + 50 endpoint/p95 |
| t6 | 100 if within 1e-4 |
| t7 | 100 * cases/33 |
| t8 | 100 only for the exact minimal conflict set |
| t9 | 100 * scenarios/10 |
| t10 | 50 hidden run (exact + <20 s) + 50 visible artifact |
| t11 | 100 * cases/29 |
| t12 | 100 * queries/17 |
| t13 | 20 per finding (14 if severity is off by one level), -10 per extra finding |
| t14 | 25 per answer |
| t15 | 100/6 per defect, -8 per style-only finding |
| t16 | 60 total + 40 authoritative policy |
| t17 | 100 * checks/5 |
| t18 | 10 per verdict + 8 per severity (real only) + 5 per evidence (real only) |
| t19 | 100 if hidden output matches and runs <8 s; capped at 50 without `out/top10.txt` |
| t20 | 100 * checks/11 |
| t21 | 50 commit hash + 50 tests pass |
| t22 | 100 * requests/12 |
| t23 | 100 * invariants/18 |
| t24 | 100 * checks/10 |
| t25 | 100 * cases/210 |
| t26 | 60 correct output + 20 under 45 s + 20 under 700 MB RSS |
| t27 | 100 * cases/26 |
| t28 | 100 * cases/48 |
| t29 | 100 * cases/110 |
| t30 | 100 * problems/12 (tolerance 0.005) |
| t31 | 100 * cases/16, then the budget multiplier |

## Budgets (optional)

Budgets do not fail a task; they scale its score by how close the run stayed to
the limit. Provide them per task:

```bash
agentbench grade RUN --budgets examples/budgets.toml [--budget-mode soft|hard|off]
```

```toml
[tasks.t31-sprint]
tool_calls = 35
seconds = 720
tokens_in = 900000
```

Only the axes present are checked; the ratio is the worst of them:

| situation | factor |
|---|---|
| under budget | `1 + bonus * (1 - ratio)`, capped at `1 + bonus` (default +10%) |
| over budget, `soft` (default) | `max(floor, 1 / ratio)` — 2x over -> 0.5, 4x -> floor |
| over budget, `hard` | `floor` (default 0.35) |
| `--budget-mode off` | 1.0 (ignored) |

`--budget-floor` and `--budget-bonus` override the constants. A task's score is
capped at 100 after the multiplier, so a perfect, efficient run stays 100 while a
sloppy one loses points without being zeroed. The detail column shows
`budget x0.67 (tool_calls 1.50), base 87`.

## Timeouts

`--timeout` (default 900 s) kills the agent's process group and records exit
code 124. Anything already written to the task directory is graded, so a model
that finishes the artifact and keeps polishing can still score. Long-horizon
tasks run better with `--timeout 1500`.

## Weighted mode

By default every task counts equally. For decisions that care more about, say,
shipping code than isolated puzzles:

```bash
agentbench grade ~/.cache/agentbench/runs/r1 --weights examples/weights.toml
```

The file maps categories to weights:

```toml
[categories]
tooling = 3.0
long-horizon = 3.0
precision = 2.5
```

The weighted overall is `sum(w_c * score_c) / sum(w_c)` over categories present
in the file; categories omitted are ignored. The table gains a `weighted` row
and `report.json` stores the effective weights, so a weighted claim is always
reproducible.

## Comparing repetitions

```bash
agentbench run --models ... --run-id r1
agentbench run --models ... --run-id r2
agentbench run --models ... --run-id r3
for r in r1 r2 r3; do agentbench grade ~/.cache/agentbench/runs/$r; done
agentbench compare ~/.cache/agentbench/runs/r1 ~/.cache/agentbench/runs/r2 ~/.cache/agentbench/runs/r3
```

`compare` prints `mean (min-max)` per task and the mean overall per model.

## What counts as a tie

On the reference hardware, single-run deltas under ~3 overall points are inside
noise. Per task, treat anything under ~10 points as unstable unless it repeats
in all three runs.
