"""Terminal UI helpers (Rich), with a plain-text escape hatch."""
from __future__ import annotations

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

PLAIN = False


def set_plain(value: bool) -> None:
    global PLAIN
    PLAIN = value


def live(renderable):
    from rich.live import Live

    return Live(renderable, console=console(), refresh_per_second=4, transient=False)


def console() -> Console:
    return Console(highlight=False)


def colour(score: float) -> str:
    if score >= 90:
        return "green"
    if score >= 70:
        return "yellow"
    if score >= 40:
        return "dark_orange"
    return "red"


def bar(score: float, width: int = 10) -> Text:
    filled = round(score / 100 * width)
    t = Text()
    t.append("█" * filled, style=colour(score))
    t.append("░" * (width - filled), style="grey37")
    return t


def score_cell(score: float) -> Text:
    t = Text(f"{score:5.0f} ", style=colour(score))
    t.append_text(bar(score))
    return t


def header(home) -> Panel:
    from . import __version__

    body = Text.assemble(
        ("agentbench ", "bold"),
        (f"v{__version__}", "dim"),
        ("  ·  ", "dim"),
        (str(home), "cyan"),
    )
    return Panel(body, box=box.ROUNDED, padding=(0, 1))


class RunDashboard:
    """Live table of (model, task) states while tasks execute."""

    def __init__(self, models: list[str], tasks: list[str], run_dir) -> None:
        self.models = models
        self.tasks = tasks
        self.run_dir = run_dir
        self.state = {(m, t): {"status": "queued", "t0": None, "exit": None,
                               "secs": 0.0} for m in models for t in tasks}
        self.started = __import__("time").time()

    def running(self, model: str, task: str) -> None:
        import time

        self.state[(model, task)] = {"status": "running", "t0": time.time(),
                                     "exit": None, "secs": 0.0}

    def done(self, model: str, task: str, exit_code: int, secs: float) -> None:
        self.state[(model, task)] = {"status": "done", "t0": None,
                                     "exit": exit_code, "secs": secs}

    def render(self) -> Table:
        import time

        table = Table(box=box.SIMPLE_HEAD, expand=False, pad_edge=False)
        table.add_column("model", style="cyan", no_wrap=True)
        table.add_column("done", justify="right")
        table.add_column("task", no_wrap=True)
        table.add_column("state")
        table.add_column("time", justify="right", style="dim")

        for model in self.models:
            rows = [self.state[(model, t)] for t in self.tasks]
            finished = sum(1 for r in rows if r["status"] == "done")
            current = next((t for t in self.tasks
                            if self.state[(model, t)]["status"] == "running"), None)
            for i, task in enumerate(self.tasks):
                st = self.state[(model, task)]
                if st["status"] == "queued":
                    continue
                if st["status"] == "running":
                    state = Text("running", style="yellow")
                    secs = time.time() - (st["t0"] or time.time())
                else:
                    ok = st["exit"] == 0
                    state = Text("ok" if ok else f"exit {st['exit']}",
                                 style="green" if ok else "red")
                    secs = st["secs"]
                first = model if i == 0 else ""
                progress = f"{finished}/{len(self.tasks)}" if i == 0 else ""
                table.add_row(first, progress, task, state, f"{secs:5.0f}s")
            if current is None and finished == len(self.tasks):
                table.add_section()
        return table


def summary_panel(model: str, overall: float, wall_s: float, tokens_in: int,
                  tokens_out: int, calls: int) -> Panel:
    body = Text.assemble(
        (f"{overall:5.1f}", f"bold {colour(overall)}"), (" overall   ", "dim"),
        (f"{wall_s/60:.0f} min", "cyan"), ("   ", "dim"),
        (f"{tokens_in/1e6:.1f}M in / {tokens_out/1e3:.0f}k out", "cyan"), ("   ", "dim"),
        (f"{calls} tool calls", "cyan"),
    )
    return Panel(body, title=model, title_align="left", box=box.ROUNDED, padding=(0, 1))


def group(*items):
    return Group(*items)


COMMANDS = [
    ("build", "generate task fixtures, hidden tests and answers"),
    ("list", "list the 26 tasks and their categories"),
    ("models", "list models the harness can enumerate"),
    ("preflight", "check that models are usable before a run"),
    ("run", "run tasks against one or more models"),
    ("grade", "score a run directory (tables + report.json)"),
    ("compare", "aggregate several graded runs (repetitions)"),
    ("selftest", "validate every grader against its reference"),
    ("doctor", "check codex/claude/git/npx/gateway prerequisites"),
]


def welcome(*, version: str, home, built: int, total: int, harness: str,
            examples: list[tuple[str, str]], plain: bool = False) -> None:
    """Friendly landing screen for a bare `agentbench` invocation."""
    if plain:
        print(f"agentbench {version}  ·  {home}")
        print(f"{built}/{total} tasks built  ·  harness: {harness}\n")
        print("commands:")
        for name, desc in COMMANDS:
            print(f"  {name:<10} {desc}")
        print("\nexamples:")
        for cmd, why in examples:
            print(f"  {cmd}\n      {why}")
        return

    c = console()
    body = Text()
    body.append(f"tasks    {built}/{total} built\n" if built else "tasks    not built yet\n", style="")
    body.append(f"harness  {harness}\n\n", style="")
    for cmd, why in examples:
        body.append("$ " + cmd + "\n", style="bold cyan")
        body.append("    " + why + "\n", style="grey70")
    c.print(Panel(body, title=f"agentbench {version}", title_align="left",
                  box=box.ROUNDED, padding=(0, 1)))

    tab = Table(box=box.SIMPLE_HEAD, pad_edge=False, show_edge=False)
    tab.add_column("command", style="cyan", no_wrap=True)
    tab.add_column("what it does", style="grey70")
    for name, desc in COMMANDS:
        tab.add_row(name, desc)
    c.print(tab)
    c.print("[dim]agentbench <command> --help   ·   docs: "
            "https://github.com/tiagoflino/agentbench/tree/main/docs[/]")
