import re
from typing import Annotated, Literal

from pydantic import Field, model_validator

from try_labs.contracts import Metric, Plugin, Result, Source, Spec, Strict

GB = Annotated[int, Field(ge=0, le=4096)]
Text = Annotated[str, Field(max_length=80)]


class Device(Strict):
    model: Text
    cpu: Text = "unknown"
    gpu: Text = "unknown"
    vram_gib: GB | None = None
    installed_gb: GB | None = None
    soldered_gb: GB | None = None
    slots: int | None = Field(None, ge=0, le=8)
    ddr: Text = "unknown"
    controller_gb: GB | None = None
    firmware_gb: GB | None = None
    module_gb: GB | None = None
    approved: Text = "unknown"
    source: Text = "Synthetic example"
    target_gb: GB | None = None


def devices():
    return [
        Device(
            model=name,
            cpu="Demo CPU",
            gpu="Demo GPU",
            vram_gib=4,
            installed_gb=16,
            soldered_gb=base,
            slots=slots,
            ddr="DDR5",
            controller_gb=64,
            firmware_gb=limit,
            module_gb=module,
            approved=layout,
        )
        for name, base, slots, limit, module, layout in [
            ("Atlas", 8, 1, 40, 32, "32"),
            ("Birch", 0, 2, 32, 16, "16+16"),
            ("Cedar", 0, 2, 64, 32, "8+32"),
            ("Delta", 0, 2, 64, None, "unknown"),
        ]
    ]


class Hardware(Spec):
    domain: Literal["hardware.memory"] = "hardware.memory"
    engine: Literal["memory.v1"] = "memory.v1"
    devices: list[Device] = Field(default_factory=devices, min_length=1, max_length=8)
    target_gb: int = Field(40, ge=1, le=4096)
    parameters_b: float = Field(7, gt=0, le=5000)
    bits: int = Field(4, ge=1, le=32)
    layers: int = Field(32, ge=1, le=512)
    kv_heads: int = Field(8, ge=1, le=256)
    head_dim: int = Field(128, ge=1, le=1024)
    context: int = Field(4096, ge=1, le=2000000)
    batch: int = Field(1, ge=1, le=128)
    os_gib: float = Field(4, ge=0, le=512)
    runtime_gib: float = Field(2, ge=0, le=512)

    @model_validator(mode="after")
    def unique(self):
        if len({d.model.casefold() for d in self.devices}) != len(self.devices):
            raise ValueError("Conflicting device records. Review each source before combining.")
        return self


COLUMNS = {
    "Model": "model",
    "Processor": "cpu",
    "Graphics": "gpu",
    "Video": "vram_gib",
    "Installed": "installed_gb",
    "Soldered": "soldered_gb",
    "Slots": "slots",
    "Type": "ddr",
    "Controller": "controller_gb",
    "Firmware": "firmware_gb",
    "Module": "module_gb",
    "Layout": "approved",
}


def extract(src):
    facts = {"source": src.name[:80]}
    for key, field in COLUMNS.items():
        found = re.findall(r"(?im)^\s*" + key + r"[:; \t]+([^\n]+)", src.text)
        if len(set(found)) > 1:
            raise ValueError("Conflicting " + key + " in " + src.name)
        if not found:
            continue
        val = found[0].strip()
        if field in ("model", "cpu", "gpu", "ddr", "approved"):
            facts[field] = val.replace(" ", "") if field == "approved" else val
        elif re.fullmatch(r"\d+\s*(?:GB|GiB)?", val, re.IGNORECASE):
            facts[field] = int(val.split()[0]) if " " in val else int(re.match(r"\d+", val)[0])
    if "model" not in facts:
        raise ValueError("Missing Model in " + src.name + ". Use labeled specification lines.")
    return Device(**facts)


