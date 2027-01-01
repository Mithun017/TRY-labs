"""Acyclic laboratory graphs. Only reviewed in-process callables run inside the child."""

import re
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import Field, model_validator

from try_labs.agents.plan import schedule
from try_labs.contracts import Metric, Observation, Plugin, Result, Spec, Strict
from try_labs.lab import core, fields, science, systems  # noqa: F401
from try_labs.lab.catalog import models, scale
from try_labs.lab.intent import match


class Node(Strict):
    id: str = Field(pattern=r"^[a-z][a-z0-9]{0,23}$")
    model: str = Field(max_length=45)
    version: Literal["1.0"] = "1.0"
    values: dict[str, int | float | str] = Field(default_factory=dict, max_length=24)
    x: float = Field(0, ge=-5000, le=5000)
    y: float = Field(0, ge=-5000, le=5000)


class Wire(Strict):
    source: str
    output: str
    target: str
    port: str


class Axis(Strict):
    node: str
    port: str
    start: float
    end: float
    count: int = Field(ge=2, le=25, default=9)


def demo():
    return [
        Node(id="gas", model="gas", x=65, y=155),
        Node(id="load", model="piston", x=455, y=35),
        Node(id="math", model="inverse", x=455, y=322),
    ]


def wires():
    return [
        Wire(source="gas", output="pressure", target="load", port="pressure"),
        Wire(source="gas", output="slope", target="math", port="slope"),
    ]


class Graph(Spec):
    domain: Literal["lab.graph"] = "lab.graph"
    engine: Literal["graph.v1"] = "graph.v1"
    nodes: list[Node] = Field(default_factory=demo, min_length=1, max_length=16)
    wires: list[Wire] = Field(default_factory=wires, max_length=40)
    axes: list[Axis] = Field(default_factory=list, max_length=2)
    objective: str = Field(default="", max_length=100)
    goal: float = 0
    hypothesis: str = Field(default="", max_length=1000)

    def layers(self):
        remaining = {n.id: n for n in self.nodes}
        while remaining:
            waiting = {w.target for w in self.wires if w.source in remaining}
            ids = sorted(set(remaining) - waiting)
            if not ids:
                raise ValueError("Circular dependency. Disconnect a wire before running.")
            yield [remaining.pop(k) for k in ids]

    @model_validator(mode="after")
    def validate_graph(self):
        nodes = {n.id: n for n in self.nodes}
        if len(nodes) != len(self.nodes):
            raise ValueError("Duplicate node")
        for n in self.nodes:
            if n.model not in models:
                raise ValueError("Unregistered model")
            n.values = models[n.model].normalize(n.values)
        used = set()
        for w in self.wires:
            if w.source not in nodes or w.target not in nodes:
                raise ValueError("Wire endpoint missing")
            a, b = models[nodes[w.source].model], models[nodes[w.target].model]
            if w.output not in a.outputs or w.port not in b.inputs:
                raise ValueError("Unknown port")
            scale(a.outputs[w.output], b.inputs[w.port]["unit"])
            if (w.target, w.port) in used:
                raise ValueError("Input already connected")
            used.add((w.target, w.port))
        list(self.layers())
        budget = 1
        for a in self.axes:
            if a.node not in nodes or (a.node, a.port) in used:
                raise ValueError("Select a free input")
            field = models[nodes[a.node].model].inputs.get(a.port)
            if not field or field["unit"] == "text":
                raise ValueError("Choose a numeric input")
            used.add((a.node, a.port))
            budget *= a.count
        if budget * len(nodes) > 256:
            raise ValueError("Limit 256 model evaluations per sweep")
        if self.objective and self.objective not in {
            f"{n.id}.{k}" for n in self.nodes for k in models[n.model].outputs
        }:
            raise ValueError("Unknown objective")
        return self


