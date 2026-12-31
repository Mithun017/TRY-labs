import math
from typing import Literal

from pydantic import Field, model_validator

from try_labs.contracts import Metric, Plugin, Result, Spec, Strict


class Forces(Strict):
    gravity_m_s2: float = Field(9.81, ge=0, le=100)
    angle_deg: float = Field(30, ge=0, le=90)
    mu_static: float = Field(0.35, ge=0, le=3)
    mu_kinetic: float = Field(0.25, ge=0, le=3)

    @model_validator(mode="after")
    def coefficients(self):
        if self.mu_static < self.mu_kinetic:
            raise ValueError("Static friction must be at least kinetic friction")
        return self


class Change(Strict):
    at_s: float = Field(ge=0)
    forces: Forces


class Incline(Spec):
    domain: Literal["physics.incline"] = "physics.incline"
    engine: Literal["incline.v1"] = "incline.v1"
    baseline: Forces = Field(default_factory=Forces)
    masses_kg: list[float] = Field(
        default_factory=lambda: [1.0, 2.0, 4.0], min_length=1, max_length=6
    )
    initial_speed_m_s: float = Field(0, ge=0, le=100)
    length_m: float = Field(100, gt=0, le=10000)
    duration_s: float = Field(4, ge=0.1, le=30)
    step_s: float = Field(0.01, ge=0.005, le=0.1)
    interventions: list[Change] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def ticks(self):
        if any(not 0 < m <= 10000 for m in self.masses_kg):
            raise ValueError("Mass must be in (0,10000] kg")
        prev = 0
        for t in [c.at_s for c in self.interventions] + [self.duration_s]:
            if (
                t < prev
                or abs(t / self.step_s - round(t / self.step_s)) > 1e-8
                or t / self.step_s > 3000
            ):
                raise ValueError("Choose ordered whole ticks and at most 3000 steps")
            prev = t
        return self


def acceleration(f, v):
    a = math.radians(f.angle_deg)
    down = f.gravity_m_s2 * math.sin(a)
    normal = f.gravity_m_s2 * math.cos(a)
    if v == 0 and down <= f.mu_static * normal + 1e-14:
        return 0.0
    return down - f.mu_kinetic * normal


class Physics(Plugin):
    model = Incline
    actions = Plugin.actions + ("fork",)
    assumptions = (
        "Independent rigid blocks, identical surfaces",
        "No drag or rotation. Hard stop at ramp end.",
        "Mass cancels. All lanes share one trace.",
    )
    calibration = "OpenStax University Physics I, 6.2"
    fixture = "tests/test_physics.py"
    metrics = ("position_m", "speed_m_s", "acceleration_m_s2")

    def estimate_cost(self, s):
        return f"{round(s.duration_s / s.step_s) + 1} samples, deterministic replay"

    def run(self, s):
        f = s.baseline
        dt = s.step_s
        events = {round(e.at_s / dt): e.forces for e in s.interventions}
        x, v = 0.0, s.initial_speed_m_s
        rows = []
        for i in range(round(s.duration_s / dt) + 1):
            f = events.get(i, f)
            a = acceleration(f, v) if x < s.length_m else 0.0
            rows.append(
                {
                    "t": round(i * dt, 10),
                    "position_m": x,
                    "speed_m_s": v,
                    "acceleration_m_s2": a,
                    "angle_deg": f.angle_deg,
                }
            )
            h = min(dt, -v / a) if a < 0 else dt
            x = min(s.length_m, x + v * h + a * h * h / 2)
            v = 0.0 if x >= s.length_m or h < dt else max(0.0, v + a * h)
        methods = [
            "x + v Δt + a Δt² / 2, capped at ramp end",
            "v + a Δt, clamped at rest",
            "g (sin θ − μk cos θ) while sliding, static threshold at rest",
        ]
        return Result(
            rows=rows,
            metrics=[
                Metric(name=k, value=rows[-1][k], unit=u, method=m)
                for k, u, m in zip(self.metrics, ["m", "m/s", "m/s²"], methods)
            ],
            checks=["Monotone travel within ramp", "Nonnegative speed", "Complete sample count"],
        )

    def validate_result(self, s, r):
        super().validate_result(s, r)
        last = 0
        if len(r.rows) != round(s.duration_s / s.step_s) + 1:
            raise ValueError("sample count")
        for row in r.rows:
            if not last <= row["position_m"] <= s.length_m or row["speed_m_s"] < 0:
                raise ValueError("motion bounds")
            last = row["position_m"]
