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


def _settings(args) -> Settings:
    s = Settings()
    if getattr(args, "home", None):
        s.home = Path(args.home).expanduser()
    s.effort = getattr(args, "effort", None) or s.effort
    s.timeout = getattr(args, "timeout", None) or s.timeout
    s.workers = getattr(args, "workers", None) or s.workers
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
    runs = run(s, models, tasks=tasks, run_id=args.run_id, resume=args.resume)
    print(f"runs: {runs}")
    return 0


def cmd_grade(args) -> int:
    from . import grading

    s = _settings(args)
    grading.configure(s.home)
    sys.argv = ["agentbench-grade", str(args.run_dir)]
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
    codex = Path(s.codex)
    checks.append(("codex binary", codex.exists(), str(codex)))
    checks.append(("git", shutil.which("git") is not None, shutil.which("git") or ""))
    checks.append(("npx (browser MCP)", shutil.which("npx") is not None,
                   shutil.which("npx") or ""))
    gateway = os.environ.get("AGENTBENCH_GATEWAY", "http://127.0.0.1:3425")
    ok = False
    try:
        with urllib.request.urlopen(gateway.rstrip("/") + "/v1/models", timeout=3) as r:
            ok = r.status == 200
    except Exception:
        ok = False
    checks.append(("gateway", ok, gateway))
    built = len(all_tasks(s))
    checks.append(("tasks built", built > 0, f"{built} in {s.tasks_dir}"))
    width = max(len(c[0]) for c in checks)
    rc = 0
    for name, ok, detail in checks:
        print(f"{'ok  ' if ok else 'FAIL'} {name:<{width}}  {detail}")
        rc |= 0 if ok else 1
    return rc


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="agentbench",
        description="Agentic coding benchmark: build tasks, run models, grade runs.")
    p.add_argument("--version", action="version", version=f"agentbench {__version__}")
    p.add_argument("--home", help=f"workspace directory (default: {default_home()})")
    sub = p.add_subparsers(dest="cmd", required=True)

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
    r.add_argument("--run-id")
    r.add_argument("--timeout", type=int)
    r.add_argument("--effort", choices=["minimal", "low", "medium", "high"])
    r.add_argument("--workers", type=int)
    r.add_argument("--resume", action="store_true")
    r.set_defaults(func=cmd_run)

    g = sub.add_parser("grade", help="grade a run directory")
    g.add_argument("run_dir")
    g.set_defaults(func=cmd_grade)

    st = sub.add_parser("selftest", help="validate every grader against its reference")
    st.set_defaults(func=cmd_selftest)

    d = sub.add_parser("doctor", help="check local prerequisites")
    d.set_defaults(func=cmd_doctor)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