def hardware(q):
    import csv

    sources = q.sources.copy()
    if not sources and re.search(r"(?im)^model[: ]", q.question):
        sources = [Source(name="Pasted text", method="typed", text=q.question)]
    machines = []
    for src in sources:
        if src.name.lower().endswith(".csv"):
            for row in csv.DictReader(src.text.splitlines()):
                machines.append(
                    extract(
                        Source(
                            name=src.name,
                            method="CSV",
                            text="\n".join(k + ": " + v for k, v in row.items() if k and v),
                        )
                    )
                )
        else:
            machines.append(extract(src))
    question = q.question.lower().replace("forty", "40").replace("gigabytes", "gb")
    if "pool" in question or ("total" in question and "each" not in question):
        raise ValueError("Specify a target in GB for each laptop. Pooling is unsupported.")
    targets = set(re.findall(r"\b(\d+)\s*gb\b", question.split("model:")[0]))
    if len(targets) > 1:
        raise ValueError("Choose one target in GB for each laptop")
    target = int(next(iter(targets), "40"))
    s = Hardware(question=q.question, sources=sources, devices=machines or devices())
    if "only" in question and "second" in question:
        if len(s.devices) < 2:
            raise ValueError("Provide a second device")
        for i, d in enumerate(s.devices):
            if i != 1 and not d.installed_gb:
                raise ValueError("Verify installed memory first")
            d.target_gb = target if i == 1 else d.installed_gb
    s.target_gb = target
    return Hardware.model_validate(s.model_dump())


def assess(d, target):
    for key in ("controller_gb", "firmware_gb"):
        cap = getattr(d, key)
        if cap is not None and target > cap:
            return "rejected", f"Exceeds {key} ({cap} GB)"
    if d.soldered_gb is None or d.slots is None:
        return "unresolved", "Verify slots and soldered memory"
    if target < d.soldered_gb:
        return "rejected", "Below fixed memory"
    if d.module_gb is not None and target > d.soldered_gb + d.slots * d.module_gb:
        return "rejected", "Insufficient slot capacity"
    if None in (d.controller_gb, d.firmware_gb, d.module_gb) or d.ddr.upper() not in (
        "DDR3",
        "DDR4",
        "DDR5",
    ):
        return "unresolved", "Verify memory type and all module limits"
    for option in d.approved.split("|"):
        if not re.fullmatch(r"\d{1,4}(\+\d{1,4}){0,7}", option):
            continue
        parts = list(map(int, option.split("+")))
        if sum(parts) + d.soldered_gb == target:
            if len(parts) <= d.slots and max(parts) <= d.module_gb and min(parts) > 0:
                return "feasible", f"{d.soldered_gb} fixed + {option} {d.ddr}"
            return "rejected", "Layout violates slots or module size"
    return "unresolved", "No explicit approved module combination"


class Memory(Plugin):
    model = Hardware
    fixture = "fixtures/devices.csv"
    calibration = "Synthetic rules only · FP16 K/V tensors"
    assumptions = (
        "GB is decimal. GiB is binary. Layout lists replaceable modules only.",
        "Check model, type, controller, firmware and explicit approved layout against device documentation.",
        "Dense weights and FP16 KV cache. No speed, pricing or thermal prediction.",
    )
    metrics = ("weight GiB", "KV GiB", "working GiB")

    def run(self, s):
        weights = s.parameters_b * 1e9 * s.bits / 8 / 2**30
        kv = 2 * s.layers * s.kv_heads * s.head_dim * s.context * s.batch * 2 / 2**30
        ram = weights + kv + s.runtime_gib
        rows = []
        for d in s.devices:
            t = d.target_gb if d.target_gb is not None else s.target_gb
            state, why = assess(d, t)
            rows.append(
                {
                    "model": d.model,
                    "current GB": d.installed_gb if d.installed_gb is not None else "?",
                    "target GB": t,
                    "status": state,
                    "reason": why,
                    "CPU margin GiB": round(t * 1e9 / 2**30 - s.os_gib - ram, 3)
                    if state == "feasible"
                    else "—",
                    "min offload GiB": round(max(0, ram - d.vram_gib), 3)
                    if d.vram_gib is not None
                    else "?",
                    "source": d.source,
                }
            )
        return Result(
            rows=rows,
            metrics=[
                Metric(name=n, value=x, unit="GiB", method=f, category="calculated")
                for n, x, f in [
                    ("Weights", weights, "parameters × bits / 8 / 2³⁰"),
                    (
                        "KV cache",
                        kv,
                        "2 × layers × KV heads × head width × context × batch × 2 bytes / 2³⁰",
                    ),
                    (
                        "Working set",
                        ram,
                        "Weights + FP16 cache + runtime. CPU margin also subtracts OS reserve.",
                    ),
                ]
            ],
            checks=["Checked module constraints for each record", "One decision per device"],
            notes=[
                f"Working set at {s.context * k} tokens · {weights + s.runtime_gib + k * kv:.3f} GiB"
                for k in (0.5, 1, 2)
            ],
        )

    def validate_result(self, s, r):
        super().validate_result(s, r)
        if len(r.rows) != len(s.devices):
            raise ValueError("device accounting")
