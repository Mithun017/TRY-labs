"""Only explicit registrations can be executed. Units are semantic port types."""

import math
from collections.abc import Callable
from dataclasses import dataclass

models = {}
conversions = {
    ("kPa", "Pa"): 1000,
    ("L", "m³"): 0.001,
    ("mL", "L"): 0.001,
    ("h", "s"): 3600,
    ("ms", "s"): 0.001,
    ("km", "m"): 1000,
    ("mm²", "m²"): 1e-6,
    ("mm", "m"): 0.001,
    ("ha", "m²"): 10000,
    ("Wh", "J"): 3600,
    ("km/s", "m/s"): 1000,
    ("min", "s"): 60,
    ("rad", "°"): 180 / math.pi,
    ("GB", "B"): 1e9,
}
conversions.update({(b, a): 1 / f for (a, b), f in conversions.items()})


def scale(a, b):
    if a == b and a not in ("text", "status", ""):
        return 1
    if (a, b) not in conversions:
        raise ValueError(f"Incompatible ports: {a} to {b}")
    return conversions[a, b]


def field(value, unit="", low=-1e6, high=1e6, step=0.1):
    return {"value": value, "unit": unit, "low": low, "high": high, "step": step}


def choice(value, *options):
    return {"value": value, "unit": "text", "options": list(options)}


@dataclass
class Model:
    key: str
    name: str
    subject: str
    question: str
    inputs: dict
    outputs: dict
    formula: str
    limits: str
    reference: str
    solve: Callable
    view: str

    def describe(self):
        return {
            "id": self.key,
            "name": self.name,
            "subject": self.subject,
            "question": self.question,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "formula": self.formula,
            "limits": self.limits,
            "reference": self.reference,
            "view": self.view,
            "version": "1.0",
            "license": "Original Trylabs implementation",
            "runtime": "Local Python 3.12+ · CPU",
            "status": "ready",
            "strict": True,
            "dependencies": ["Python standard library", "Pydantic"],
            "reference_case": f"tests/test_labs.py · {self.key}",
            "max_samples": 1001,
            "sample": {
                "domain": "lab.graph",
                "nodes": [{"id": "n1", "model": self.key, "values": self.normalize({})}],
                "wires": [],
            },
            "conversions": {
                u: {b: fac for (a, b), fac in conversions.items() if a == u}
                for u in self.outputs.values()
            },
            "actions": ["run", "branch", "export", "compare", "sweep"],
            "tolerance": "Reference tests use relative 1e-6, absolute 1e-8 unless stated",
        }

    def normalize(self, values):
        if set(values) - set(self.inputs):
            raise ValueError(f"Unknown setting for {self.name}")
        params = {}
        for key, s in self.inputs.items():
            v = values.get(key, s["value"])
            if s["unit"] == "text":
                if (
                    not isinstance(v, str)
                    or len(v) > 2500
                    or (s["options"] and v not in s["options"])
                ):
                    raise ValueError(f"Check {key} for {self.name}")
            else:
                if type(v) not in (float, int) or not s["low"] <= v <= s["high"]:
                    raise ValueError(f"{key} must be between {s['low']} and {s['high']} {s['unit']}")
                if s["step"] == 1:
                    if int(v) != v:
                        raise ValueError(f"{key} must be a whole number")
                    v = int(v)
            params[key] = v
        return params

    def calculate(self, params, seed):
        args = self.normalize(params)
        values, rows, notes = self.solve(**args, seed=seed)
        if (
            len(values) != len(self.outputs)
            or len(rows) > 1001
            or any(not math.isfinite(v) for v in values if not isinstance(v, str))
        ):
            raise ValueError("Invalid model output")
        return dict(zip(self.outputs, values, strict=True)), rows, notes


def register(
    key, name, subject, question, inputs, outputs, formula, limits, reference, view="series"
):
    def decorator(fn):
        if key in models:
            raise RuntimeError(key)
        models[key] = Model(
            key, name, subject, question, inputs, outputs, formula, limits, reference, fn, view
        )
        return fn

    return decorator


def series(x, y, start, end, fn, n=60):
    return [{x: a, y: fn(a)} for j in range(n + 1) for a in [start + (end - start) * j / n]]
