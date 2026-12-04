# Adding a task

A task is three things: a builder, a grader, and a reference solution that
proves the grader is reachable.

## 1. Builder

Add a function in `src/agentbench/fixtures/` that writes the prompt and the
fixture:

```python
def t27_mytask(root, w, fresh, hidden, tasks, answers):
    d = fresh(tasks / "t27-mytask")
    w(d / "task.md", "Do X. End with: ANSWER: value=<int>")
    w(d / "data.csv", "a,b\n1,2\n")
    answers["t27"] = {"value": 3}
```

Rules:

- deterministic inputs (fixed seeds, no clock, no network);
- never write expected results into `tasks/<id>/`;
- keep heavy fixtures out of git - generate them.

Register it in `fixtures/base.py::build` and in `src/agentbench/data_meta.json`.

## 2. Grader

The builder writes `hidden/<id>/check.py`; it receives the task directory and
prints exactly one line:

```python
print(f"SCORE {passed}/{total}")
```

or `SCORE 87/100`. Partial credit is strongly preferred over pass/fail.

Checklist:

- fail closed (missing artifact = 0, not an exception);
- never read `tasks/` for the answer;
- cap the score when a prerequisite is missing (e.g. visible tests broken);
- be explicit in the `detail` lines so a human can audit a run.

## 3. Reference solution

Put it under `src/agentbench/reference/<id>/` and add a block to
`src/agentbench/selftest.py`:

```python
repo = tmp / "t27"
shutil.copytree(ROOT / "tasks" / "t27-mytask", repo)
shutil.copy(REF / "t27" / "solve.py", repo / "solve.py")
r = sh(f'python3 {ROOT / "hidden/t27/check.py"} {repo}')
check("t27", "SCORE 3/3" in r.stdout, r.stdout + r.stderr)
```

If the reference does not score 100, the task is not ready: either the spec is
ambiguous or the grader is wrong.

## 4. Documentation

- add the row to `docs/tasks.md` (checks, timeout, reference);
- add the scoring rule to `docs/scoring.md`;
- update the README table;
- mention any new tool dependency in `docs/running.md`.

## Difficulty calibration

A good task has a **spread**. Before landing it, run it against at least one
strong cloud model and one local model. If both score 100, the task adds no
signal; if both score 0, the spec is probably broken (check the reference).
| desired outcome | typical shape |
|---|---|
| 90-100 for frontier | well-specified, small surface, exact output |
| 60-90 for frontier | many interacting rules, or a tool chain |
| 20-60 for frontier | underspecified-but-checkable judgment, or hard limits |
| 0 for everyone | you have a bug, not a task |
