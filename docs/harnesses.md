# Harnesses and providers

`agentbench` separates **how the agent is invoked** (harness) from **where the
model comes from** (provider/auth). The benchmark is the same either way; only
the process boundary changes.

**You do not need a gateway.** The normal mode is: the model is already
configured in the harness (login, `config.toml`, `ANTHROPIC_API_KEY`, …) and
`agentbench` simply runs the harness against the task directory. A provider URL
exists only as an optional escape hatch to pin an isolated, reproducible
provider for one run.

| harness | binary | needs a gateway | auth source | model listing |
|---|---|---|---|---|---|
| `codex` | `codex` | optional | gateway, `OPENAI_API_KEY`, or your `~/.codex` | yes, via gateway `/v1/models` |
| `claude` | `claude` | no | `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, or login | no |
| `gemini` | `gemini` | no | Gemini CLI login / `GEMINI_API_KEY` | no |
| `opencode` | `opencode` | no | OpenCode config/credentials | no |
| `cmd` | anything | no | whatever your command uses | no |

Isolation: only the Codex adapter writes a clean `CODEX_HOME`, and only when
`--gateway` is set. Every other harness runs in your ambient environment.

## Codex (default: use your config)

```bash
agentbench run --models "opencode-go/qwen3.8-flash,opencode-go/deepseek-v4.1-flash"
```

`agentbench` does not generate or override any config; the selected model must
exist in your Codex setup. Preflight checks that against your model catalog.

## Codex with a pinned provider (optional)

Only when you want a reproducible, isolated provider for that run — e.g. pointing
Codex at a local proxy instead of your default:

```bash
agentbench run --harness codex --provider-url http://127.0.0.1:3425 \
  --models "opencode-go/qwen3.8-flash"
```

`--gateway` is accepted as an alias. Provider name/token default to `agentbench`
and can be set with `AGENTBENCH_PROVIDER_TOKEN`.

## How the model is validated

Without a provider URL, `agentbench models` reads `model_catalog_json` from your
Codex config and `preflight` checks the id against it (no tokens spent). With
`--provider-url` it asks `/v1/models` instead. Other harnesses are probed with a
one-line turn.

## Preflight: is the model actually usable?

`agentbench run` validates every model **before** starting a lane:

1. if the harness can enumerate models (Codex + gateway), the id must be in that
   list — otherwise it fails with close-match suggestions and no tokens spent;
2. otherwise it runs one tiny turn (`"Reply with exactly: OK"`) through the real
   harness, with a timeout, and requires a successful exit and a non-empty reply.

```bash
agentbench preflight --harness codex  --gateway http://127.0.0.1:3425 --models opencode-go/qwen3.8-flash
agentbench preflight --harness claude --models sonnet
agentbench preflight --harness cmd --agent-cmd "my-agent {prompt}" --models whatever

agentbench models --harness codex --gateway http://127.0.0.1:3425 --filter qwen
```

Skip the check with `--no-preflight`. Probes cost a handful of tokens and, for
local models, also warm the engine.

## Claude Code

```bash
export ANTHROPIC_API_KEY=...        # or run `claude` once to log in
agentbench run --harness claude --models "sonnet,opus"
```

The adapter runs `claude -p <prompt> --model <model> --output-format json
--dangerously-skip-permissions` in the task directory, writes the JSON to
`events.jsonl`, extracts `result` into `last.txt`, and reads token usage from
the same payload.

Point it at a proxy with `ANTHROPIC_BASE_URL`. **Model ids are passed through
unchanged**, so use whatever aliases your setup exposes.

## Gemini CLI

```bash
agentbench run --harness gemini --models "gemini-2.5-pro"
```

Runs `gemini -p <prompt> -m <model> -y --output-format text`. Token usage is not
reported by the CLI, so `usage.json` is zeroed for this harness.

## OpenCode

```bash
agentbench run --harness opencode --models "opencode-go/qwen4-max"
```

Runs `opencode run <prompt> --model <model> --auto`. Usage is zeroed.

## Any other CLI (`cmd`)

```bash
agentbench run --harness cmd \
  --agent-cmd "aider --yes --message {prompt} --model {model}" \
  --models "sonnet"
```

Template substitutions: `{prompt}`, `{model}`, `{cwd}`. If `{prompt}` is absent
from the template, the prompt is appended as the last argument.

The command runs with:

- `cwd` = the isolated task directory;
- `$AGENTBENCH_LAST` = path where it should write its final message (used by the
  grader for `ANSWER:` lines). If it does not write the file, the tail of stdout
  is used.

## Comparing harnesses

Harness is a run-level setting, so compare by running twice and grading both:

```bash
agentbench run --harness codex  --models m1 --run-id codex-run
agentbench run --harness claude --models m1 --run-id claude-run
agentbench grade ~/.cache/agentbench/runs/codex-run
agentbench grade ~/.cache/agentbench/runs/claude-run
agentbench compare ~/.cache/agentbench/runs/codex-run ~/.cache/agentbench/runs/claude-run
```

Scores are only comparable when the task subset, effort and timeout match.

## Capability differences

The suite assumes tool access: shell, files, git (t21, t24) and a browser (t15,
t24). A harness without a browser integration will lose those two tasks by
design — that is part of what the benchmark measures. The Codex adapter enables
the Chrome DevTools MCP in the generated home; for other harnesses, configure
their browser tooling yourself and note it when publishing results.
