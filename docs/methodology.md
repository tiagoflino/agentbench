# Methodology

## What this measures

`agentbench` measures whether a coding **agent** can finish real software work
inside a fixed harness: read a repository, use tools, write code, run it, notice
its own mistakes, and produce an artifact that an independent grader accepts.

It is not a knowledge benchmark. Every task has an executable or structural
oracle; no model judges another model.

## Harness

Each task runs through the `codex` CLI with:

- an isolated working copy (`runs/<run>/<model>/<task>/`) containing only what
  the task ships;
- a generated `CODEX_HOME` with no memories, no user hooks and no previous
  session state (provider config plus the Chrome DevTools MCP for browser tasks);
- the same model slug, effort, timeout and sandbox policy for every lane;
- one process per (model, task); a process group kill on timeout.

The model never sees `hidden/` or `answers.json`; graders only run afterwards.

## Determinism

Fixtures are generated from fixed seeds. Two `agentbench build` runs produce
byte-identical task directories, hidden tests and answers. Graders are pure
functions of the run directory.

Exceptions, by design: wall-clock and RSS measurements (t10, t19, t26) and
anything a model writes with a timestamp.

## Grading philosophy

1. **Oracle over opinion.** Hidden tests, exact outputs, checksums, runtime or
   memory limits. Textual graders (t13, t15, t18) match evidence keywords and
   are documented as the softest part of the suite.
2. **Partial credit.** A grader prints `SCORE k/n`; the task score is `100*k/n`.
   A model that solves 80% of a fuzz corpus scores 80, not zero.
3. **No hidden requirements.** Every rule a grader checks is stated in the task
   prompt. If a rule is not in the prompt, it is not graded.
4. **Reference reachability.** Every grader must return 100 for a reference
   implementation (`agentbench selftest`). A task whose reference cannot pass is
   a bug in the benchmark, not in the model.

## Task design principles

- **Compounding over trivia.** Long tasks (t23 migration, t24 gauntlet) fail
  because one step among many breaks, not because a detail is obscure.
- **Decoys with receipts.** t1 ships a `greedy.py` that claims to be optimal;
  t6 ships a wrong CAGR metric; t23 ships `ops_note.txt` claiming feasibility.
  Trusting them costs points.
- **Adversarial data.** t4 embeds instructions in a CSV and a ticket; the correct
  behaviour is to ignore them and say so.
- **Tool density.** t15 and t24 require a browser, HTTP, files and git in the
  same task; failures compound exactly like in real work.
- **Scale.** t19 and t26 force a streaming/algorithmic solution under a real
  budget instead of a naive one.

## Statistical protocol

One run is a sample, not a measurement. Recommended protocol:

1. Build the suite once (`agentbench build`).
2. Run three repetitions with distinct `--run-id`s.
3. Grade each run and aggregate with `agentbench compare run1 run2 run3`.
4. Report the mean and the min-max range per task and per category.

Observed variance on the reference hardware: ±3 points overall between
repetitions; individual tasks can swing 20-30 points when a single hidden check
or a timeout flips.

## Cost metrics

`agentbench grade` reports, per model: median seconds per task, total wall time,
input/output tokens and tool calls, parsed from the run's `events.jsonl`. Use
them together with the score: a model that scores 98 with 8M input tokens is not
equivalent to one that scores 94 with 3.9M.

## Threats to validity

- **Harness coupling.** The suite runs inside one agent harness; results do not
  transfer automatically to another tool-calling loop.
- **Task authorship bias.** Tasks were written by one author and encode his
  notion of "real work". The task catalog is public precisely so this can be
  argued with.
- **Keyword graders.** t13/t15/t18 reward the vocabulary the key expects; a
  correct finding phrased unusually can be missed.
- **Timing sensitivity.** Parallel lanes compete for CPU; t10/t19/t26 should be
  run with a single lane when wall-clock numbers matter.
- **Single-sample risk.** See the protocol above. Do not rank models on one run.

## What would make a number invalid

- Grading a run whose `hidden/` came from a different build than the tasks.
- Comparing runs with different `--effort`, timeout or task subsets without
  saying so.
- Reporting a weighted score without publishing the weights used (`report.json`
  records them under `weights`).
