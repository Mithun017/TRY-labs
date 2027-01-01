from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)


class Source(Strict):
    name: str = Field(max_length=100)
    text: str = Field(max_length=4096)
    method: str = Field(max_length=64)
    verified: bool = False


class Spec(Strict):
    schema_version: Literal["1.0"] = "1.0"
    question: str = Field(default="", max_length=2000)
    sources: list[Source] = Field(default_factory=list, max_length=10)
    seed: int = Field(default=42, ge=0, le=2147483647)


class Metric(Strict):
    name: str
    value: float | str
    unit: str
    method: str
    category: Literal["calculated", "simulated", "unavailable"] = "simulated"


class Observation(Strict):
    node: str
    model: str
    inputs: dict[str, float | str]
    outputs: dict[str, float | str]
    samples: list[dict[str, float | str]]
    notes: list[str]
    method: str
    reference: str
    assumptions: str


class Result(Strict):
    observations: list[Observation] = Field(default_factory=list)
    metrics: list[Metric]
    checks: list[str]
    rows: list[dict[str, float | str]] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class Plugin:
    actions = ("run", "replay", "compare")
    version = "1.0"

    def validate(self, raw):
        return self.model.model_validate(raw)

    def estimate_cost(self, s):
        return "One bounded calculation"

    def build_world(self, s):
        return s.model_copy(deep=True)

    def collect(self, result):
        return Result.model_validate(result)

    def validate_result(self, s, r):
        if not r.checks or not r.metrics:
            raise ValueError("Missing validation")

    def export(self, r):
        return r.model_dump(mode="json")

    def manifest(self):
        s = self.model()
        return {
            "id": s.engine,
            "domain": s.domain,
            "version": self.version,
            "schemas": ["1.0"],
            "actions": self.actions,
            "defaults": s.model_dump(),
            "inputs": self.model.model_json_schema(),
            "assumptions": self.assumptions,
            "fixture": self.fixture,
            "license": "Original Trylabs code, rights reserved",
            "metrics": self.metrics,
            "calibration": self.calibration,
            "estimate": self.estimate_cost(s),
        }
