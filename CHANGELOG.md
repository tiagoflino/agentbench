# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.6.0] - 2026-12-05

### Added
- Soft budgets: `grade --budgets FILE` scales each task's score by how close the
  run stayed to `tool_calls` / `tokens_in` / `seconds`. Under budget earns a
  bonus (default +10%), over budget decays as `1/ratio` down to a floor (0.35) —
  never a zero. `--budget-mode soft|hard|off`, `--budget-floor`, `--budget-bonus`.
- New category `budget` with `t31-sprint`: eight buggy functions, a visible test
  suite, and a 30-call / 10-minute budget.
- `examples/budgets.toml` with sensible budgets for the tool-heavy tasks.

### Changed
- A task's score is capped at 100 after the budget multiplier.

## [0.5.0] - 2026-12-05

### Added
- New category `domain-knowledge` with two exact, spec-driven tasks:
  - `t27-calendar`: ISO-8601 weeks, nth weekday, DST-aware business days,
    Gregorian computus, Brazilian holidays derived from Easter.
  - `t28-daycount`: ACT/360, ACT/365F, 30/360 US, 30E/360, accrued interest and
    four business-day conventions.
- Benchmark-inspired, procedurally generated tasks (never the original items):
  - `t29-coding`: an 11-function implementation sheet (HumanEval spirit) with 110
    hidden cases generated per build.
  - `t30-math`: 12 GSM8K-style word problems with randomised numbers and exact
    decimal answers.
- `grade` now divides the overall by the tasks actually present in the run and
  reports `coverage` (`k/28`) instead of silently scoring missing tasks as zero.

### Fixed
- Incremental `agentbench build --only ...` no longer wipes `answers.json` for
  tasks built earlier.

## [0.4.3] - 2026-12-04

### Fixed
- `agentbench build` from an installed package failed for t9, t11, t12 and t24:
  builders still pointed at the old `tools/refsol` path instead of the packaged
  `reference/` directory. Full builds now work outside the source tree.
- Grade tables no longer truncate a model id to its last path segment
  (`group/free` was rendered as `free`).

## [0.4.2] - 2026-12-04

### Added
- `agentbench` with no arguments (or `agentbench help`) prints a command guide
  with current state (tasks built, selected harness) and one example per command,
  instead of an argparse error.

## [0.4.1] - 2026-12-04

### Changed
- A gateway is no longer part of the mental model: the default is "the model is
  configured in the harness". `--provider-url` (alias `--gateway`) is an optional
  isolation mode for Codex only, with configurable provider name/token.
- `agentbench models` now enumerates models from the Codex model catalog when no
  provider URL is given, so preflight works without any gateway.
- Docs rewritten around harness-configured models.

## [0.4.0] - 2026-12-04

### Added
- Harnesses: `gemini` and `opencode` adapters (now codex | claude | gemini |
  opencode | cmd).
- `agentbench preflight --models ...`: validates each model before a run (one
  cheap turn) and aborts with close-match suggestions.
- `agentbench models`: lists models when the harness can enumerate them
  (Codex + gateway).
- `run` preflights by default; `--no-preflight` skips it.

## [0.3.1] - 2026-12-04

### Fixed
- `agentbench doctor --harness claude|cmd` now checks the selected harness.

## [0.3.0] - 2026-12-04

### Added
- Harness abstraction: `--harness codex|claude|cmd`.
  - `claude` adapter (Claude Code `-p --output-format json`), including result
    extraction and token usage.
  - `cmd` adapter for any CLI, with `{prompt}`/`{model}`/`{cwd}` templating and
    `$AGENTBENCH_LAST` for the final message.
  - `--agent-cmd`, `--gateway`, `--inherit`, `AGENTBENCH_HARNESS`.
- `usage.json` per task, written by the harness adapter; grading prefers it.

### Changed
- A gateway is no longer required: isolated `CODEX_HOME` is generated only when
  `--gateway` is set, otherwise the ambient auth/config is used.
- `agentbench doctor` checks the selected harness and treats the gateway as
  optional.
- Codex binary discovery now honours `AGENTBENCH_CODEX`, then `PATH`, then the
  macOS bundle path.

### Docs
- New `docs/harnesses.md` (matrix, examples, capability differences).

## [0.2.0] - 2026-12-04

### Added
- Live terminal dashboard for `agentbench run`: per-model lanes, task state,
  elapsed time and completion counter, refreshed while tasks execute.
- Colored score tables for `agentbench grade` (per task, per category, plus a
  panel listing every task below 100 with its detail).
- `agentbench grade --markdown` for pipelines and diffs, and a global `--plain`
  flag that disables colors and the live dashboard.
- `run` now also writes `report.md` next to `report.json`.
- `rich` is a runtime dependency; output degrades cleanly when redirected.

### Changed
- `agentbench grade` prints Rich tables by default; the previous markdown output
  is available via `--markdown`.

## [0.1.1] - 2026-12-04

### Added
- Documentation set: methodology, task catalog, scoring and weights, CLI
  reference, running guide, task authoring, architecture.
- `agentbench compare RUN1 RUN2 RUN3` to aggregate repetitions.
- `agentbench grade --weights FILE` for weighted category scores.

### Changed
- Task catalog now documents partial-credit rules per task and the category
  weight table.

## [0.1.0] - 2026-12-04

### Added
- First public release: 26 tasks across 16 categories with executable graders.
- CLI: `build`, `list`, `run`, `grade`, `selftest`, `doctor`.
- Deterministic fixture generation, isolated per-task runs, per-category
  reporting, reference solutions for every graded task.
- Homebrew formula (`tiagoflino/agentbench`) and PyPI package (`agentbench-ai`).

[Unreleased]: https://github.com/tiagoflino/agentbench/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/tiagoflino/agentbench/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/tiagoflino/agentbench/compare/v0.4.3...v0.5.0
[0.4.3]: https://github.com/tiagoflino/agentbench/compare/v0.4.2...v0.4.3
[0.4.2]: https://github.com/tiagoflino/agentbench/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/tiagoflino/agentbench/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/tiagoflino/agentbench/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/tiagoflino/agentbench/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/tiagoflino/agentbench/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/tiagoflino/agentbench/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/tiagoflino/agentbench/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/tiagoflino/agentbench/releases/tag/v0.1.0
