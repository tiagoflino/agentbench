# Running the benchmark

## Prerequisites

- Python 3.10+
- an agent harness: `codex`, `claude`, or any CLI you can template with `--harness cmd`
- optionally an OpenAI-compatible gateway (only needed for isolated Codex runs)
- `git` (t21, t24) and `npx` (browser MCP for t15/t24)

```bash
agentbench doctor
```

## Pick a harness

```bash
agentbench run --harness codex  --gateway http://127.0.0.1:3425 --models ...   # isolated
agentbench run --harness codex  --inherit --models ...                        # your auth
agentbench run --harness claude --models "sonnet"                             # Claude Code
agentbench run --harness cmd --agent-cmd "my-agent {prompt}" --models ...     # anything
```

With `--gateway`, `agentbench` writes a clean `CODEX_HOME` with a provider named
`magpie` pointing at that URL. Without a gateway nothing is generated and your
own login/config is used:

```bash
export AGENTBENCH_GATEWAY=http://127.0.0.1:3425
export AGENTBENCH_CODEX=/usr/local/bin/codex
export AGENTBENCH_HARNESS=codex
```

Model ids are passed through unchanged, so they must match your catalog. See
[harnesses.md](harnesses.md) for the full matrix.

## Build

```bash
agentbench build            # 26 tasks, ~400 MB in the workspace
agentbench build --only t1-knapsack,t14-logic   # quick loop
```

Disk breakdown of the heavy fixtures: `t26` (~2M lines, visible + hidden),
`t19` (~200k rows x2), `t23` (~600 raw records).

## Run

```bash
agentbench run \
  --models "opencode-go/qwen3.8-flash,splash/ISTA-DASLab/Qwen3.8-Flash-Next-GSQ-RCO-GGUF:IQ3_XXS" \
  --run-id local-vs-cloud-1
```

- one lane per model, tasks sequential inside a lane;
- a live dashboard shows each lane's current task and completion counter
  (`--plain` disables it);
- each task gets a fresh copy and a per-(model, task) HTTP port;
- `--resume` continues a crashed run;
- `--timeout 1500` for the long-horizon tasks.

## Grade

```bash
agentbench grade ~/.cache/agentbench/runs/local-vs-cloud-1
```

## Repetitions

```bash
for i in 1 2 3; do
  agentbench run --models "$MODELS" --run-id "r$i"
  agentbench grade ~/.cache/agentbench/runs/r$i
done
agentbench compare ~/.cache/agentbench/runs/r{1,2,3}
```

Report medians, not single runs.

## Artifacts

```
~/.cache/agentbench/
  tasks/<id>/           # prompt + fixture the model sees
  hidden/<id>/          # graders + expected outputs (never mounted)
  answers.json
  codex-home/           # generated harness config
  runs/<run>/<model>/<task>/{task.md, events.jsonl, last.txt, exit_code, ...}
  runs/<run>/report.json
```

## Cost and time

On an M-series Mac, a 26-task run costs roughly:

| model class | wall time | input tokens |
|---|---|---|
| fast cloud | 10-45 min | 2-8 M |
| mid cloud | 45-90 min | 4-8 M |
| local 27B IQ3 | 2-3 h | 4-7 M |

Run one lane at a time if you care about wall-clock numbers.

## Troubleshooting

| symptom | cause | fix |
|---|---|---|
| tasks score 0 with `exit=1` and `connection refused` in `stderr.log` | the model server died | restart it; `agentbench run --resume` |
| t15/t24 stall | no browser MCP | install `npx`/Chrome; check `agentbench doctor` |
| `SCORE 0/...` for everything | graded with a different `--home` than built | pass the same `--home` |
| grader says "missing run" | task never ran (subset build) | rebuild all, or ignore that task |
| t19/t26 fail on time | CPU contention from parallel lanes | run with a single model lane |
