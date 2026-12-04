# Harnesses and providers

`agentbench` separates **how the agent is invoked** (harness) from **where the
model comes from** (provider/auth). The benchmark is the same either way; only
the process boundary changes.

| harness | needs a gateway | auth source | isolation |
|---|---|---|---|
| `codex` | optional | gateway, `OPENAI_API_KEY`, or your existing `~/.codex` | writes a clean `CODEX_HOME` **only when** `--gateway` is set |
| `claude` | no | `ANTHROPIC_API_KEY`, `ANTHROPIC_BASE_URL`, or `claude` login | none (uses your environment) |
| `cmd` | no | whatever your command uses | none |

## Codex with a gateway

Reproducible runs: a throwaway `CODEX_HOME` with a single provider pointing at
the gateway.

```bash
agentbench run --harness codex --gateway http://127.0.0.1:3425 \
  --models "opencode-go/qwen3.8-flash,opencode-go/deepseek-v4.1-flash"
```

## Codex without a gateway

Use whatever auth the CLI already has (`codex login`, `OPENAI_API_KEY`, custom
`config.toml`). `--inherit` is the explicit form of this mode.

```bash
agentbench run --harness codex --inherit --models "gpt-5.1-codex"
```

No gateway and no `--inherit` behaves the same way: without a gateway there is
nothing to authenticate against, so the adapter does not fabricate a config.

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
