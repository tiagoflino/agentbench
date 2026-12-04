# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and the project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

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

[Unreleased]: https://github.com/tiagoflino/agentbench/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/tiagoflino/agentbench/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/tiagoflino/agentbench/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/tiagoflino/agentbench/releases/tag/v0.1.0
