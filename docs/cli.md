# CLI reference

```
agentbench [--home DIR] <command> [options]
```

Global:

| flag | meaning |
|---|---|
| `--home DIR` | workspace (default `~/.cache/agentbench`, or `$AGENTBENCH_HOME`) |
| `--version` | print version |
| `--plain` | disable colors and the live dashboard (also forces markdown grading) |

## build

Generate fixtures, hidden tests and `answers.json`.

```bash
agentbench build                     # all 26 tasks (~1 min, ~400 MB)
agentbench build --only t1-knapsack,t14-logic
```

`--only` accepts a comma or space separated list and is repeatable. Building a
subset rewrites `answers.json` with just those tasks.

## list

```bash
agentbench list          # mark built tasks with *
agentbench list --json   # [{"task": "t1-knapsack", "category": "algorithms", "built": true}, ...]
```

## run

```bash
agentbench run --models "provider/model-a,provider/model-b" \
               [--tasks t1-knapsack,t26-stream] [--run-id NAME] \
               [--timeout 900] [--effort low|medium|high] [--resume] \
               [--harness codex|claude|cmd] [--gateway URL] [--agent-cmd CMD] [--inherit]
```

| flag | meaning |
|---|---|
| `--models` | required; comma/space separated, repeatable. One lane per model |
| `--tasks` | subset; default all built tasks |
| `--run-id` | directory under `runs/`; default UTC timestamp |
| `--timeout` | per task, seconds (default 900) |
| `--effort` | `model_reasoning_effort` forwarded to the harness |
| `--resume` | skip tasks that already have a non-empty `last.txt` |
| `--no-preflight` | skip the model availability check |
| `--harness` | `codex` (default), `claude`, or `cmd` — see [harnesses.md](harnesses.md) |
| `--gateway` | OpenAI-compatible gateway; only Codex uses it, and only then is a clean `CODEX_HOME` generated |
| `--agent-cmd` | template for `--harness cmd` (`{prompt}`, `{model}`, `{cwd}`, `$AGENTBENCH_LAST`) |
| `--inherit` | do not isolate the agent config; use your own login/config |

Each task directory receives:

```
events.jsonl   # harness event stream (JSONL)
last.txt       # final assistant message
exit_code      # 0 ok, 124 timeout, other = harness failure
duration_s
stderr.log
```

## models

```bash
agentbench models --harness codex --gateway http://127.0.0.1:3425 --filter qwen
```

Lists model ids when the harness can enumerate them (Codex + gateway). For other
harnesses it explains how to probe instead.

## preflight

```bash
agentbench preflight --harness claude --models sonnet
agentbench preflight --harness cmd --agent-cmd "my-agent {prompt}" --models anything
```

Exits 0 when every model answered a one-line probe, 2 otherwise. `run` calls this
automatically.

## grade

```bash
agentbench grade ~/.cache/agentbench/runs/r1
agentbench grade ~/.cache/agentbench/runs/r1 --weights examples/weights.toml
```

Prints colored per-task and per-category tables, a summary line per model and a
panel listing every task below 100; writes `report.json` and `report.md` into the
run directory. `--markdown` prints the markdown report instead.

## compare

```bash
agentbench compare RUN1 RUN2 RUN3
```

Aggregates graded runs (requires `report.json` in each) into `mean (min-max)`
per task and the per-model mean overall.

## selftest

```bash
agentbench build          # selftest needs the full suite
agentbench selftest
```

Builds each task with its reference solution and asserts the grader returns 100.
This is the fairness check for the suite itself.

## doctor

```bash
agentbench doctor
```

Checks the codex binary, git, npx (browser MCP), the gateway and whether tasks
are built. Exits non-zero if something is missing.

## Environment variables

| variable | default | meaning |
|---|---|---|
| `AGENTBENCH_HOME` | `~/.cache/agentbench` | workspace root |
| `AGENTBENCH_CODEX` | macOS app bundle path | codex binary |
| `AGENTBENCH_GATEWAY` | `http://127.0.0.1:3425` | OpenAI-compatible gateway written into the generated `CODEX_HOME` |
| `AGENTBENCH_HARNESS` | `codex` | default harness |

## Exit codes

| code | meaning |
|---|---|
| 0 | success |
| 2 | usage error (unknown task, missing file) |
| 124 | task timeout (recorded per task, not the CLI) |
| 1 | doctor found a missing prerequisite |
