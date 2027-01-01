"""Only dependency masks cross the process boundary. Never execute a submitted path."""

import os
import subprocess
from pathlib import Path

BINARY = Path(__file__).resolve().parent / "bin" / ("planner.exe" if os.name == "nt" else "planner")


def native(masks):
    env = {k: v for k, v in os.environ.items() if k.upper() in {"WINDIR", "SYSTEMROOT"}}
    proc = subprocess.run(
        [str(BINARY), *map(str, masks)],
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=1,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return proc.stdout


def verify(masks, raw):
    """A node must be scheduled exactly one round after its last predecessor."""
    if not raw or len(raw) > 128:
        raise ValueError("Invalid schedule size")
    lines = raw.splitlines()
    seen = 0
    levels = {}
    batches = []
    for level, line in enumerate(lines, 1):
        if not line.isdigit() or len(line) > 5:
            raise ValueError("Invalid batch")
        batch = int(line)
        if batch == 0 or batch & seen or batch >= 1 << len(masks):
            raise ValueError("Duplicate or unknown node")
        seen |= batch
        items = [j for j in range(len(masks)) if batch & (1 << j)]
        batches.append(items)
        for j in items:
            levels[j] = level
    if len(levels) != len(masks):
        raise ValueError("Incomplete schedule")
    for i, mask in enumerate(masks):
        deps = [levels[j] for j in range(len(masks)) if mask & (1 << j)]
        if levels[i] != 1 + max(deps, default=0):
            raise ValueError("Invalid dependency round")
    return batches


def schedule(graph):
    nodes = sorted(graph.nodes, key=lambda n: n.id)
    index = {n.id: i for i, n in enumerate(nodes)}
    masks = [0] * len(nodes)
    for w in graph.wires:
        masks[index[w.target]] |= 1 << index[w.source]
    if BINARY.is_file():
        try:
            groups = verify(masks, native(masks))
        except (OSError, subprocess.SubprocessError, ValueError):
            return list(graph.layers()), "Python fallback"
        return [[nodes[i] for i in group] for group in groups], "Blood 0.0.30"
    return list(graph.layers()), "Python"