def execute(s, overrides=None, cache=None, plan=None):
    completed = {}
    overrides = overrides or {}
    cache = {} if cache is None else cache

    def step(n):
        m = models[n.model]
        inputs = {**n.values, **overrides.get(n.id, {})}
        upstream = {}
        for w in s.wires:
            if w.target != n.id:
                continue
            src = completed[w.source]
            upstream[w.port] = src
            val = src.outputs[w.output]
            if isinstance(val, str):
                raise ValueError(f"{w.output} has no numeric value")  # noqa: TRY004
            inputs[w.port] = val * scale(
                models[src.model].outputs[w.output], m.inputs[w.port]["unit"]
            )
        key = (n.id, tuple(inputs.items()), tuple(id(v) for v in upstream.values()))
        if key in cache:
            return cache[key]
        vals, rows, notes = m.calculate(inputs, s.seed)
        if n.model == "piston" and (src := upstream.get("pressure")) and src.model == "gas":
            rows = [
                {
                    "temperature K": r["temperature K"],
                    "force N": r["pressure kPa"] * 1000 * inputs["area"],
                    "net N": (r["pressure kPa"] * 1000 - inputs["outside"]) * inputs["area"],
                }
                for r in src.samples
            ]
        if n.model == "inverse" and (src := upstream.get("slope")) and src.model == "gas":
            lo, hi = sorted([src.inputs["start"], src.inputs["end"]])
            notes.append(
                "Within plotted interval"
                if lo <= vals["temperature"] <= hi
                else "Outside plotted interval · no crossing"
            )
        ob = Observation(
            node=n.id,
            model=n.model,
            inputs=inputs,
            outputs=vals,
            samples=rows,
            notes=notes,
            method=m.formula,
            reference=m.reference,
            assumptions=m.limits,
        )
        cache[key] = ob
        return ob

    with ThreadPoolExecutor(max_workers=3) as pool:
        for layer in plan or s.layers():
            batch = list(pool.map(step, layer)) if len(layer) > 1 else [step(layer[0])]
            completed.update({o.node: o for o in batch})
    return [completed[n.id] for n in s.nodes]


class Laboratory(Plugin):
    model = Graph
    actions = Plugin.actions + ("branch", "sweep", "target")
    fixture = "tests/test_graph.py"
    calibration = "Per-node references and assumptions"
    assumptions = ("Use only within each node's stated limits.",)
    metrics = ("Typed model outputs",)

    def run(self, s):
        from itertools import product

        cache = {}
        plan, planner = schedule(s)
        obs = execute(s, cache=cache, plan=plan)
        metrics = [
            Metric(
                name=f"{o.node}.{k}",
                value=v,
                unit=models[o.model].outputs[k],
                method=o.method,
                category="calculated" if not isinstance(v, str) else "simulated",
            )
            for o in obs
            for k, v in o.outputs.items()
        ]
        notes = []
        rows = []
        if s.axes:
            candidates = []
            for values in product(
                *[
                    [a.start + (a.end - a.start) * j / (a.count - 1) for j in range(a.count)]
                    for a in s.axes
                ]
            ):
                settings = {}
                row = {}
                for a, v in zip(s.axes, values):
                    settings.setdefault(a.node, {})[a.port] = v
                    row[a.node + "." + a.port + " input"] = v
                try:
                    test = execute(s, settings, cache, plan)
                    row.update({f"{o.node}.{k}": v for o in test for k, v in o.outputs.items()})
                    row["status"] = "valid"
                    if s.objective and isinstance(row[s.objective], float):
                        candidates.append((abs(row[s.objective] - s.goal), len(rows) + 1))
                except (ValueError, ArithmeticError) as exc:
                    row["status"] = str(exc)[:160]
                rows.append(row)
            if s.objective:
                if candidates:
                    error, best = min(candidates)
                    notes.append(
                        f"Closest sampled {s.objective} to {s.goal:g} at row {best}. Absolute error {error:g}. {sum(d == error for d, _ in candidates)} tied sample(s). No claim between samples."
                    )
                else:
                    notes.append("No feasible numeric samples.")
            keys = dict.fromkeys(k for row in rows for k in row)
            rows = [{k: row.get(k, "—") for k in keys} for row in rows]
        return Result(
            metrics=metrics,
            observations=obs,
            rows=rows,
            notes=notes,
            checks=[
                "Typed acyclic graph",
                "Input bounds and finite results",
                f"Planner · {planner} · {len(plan)} " + ("round" if len(plan) == 1 else "rounds"),
            ],
        )

    def validate_result(self, s, r):
        super().validate_result(s, r)
        if [(o.node, o.model) for o in r.observations] != [(n.id, n.model) for n in s.nodes]:
            raise ValueError("Incomplete graph")


