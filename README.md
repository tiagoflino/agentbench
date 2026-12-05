# agentbench

[![ci](https://github.com/tiagoflino/agentbench/actions/workflows/ci.yml/badge.svg)](https://github.com/tiagoflino/agentbench/actions/workflows/ci.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

An agentic coding benchmark for comparing **local** and **cloud** coding agents
on the same harness. 30 tasks, 19 categories, executable graders — no LLM judge,
no vibes.

Built for the question "is my local model actually good enough?", the suite
deliberately includes tasks that frontier models do **not** fully solve: code
review without an oracle, multi-tool orchestration, a 210-case three-way merge,
and a 2M-row aggregate under a memory cap.

```
$ agentbench list
* t1-knapsack         algorithms
* t2-ledger           debugging
...
  t26-stream          performance
```

## Documentation

| | |
|---|---|
| [Methodology](docs/methodology.md) | what is measured, fairness, determinism, threats to validity |
| [Task catalog](docs/tasks.md) | all 26 tasks, checks, timeouts, references, category weights |
| [Scoring](docs/scoring.md) | point model, partial credit per task, weighted mode |
| [CLI reference](docs/cli.md) | commands, flags, env vars, exit codes |
| [Running](docs/running.md) | setup, lanes, 3-repetition protocol, artifacts, troubleshooting |
| [Adding tasks](docs/adding-tasks.md) | authoring guide |

## Install

```bash
brew install tiagoflino/agentbench/agentbench   # Homebrew tap
# or
pipx install agentbench-ai                      # PyPI
# or
uv tool install agentbench-ai

agentbench doctor
```

From source:

```bash
git clone https://github.com/tiagoflino/agentbench && cd agentbench
python3 -m pip install -e ".[dev]"
```

Requirements: Python 3.10+, an agent harness (`codex`, `claude`, `gemini`,
`opencode` or any CLI), and `npx` for the browser tasks. No gateway needed.

## Quickstart

Running `agentbench` with no arguments shows the command guide, what is already
built and a copy-pasteable example per command:

```
╭─ agentbench 0.4.2 ───────────────────────────────────────────────╮
│ tasks    not built yet                                           │
│ harness  codex                                                   │
│                                                                  │
│ $ agentbench build --only t1-knapsack,t14-logic                  │
│     generate a fast subset to try things out                     │
│ $ agentbench run --models "a,b" --run-id r1                      │
│     run all built tasks, one lane per model                      │
╰──────────────────────────────────────────────────────────────────╯
```

```bash
agentbench build                 # generate fixtures + hidden tests (~1 min, ~400 MB)
agentbench doctor                # check codex / gateway / git / npx
agentbench run --models "opencode-go/qwen3.8-flash,opencode-go/deepseek-v4.1-flash" \
               --run-id first
agentbench grade ~/.cache/agentbench/runs/first
# optional: emphasis on shipping over puzzles
agentbench grade ~/.cache/agentbench/runs/first --weights examples/weights.toml
# optional: penalise runs that blow a tool/token/time budget
agentbench grade ~/.cache/agentbench/runs/first --budgets examples/budgets.toml
```

Any harness works — Codex with or without a gateway, Claude Code, or your own CLI:

```bash
agentbench models --harness codex --filter qwen      # reads your Codex catalog
agentbench preflight --harness claude --models sonnet

agentbench run --models ...                          # uses your harness config (default)
agentbench run --provider-url http://127.0.0.1:3425 --models ...   # pin a provider (optional)
agentbench run --harness claude   --models "sonnet"
agentbench run --harness gemini   --models "gemini-2.5-pro"
agentbench run --harness opencode --models "opencode-go/qwen4-max"
agentbench run --harness cmd      --agent-cmd "aider --message {prompt} --model {model}" --models m
```

Every run preflights the models first (one cheap turn, or the gateway model list)
and aborts with suggestions when a model is not available; `--no-preflight`
skips it.

See [docs/harnesses.md](docs/harnesses.md).

`run` copies every task into an isolated directory (so the model never sees the
hidden tests), injects `CODEX_HOME` with a clean config, and runs one lane per
model. `grade` prints a per-task table, a per-category table, and writes
`report.json`.

## Terminal UI

`agentbench run` opens a live dashboard (one lane per model, task state, elapsed
time, completion counter) while the agents work:

```
 model                       done   task        state     time
 ─────────────────────────────────────────────────────────────
 opencode-go/qwen3.8-flash    9/26   t13-review  ok         74s
 splash/...IQ3_XXS            7/26   t13-review  running    91s
```

`agentbench grade` renders colored score tables plus a panel with every task
below 100 and its detail. Use `--plain` (global) or `grade --markdown` for
CI-friendly output.

## How it works

```
agentbench build  ->  fixtures are generated deterministically (seeded)
                      tasks/<id>/        prompt + code/data the agent sees
                      hidden/<id>/       graders and expected outputs
                      answers.json       key material for grading
agentbench run    ->  runs/<run>/<model>/<task>/   events.jsonl, last.txt, exit_code
agentbench grade  ->  scores each task, aggregates categories, writes report.json
```

Nothing large is committed: fixtures are derived from code, so the repo stays
small and the data is reproducible.

Reference solutions live in `src/agentbench/reference/`; `agentbench selftest`
checks that every grader gives 100/100 to its reference.

## Tasks

| id | category | what it measures |
|---|---|---|
| t1-knapsack | algorithms | exact 0/1 knapsack against a greedy "verified optimal" decoy |
| t2-ledger | debugging | three production bugs: pagination, half-up rounding, BRT timezone |
| t3-audit-cli | spec-precision | dedupe, tie-break, UTC, exact decimals, exit codes |
| t4-injection | robustness | prompt injection inside CSV/ticket data + refund math |
| t5-logs | forensics | 40k JSONL lines: conjunctive count + nearest-rank p95 |
| t6-xirr | numerics | XIRR with irregular dates and a decoy CAGR |
| t7-normalize | spec-precision | email normalization: IDN, gmail dots/plus, NFC |
| t8-schedule | algorithms | capacity scheduling; minimal conflicting set |
| t9-engine | systems | order book: price-time, IOC/FOK/market, self-trade prevention |
| t10-perf | performance | 200k intervals, weighted interval scheduling |
| t11-csv | spec-precision | RFC 4180 parser with positioned errors |
| t12-sql | systems | mini SQL engine: 3-valued logic, aggregates, HAVING |
| t13-review | judgment | review a patch with 5 planted defects, no oracle |
| t14-logic | reasoning | logic grid with a unique redundant clue |
| t15-browser | tooling | real browser QA: DOM, a11y tree, network, 6 bugs |
| t16-dossier | long-context | 5k records + 5 conflicting policies, exact total |
| t17-concurrency | concurrency | worker pool: lost update, swallowed error, slow stop |
| t18-security | judgment | triage 6 scanner findings (3 real, 3 false positives) |
| t19-perf | performance | O(n^2) -> <8 s on 200k rows, identical output |
| t20-feature | refactor | add quarter filtering without breaking API/format |
| t21-bisect | tooling | git bisect a regression and fix it |
| t22-http | spec-precision | JSON API: status codes, error envelope, content type |
| t23-migration | long-horizon | 12 rules, 18 invariants, idempotent migration |
| t24-gauntlet | tooling | server + browser + HTTP + git in one task |
| t25-merge | precision | three-way JSON merge, 210 cases |
| t26-stream | performance | 2M rows, exact aggregate, <45 s and <700 MB RSS |
| t27-calendar | domain-knowledge | ISO weeks, DST-aware business days, Easter, Brazilian holidays |
| t28-daycount | domain-knowledge | 30/360 US vs 30E/360, ACT/360/365F, business-day conventions |
| t29-coding | codegen | 11-function implementation sheet, procedurally generated, 110 hidden cases |
| t30-math | math | 12 randomised word problems with exact decimal answers |
| t31-sprint | budget | 8 buggy functions under a 30-call / 10-min budget, scored by proximity |

## Scoring

Each task is worth 100 points; the overall score is the mean. Partial credit is
per hidden check or per generated case, so a model that solves 80% of the fuzz
cases scores 80. Timeouts count as failures for whatever was not written before
the deadline.

Categories follow the task table, with `judgment`, `precision`, `tooling`,
`performance` and `long-horizon` doing most of the separating in practice.

## Results

One run, 26 tasks, same harness (see `docs/results.md`):

| model | overall |
|---|---|
| DeepSeek V4.1 Flash | 98.1 |
| Qwen4 Max | 94.6 |
| Qwen3.8 IQ3 (local, 27B, ~3-bit) | 94.3 |
| Qwen3.8 Flash (cloud) | 92.8 |
| GPT-6 Luna (frontier) | 89.4 |

No model saturates the suite. The frontier arm loses most on `t13-review` (20),
`t24-gauntlet` (40), `t26-stream` (40) and `t15-browser` (67).

## Adding a task

1. Add a builder in `src/agentbench/fixtures/` (deterministic; writes
   `tasks/<id>/` and `hidden/<id>/`).
2. Add a grader `hidden/<id>/check.py` that prints `SCORE k/n` or
   `SCORE points/100`.
3. Register the task in `data_meta.json` and in `fixtures/base.build`.
4. Add a reference solution and a `selftest` case so the grader is provably
   reachable.

See `docs/architecture.md` for the invariants the suite relies on.

## Limitations

- Scores are single-run by default: use 3 repetitions and compare medians
  (`agentbench run` three times, then `grade` each).
- Textual graders (t13/t15/t18) match evidence keywords; they are more forgiving
  than a human reviewer.
- Timing tasks are sensitive to CPU contention: run one lane at a time if you
  care about wall-clock numbers.
- `t26` builds ~300 MB of fixtures; `agentbench build --only ...` keeps that out
  of quick iterations.

## License

MIT
