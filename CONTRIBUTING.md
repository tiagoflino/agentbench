# Contributing

Thanks for helping. A few rules keep the benchmark honest:

1. **New tasks need a reachable grader.** Add a reference solution under
   `src/agentbench/reference/<id>/` and make `agentbench selftest` pass.
2. **Determinism.** Fixtures are generated from fixed seeds; a rebuild must
   produce identical bytes.
3. **No LLM judge.** Scores must come from hidden tests, exact output, runtime,
   memory, or keyword-keyed evidence.
4. **Isolation.** Expected outputs and graders stay in `hidden/`; the model only
   sees `tasks/<id>/`.
5. **Partial credit.** Prefer `SCORE k/n` over pass/fail so runs are comparable.

## Local workflow

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

agentbench build --only t1-knapsack,t14-logic   # fast subset
agentbench selftest                             # full suite (needs full build)
python -m unittest discover -s tests
```

## Adding a task

- Builder: `src/agentbench/fixtures/`
- Grader: written by the builder into `hidden/<id>/check.py`
- Category: `src/agentbench/data_meta.json`
- Docs: append a row to the README task table

Open a PR with the task, its reference, and the selftest entry.