def interpret(q):
    text = (
        " ".join([q.question, *[x.text for x in q.sources]])
        .lower()
        .strip()
        .replace("−", "-")
        .replace("²", "^2")
    )
    text = re.sub(r"\s+", " ", text)
    common = {"question": q.question, "sources": q.sources}
    text = (
        text.replace("ten litres", "10 L".lower())
        .replace("three hundred kelvin", "300 K".lower())
        .replace("four hundred and fifty kelvin", "450 K".lower())
    )
    csv_sources = [x for x in q.sources if x.name.lower().endswith(".csv")]
    if csv_sources and csv_sources[0].text.partition("\n")[0].count(",") == 1:
        if len(q.sources) != 1:
            raise ValueError("Use one calibration CSV at a time")
        data = csv_sources[0].text
        models["fit"].calculate({"data": data}, 42)
        return Graph(nodes=[Node(id="n1", model="fit", values={"data": data})], wires=[], **common)
    for a, b, out, port, pattern in [
        (
            "workload",
            "battery",
            "power",
            "power",
            r"battery.*(?:workload|hardware)|workload.*battery",
        ),
        ("fluid", "latency", "wait", "queue", r"queue.*network|network.*queue"),
    ]:
        if re.search(pattern, text):
            return Graph(
                nodes=[
                    Node(id="first", model=a, x=60, y=120),
                    Node(id="second", model=b, x=445, y=120),
                ],
                wires=[Wire(source="first", output=out, target="second", port=port)],
                **common,
            )
    if re.search("constant pressure|isobaric", text):
        _, params = match(text, q.question)
        return Graph(nodes=[Node(id="n1", model="isobar", values=params)], wires=[], **common)
    if re.search(
        r"\b(?:ideal gas|locked piston|rigid chamber|fixed volume.{0,70}pressure|double (?:only )?the volume)\b",
        text,
    ):
        s = Graph(**common)
        params = s.nodes[0].values
        for key, pattern in [
            ("volume", r"(-?[\d.]+)[ -]*(?:l\b|lit(?:re|er))"),
            ("moles", r"(-?[\d.]+)\s*mol"),
            ("area", r"(-?[\d.]+)\s*(?:m\^?2|square met)"),
            ("target", r"(-?[\d.]+)\s*kpa"),
        ]:
            vals = {float(a) for a in re.findall(pattern, text)}
            if len(vals) > 1:
                raise ValueError(f"Confirm conflicting {key} values")
            if vals:
                s.nodes[{"area": 1, "target": 2}.get(key, 0)].values[key] = vals.pop()
        temps = re.findall(r"(-?\d+(?:\.\d+)?)\s*(?:k\b|kelvin)", text)
        if temps:
            params["start"] = float(temps[0])
        if len(temps) > 1:
            params["end"] = float(temps[1])
        if re.search(r"\d\s*°?c\b", text):
            raise ValueError("Specify absolute temperatures in K")
        if "double" in text and "volume" in text:
            params["volume"] *= 2
        return Graph.model_validate(s.model_dump())
    if text == models["memory"].question.lower():
        return Graph(nodes=[Node(id="n1", model="memory")], wires=[], **common)
    if re.search(r"\b(?:ram\b|ddr|laptop|firmware|model:)", text):
        return None
    key = None
    values = {}
    if "quadratic" in text or "x^2" in text and not re.search("integr|deriv", text):
        key = "quadratic"
        if "x^2" in text:
            m = re.fullmatch(
                r"(?:solve)?([+-]?\d*\.?\d*)x\^2([+-]\d*\.?\d*)x([+-]\d+\.?\d*)(?:=0)?[?.]?",
                text.replace(" ", ""),
            )
            if not m:
                raise ValueError("Use ax² + bx + c = 0 with explicit linear and constant terms")
            a, b, c = m.groups()
            values = {
                "a": float(a + "1" if a in ("", "+", "-") else a),
                "b": float(b + "1" if b in ("+", "-") else b),
                "c": float(c),
            }
    elif "dilut" in text:
        key = "dilution"
        for k, v in zip(["initial", "final"], re.findall(r"(-?[\d.]+)\s*ml", text)):
            values[k] = float(v)
        if m := re.search(r"(-?[\d.]+)\s*mol/l", text):
            values["concentration"] = float(m[1])
    else:
        key, values = match(text, " ".join([q.question, *[x.text for x in q.sources]]))
    if key:
        return Graph(
            nodes=[Node(id="n1", model=key, values=values, x=160, y=150)], wires=[], **common
        )
    return None
