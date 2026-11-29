"""Render the README's performance tables from compare.py's results.

compare.py --readme writes everything between the README's benchmark markers
from here, so that part of the README is never edited by hand.
"""

START, END = "<!-- benchmark:start -->", "<!-- benchmark:end -->"
STACKS = ("ngh2", "h2")
LOWER_IS_BETTER = {"P50 µs", "P99 µs", "KiB/connection"}
REQUESTS = ("1 in flight", "100 in flight", "1 in flight, many headers")
# One table per dimension, so each compares like with like:
# (title, lower is better, [(scenario, metric, row label)]).
TABLES = [
    ("Connections per second", False, [("connection setup", "connections/s", "")]),
    (
        "Bulk transfer, Gbit/s",
        False,
        [
            (f"{direction}, {window}", "Gbit/s", f"{direction}, {window}")
            for window in ("default window", "maximum window")
            for direction in ("download", "upload")
        ]
        + [("upload, 100 writes of 10 KiB", "Gbit/s", "upload, 100 writes of 10 KiB")],
    ),
    (
        "Requests per second",
        False,
        [(f"requests, {label}", "requests/s", label) for label in REQUESTS],
    ),
    (
        "Request latency, µs",
        True,
        [
            (f"requests, {label}", metric, f"{metric.split()[0]}, {label}")
            for label in REQUESTS
            for metric in ("P50 µs", "P99 µs")
        ],
    ),
    (
        "Memory per idle connection, KiB",
        True,
        [("idle connections", "KiB/connection", "")],
    ),
]
# The README shows the first tables; the rest fold under this summary.
SHOWN = 3
SUMMARY = "Request latency and memory"


def number(value: float) -> str:
    return f"{value:,.0f}" if value >= 100 else f"{value:#.3g}"


def advantage(row: dict) -> float:
    """How many times better ngh2 does, whichever way the metric points."""
    ratio = row["ngh2"] / row["h2"]
    return 1 / ratio if row["metric"] in LOWER_IS_BETTER else ratio


def table(title: str, lower: bool, rows: list[tuple[str, dict]]) -> list[str]:
    stacks = [stack for stack in STACKS if stack in rows[0][1]]
    both = len(stacks) == len(STACKS)
    header = ["", *stacks, *(["ngh2 advantage"] if both else [])]
    lines = [
        f"**{title}** ({'lower' if lower else 'higher'} is better)",
        "",
        "| " + " | ".join(header) + " |",
        "|---|" + "---:|" * (len(header) - 1),
    ]
    for label, row in rows:
        cells = [number(row[stack]) for stack in stacks]
        if both:
            ratio = advantage(row)
            # Where the other library does better, name it and invert the ratio.
            other = "" if ratio >= 1 else f"{STACKS[1]} "
            cells.append(f"{other}{max(ratio, 1 / ratio):.1f}\N{MULTIPLICATION SIGN}")
        lines.append(f"| {label or 'HTTP/2'} | " + " | ".join(cells) + " |")
    return [*lines, ""]


def environment_line(env: dict) -> str:
    python = f"{env['implementation']} {env['python']}"
    if env["free_threaded"]:
        python += " free-threaded"
    parts = [
        *(f"{name} {version}" for name, version in env["versions"].items()),
        python,
        env["cpu"],
        env["os"],
        env["date"],
    ]
    return f"_Environment: {' · '.join(parts)}_"


def render(results: dict) -> str:
    """Return the Markdown tables and environment line for ``results``."""
    found = {(r["scenario"], r["metric"]): r for r in results["results"]}
    tables = []
    for title, lower, entries in TABLES:
        rows = [
            (label, found[scenario, metric])
            for scenario, metric, label in entries
            if (scenario, metric) in found
        ]
        tables.append(table(title, lower, rows) if rows else [])
    lines = [line for lines in tables[:SHOWN] for line in lines]
    if folded := [line for lines in tables[SHOWN:] for line in lines]:
        lines += ["<details>", f"<summary>{SUMMARY}</summary>", "", *folded]
        lines += ["</details>", ""]
    return "\n".join([*lines, environment_line(results["environment"])]) + "\n"


def replace_marked(document: str, section: str) -> str:
    """Return ``document`` with the text between the markers replaced."""
    before, start, rest = document.partition(START)
    _, end, after = rest.partition(END)
    if not start or not end:
        raise ValueError(f"{START} and {END} not found")
    return f"{before}{START}\n\n{section}\n{END}{after}"
