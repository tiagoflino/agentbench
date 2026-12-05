"""agentbench command line interface."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from . import __version__
from .config import (PKG, Settings, all_tasks, codex_binary, default_home,
                     task_catalog, write_harness_home)
from .harnesses import HARNESSES, list_models, probe


def _settings(args) -> Settings:
    s = Settings()
    if getattr(args, "home", None):
        s.home = Path(args.home).expanduser()
    s.effort = getattr(args, "effort", None) or s.effort
    s.timeout = getattr(args, "timeout", None) or s.timeout
    s.workers = getattr(args, "workers", None) or s.workers
    if getattr(args, "harness", None):
        s.harness = args.harness
    if getattr(args, "provider_url", None):
        s.provider_url = args.provider_url
    if getattr(args, "agent_cmd", None):
        s.agent_cmd = args.agent_cmd
    if hasattr(args, "isolate"):
        s.isolate = bool(args.isolate)
    return s


def _split(values: list[str] | None) -> list[str] | None:
    if not values:
        return None
    out: list[str] = []
    for chunk in values:
        out.extend(x for x in chunk.replace(",", " ").split() if x)
    return out


def cmd_build(args) -> int:
    from .fixtures import build

    s = _settings(args)
    only = _split(args.only)
    s.home.mkdir(parents=True, exist_ok=True)
    answers = build(only=only, root=s.home)
    print(f"built {len(only) if only else len(task_catalog())} tasks into {s.home}")
    print(f"answers: {len(answers)} keys")
    return 0


def cmd_list(args) -> int:
    s = _settings(args)
    meta = task_catalog()
    built = set(all_tasks(s))
    rows = [{"task": k, "category": v, "built": k in built} for k, v in sorted(meta.items())]
    if args.json:
        print(json.dumps(rows, indent=1))
        return 0
    width = max(len(r["task"]) for r in rows)
    for r in rows:
        flag = "*" if r["built"] else " "
        print(f"{flag} {r['task']:<{width}}  {r['category']}")
    print("\n* = built in " + str(s.tasks_dir))
    return 0


def cmd_run(args) -> int:
    from .runner import run

    s = _settings(args)
    models = _split(args.models) or []
    if not models:
        print("error: --models is required", file=sys.stderr)
        return 2
    tasks = _split(args.tasks)
    if tasks:
        known = set(task_catalog())
        unknown = [t for t in tasks if t not in known]
        if unknown:
            print(f"error: unknown task(s): {', '.join(unknown)}", file=sys.stderr)
            return 2
    if args.preflight and not _preflight(s, models):
        return 2
    runs = run(s, models, tasks=tasks, run_id=args.run_id, resume=args.resume,
               ui_enabled=not args.plain)
    print(f"runs: {runs}")
    return 0


def _preflight(s, models) -> bool:
    from difflib import get_close_matches

    known = list_models(s)
    failures = []
    for model in models:
        if known is not None:
            if model in known:
                print(f"ok   {model} (listed by the harness)")
                continue
            hint = get_close_matches(model, known, n=3, cutoff=0.5)
            failures.append((model, "not in the harness model list"
                             + (f"; did you mean: {', '.join(hint)}" if hint else "")))
            continue
        ok, detail = probe(s, model)
        if ok:
            print(f"ok   {model} (probe: {detail[:80]})")
        else:
            failures.append((model, detail))
    if failures:
        print("\npreflight failed:", file=sys.stderr)
        for model, why in failures:
            print(f"  FAIL {model}: {why}", file=sys.stderr)
        print("fix the model/harness or pass --no-preflight", file=sys.stderr)
        return False
    return True


def cmd_models(args) -> int:
    s = _settings(args)
    if getattr(args, "harness", None):
        s.harness = args.harness
    known = list_models(s)
    if known is None:
        print(f"the {s.harness} harness cannot enumerate models; "
              f"use `agentbench preflight --harness {s.harness} --models <id>`")
        return 1
    pattern = (args.filter or "").lower()
    rows = [m for m in known if pattern in m.lower()]
    for model in rows:
        print(model)
    source = s.provider_url or "codex model catalog"
    print(f"\n{len(rows)} model(s) from {source}")
    return 0


def cmd_preflight(args) -> int:
    s = _settings(args)
    models = _split(args.models) or []
    if not models:
        print("error: --models is required", file=sys.stderr)
        return 2
    return 0 if _preflight(s, models) else 2


def cmd_grade(args) -> int:
    from . import grading

    s = _settings(args)
    grading.configure(s.home)
    grading.configure_budgets(args.budgets, args.budget_mode, args.budget_floor,
                              args.budget_bonus)
    sys.argv = ["agentbench-grade", str(args.run_dir)]
    if args.weights:
        sys.argv += ["--weights", str(args.weights)]
    if args.markdown:
        sys.argv.append("--markdown")
    grading.main()
    return 0


def cmd_selftest(args) -> int:
    s = _settings(args)
    env = dict(os.environ, AGENTBENCH_ROOT=str(s.home))
    return subprocess.call([sys.executable, "-m", "agentbench.selftest"], env=env,
                           cwd=str(PKG.parent.parent))


def cmd_doctor(args) -> int:
    s = _settings(args)
    checks = []
    if s.harness == "codex":
        checks.append(("codex binary", Path(s.codex).exists(), s.codex))
    elif s.harness == "claude":
        found = shutil.which("claude")
        checks.append(("claude binary", bool(found), found or "not found"))
    elif s.harness == "cmd":
        checks.append(("agent command", bool(s.agent_cmd), s.agent_cmd or "set --agent-cmd"))
    checks.append(("git", shutil.which("git") is not None, shutil.which("git") or ""))
    checks.append(("npx (browser MCP)", shutil.which("npx") is not None,
                   shutil.which("npx") or ""))
    if s.provider_url:
        ok = False
        try:
            with urllib.request.urlopen(s.provider_url.rstrip("/") + "/v1/models", timeout=3) as r:
                ok = r.status == 200
        except Exception:
            ok = False
        checks.append(("provider URL", ok, s.provider_url))
    else:
        checks.append(("provider URL", True, "not set (harness config is used)"))
    built = len(all_tasks(s))
    checks.append(("tasks built", built > 0, f"{built} in {s.tasks_dir}"))
    width = max(len(c[0]) for c in checks)
    rc = 0
    for name, ok, detail in checks:
        print(f"{'ok  ' if ok else 'FAIL'} {name:<{width}}  {detail}")
        rc |= 0 if ok else 1
    return rc


def cmd_welcome(args) -> int:
    from . import __version__, ui
    from .config import task_catalog

    s = _settings(args)
    built = len(all_tasks(s))
    total = len(task_catalog())
    examples = [
        ("agentbench build --only t1-knapsack,t14-logic",
         "generate a fast subset to try things out"),
        ("agentbench models --harness codex --filter qwen",
         "see which model ids your harness exposes"),
        ("agentbench preflight --models opencode-go/qwen3.8-flash",
         "one cheap turn: is the model really usable?"),
        ('agentbench run --models "a,b" --run-id r1',
         "run all built tasks, one lane per model"),
        ("agentbench grade ~/.cache/agentbench/runs/r1",
         "score it: per task, per category, report.json"),
        ("agentbench compare RUN1 RUN2 RUN3",
         "median across repetitions"),
    ]
    ui.welcome(version=__version__, home=s.home, built=built, total=total,
               harness=s.harness, examples=examples, plain=ui.PLAIN)
    return 0


def cmd_compare(args) -> int:
    """Aggregate several graded runs (repetitions) into mean/min-max tables."""
    import statistics

    runs = []
    for entry in args.run_dirs:
        path = Path(entry).expanduser() / "report.json"
        if not path.exists():
            print(f"error: {path} not found - grade the run first", file=sys.stderr)
            return 2
        runs.append(json.loads(path.read_text()))
    per_model: dict[str, list[dict]] = {}
    for rep in runs:
        for m in rep["models"]:
            per_model.setdefault(m["model"], []).append(m)
    tasks = sorted(next(iter(per_model.values()))[0]["tasks"])
    print("| task | " + " | ".join(n.split("/")[-1] for n in per_model) + " |")
    print("|---" * (len(per_model) + 1) + "|")
    for t in tasks:
        cells = []
        for name, reps in per_model.items():
            vals = [r["tasks"][t]["score"] for r in reps]
            cells.append(f"{statistics.mean(vals):.0f} ({min(vals):.0f}-{max(vals):.0f})")
        print(f"| {t} | " + " | ".join(cells) + " |")
    print("| **overall** | " + " | ".join(
        f"**{statistics.mean([r['overall'] for r in reps]):.1f}**"
        for reps in per_model.values()) + " |")
    print()
    for name, reps in per_model.items():
        print(f"{name}: " + " ".join(f"{r['overall']:.1f}" for r in reps))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agentbench",
        description="Agentic coding benchmark: build tasks, run models, grade runs.")
    p.add_argument("--version", action="version", version=f"agentbench {__version__}")
    p.add_argument("--home", help=f"workspace directory (default: {default_home()})")
    p.add_argument("--plain", action="store_true", help="disable colors/live dashboard")
    sub = p.add_subparsers(dest="cmd")

    h = sub.add_parser("help", help="show the command guide")
    h.set_defaults(func=cmd_welcome)

    b = sub.add_parser("build", help="generate task fixtures and hidden tests")
    b.add_argument("--only", action="append", help="restrict to task ids (repeatable)")
    b.set_defaults(func=cmd_build)

    l = sub.add_parser("list", help="list tasks and categories")
    l.add_argument("--json", action="store_true")
    l.set_defaults(func=cmd_list)

    r = sub.add_parser("run", help="run tasks against one or more models")
    r.add_argument("--models", action="append", required=True,
                   help="model ids, comma or space separated (repeatable)")
    r.add_argument("--tasks", action="append", help="task ids (default: all built)")
    r.add_argument("--harness", choices=sorted(HARNESSES),
                   help="agent harness to drive (default: codex or $AGENTBENCH_HARNESS)")
    r.add_argument("--provider-url", "--gateway", dest="provider_url",
                   help="optional base URL for an isolated Codex provider")
    r.add_argument("--agent-cmd", help="command template for --harness cmd; "
                                       "placeholders: {prompt} {model} {cwd}")
    r.add_argument("--inherit", dest="isolate", action="store_false",
                   help="reuse your own agent config/auth instead of an isolated home")
    r.add_argument("--no-preflight", dest="preflight", action="store_false",
                   help="skip the availability check before running")
    r.add_argument("--run-id")
    r.add_argument("--timeout", type=int)
    r.add_argument("--effort", choices=["minimal", "low", "medium", "high"])
    r.add_argument("--workers", type=int)
    r.add_argument("--resume", action="store_true")
    r.set_defaults(func=cmd_run)

    g = sub.add_parser("grade", help="grade a run directory")
    g.add_argument("run_dir")
    g.add_argument("--weights", help="TOML/JSON file with [categories] weights")
    g.add_argument("--markdown", action="store_true", help="print markdown instead of tables")
    g.add_argument("--budgets", help="TOML/JSON with per-task {tool_calls,tokens_in,seconds}")
    g.add_argument("--budget-mode", choices=["soft", "hard", "off"], default="soft")
    g.add_argument("--budget-floor", type=float, default=0.35)
    g.add_argument("--budget-bonus", type=float, default=0.10)
    g.set_defaults(func=cmd_grade)

    ml = sub.add_parser("models", help="list models the harness can enumerate")
    ml.add_argument("--harness", choices=sorted(HARNESSES))
    ml.add_argument("--provider-url", "--gateway", dest="provider_url")
    ml.add_argument("--filter", help="substring filter")
    ml.set_defaults(func=cmd_models)

    pf = sub.add_parser("preflight", help="check that models are usable before a run")
    pf.add_argument("--models", action="append", required=True)
    pf.add_argument("--harness", choices=sorted(HARNESSES))
    pf.add_argument("--provider-url", "--gateway", dest="provider_url")
    pf.add_argument("--agent-cmd")
    pf.add_argument("--inherit", dest="isolate", action="store_false")
    pf.set_defaults(func=cmd_preflight)

    st = sub.add_parser("selftest", help="validate every grader against its reference")
    st.set_defaults(func=cmd_selftest)

    d = sub.add_parser("doctor", help="check local prerequisites")
    d.add_argument("--harness", choices=sorted(HARNESSES),
                   help="check the prerequisites for a specific harness")
    d.set_defaults(func=cmd_doctor)

    c = sub.add_parser("compare", help="aggregate repetitions (needs graded runs)")
    c.add_argument("run_dirs", nargs="+")
    c.set_defaults(func=cmd_compare)
    return p


def main(argv=None) -> int:
    from . import ui

    args = build_parser().parse_args(argv)
    ui.set_plain(bool(getattr(args, "plain", False)))
    if not getattr(args, "cmd", None):
        return cmd_welcome(args)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
