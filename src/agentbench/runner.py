"""Run benchmark tasks against models, one lane per model."""
from __future__ import annotations

import concurrent.futures as cf
import contextlib
import os
import shutil
import signal
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from . import ui
from .config import Settings, all_tasks, write_harness_home


def _slug(model: str) -> str:
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in model)


def _port_for(slug: str, task: str) -> int:
    import zlib

    return 8800 + zlib.crc32(f"{slug}{task}".encode()) % 200


def run_one(settings: Settings, model: str, task: str, dst: Path, harness: Path) -> dict:
    src = settings.tasks_dir / task
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        target = dst / item.name
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)
    (dst / ".model").write_text(model + "\n")
    port = _port_for(_slug(model), task)
    spec = (dst / "task.md").read_text().replace("{{PORT}}", str(port))
    (dst / "task.md").write_text(spec)
    (dst / ".port").write_text(str(port))

    env = dict(os.environ, CODEX_HOME=str(harness))
    started = time.time()
    proc = subprocess.Popen(
        [settings.codex, "exec", "-C", str(dst), "-m", model,
         "-c", f'model_reasoning_effort="{settings.effort}"',
         "--skip-git-repo-check", "--ephemeral", "--json",
         "-o", "last.txt", spec],
        cwd=dst, env=env, stdout=open(dst / "events.jsonl", "w"),
        stderr=open(dst / "stderr.log", "w"), start_new_session=True,
    )
    code = 0
    try:
        code = proc.wait(timeout=settings.timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        code = 124
    (dst / "exit_code").write_text(str(code) + "\n")
    (dst / "duration_s").write_text(str(int(time.time() - started)) + "\n")
    subprocess.run(["pkill", "-f", f"http.server {port}"], capture_output=True)
    return {"model": model, "task": task, "exit": code,
            "seconds": int(time.time() - started)}


def run(settings: Settings, models: list[str], tasks: list[str] | None = None,
        run_id: str | None = None, resume: bool = False,
        ui_enabled: bool = True) -> Path:
    harness = write_harness_home(settings)
    tasks = tasks or all_tasks(settings)
    if not tasks:
        raise SystemExit("no tasks built - run `agentbench build` first")
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    runs = settings.runs_dir / run_id
    runs.mkdir(parents=True, exist_ok=True)

    dash = ui.RunDashboard(models, tasks, runs) if ui_enabled else None

    def lane(model: str):
        slug = _slug(model)
        results = []
        for task in tasks:
            dst = runs / slug / task
            if resume and (dst / "last.txt").exists() and (dst / "exit_code").exists() \
                    and (dst / "last.txt").stat().st_size:
                print(f"[skip] {slug}/{task}", flush=True)
                if dash:
                    dash.done(model, task, 0, 0)
                continue
            if dst.exists():
                shutil.rmtree(dst)
            if dash:
                dash.running(model, task)
            res = run_one(settings, model, task, dst, harness)
            if dash:
                dash.done(model, task, res["exit"], res["seconds"])
            else:
                print(f"[{time.strftime('%H:%M:%S')}] {slug}/{task} exit={res['exit']} "
                      f"{res['seconds']}s", flush=True)
            results.append(res)
        return results

    live = ui.live(dash.render()) if dash else contextlib.nullcontext()
    stop = threading.Event()

    def ticker():
        while not stop.wait(0.4):
            live.update(dash.render())

    with live:
        worker = threading.Thread(target=ticker, daemon=True) if dash else None
        if worker:
            worker.start()
        try:
            with cf.ThreadPoolExecutor(max_workers=max(1, len(models))) as pool:
                list(pool.map(lane, models))
        finally:
            stop.set()
            if dash:
                live.update(dash.render())
    (runs / "models.txt").write_text("\n".join(models) + "\n")
    return runs
