"""Conservative intent templates. Unknown commands never become code."""

import re

from try_labs.lab.catalog import models

aliases = {
    "circle": r"circle|rotate a vector",
    "elements": r"periodic table|atomic number",
    "fit": r"sensor calibration|linear regression|fit a line",
    "isobar": r"constant pressure|isobaric",
    "calculus": r"integrat|integral|derivative|calculus",
    "triangle": r"triangle|hypotenuse",
    "matrix": r"matrix|linear system|eigenvalue",
    "decay": r"exponential decay|differential equation|euler method",
    "balance": r"balance.*(?:equation|->|→)",
    "moles": r"molar mass|molecular mass|moles of water",
    "equilibrium": r"equilibrium",
    "heat": r"heat capacity|sensible heat",
    "ph": r"\bph\b",
    "kinetics": r"kinetics|reaction rate|first.order",
    "projectile": r"projectile|launch.*horizont|ballistic motion",
    "collision": r"colli(?:de|sion)",
    "pendulum": r"pendulum",
    "spring": r"spring",
    "optics": r"refraction|refract|ray optics",
    "field": r"electric field|point charge",
    "coins": r"coin|heads in",
    "diversity": r"biodiversity|shannon",
    "orbit": r"orbit",
    "sediment": r"sediment|deposition",
    "rain": r"rainfall|rain on|catchment|runoff",
    "map": r"map distance|planar|displacement",
    "dc": r"circuit|resistor|ohm|Ω|ω",
    "battery": r"battery|\bwh\b",
    "stress": r"stress|strain|axial bar",
    "drive": r"robot|wheel speed|differential drive",
    "search": r"binary search",
    "weights": r"inference memory|quantiz|billion parameters",
    "workload": r"workload power|duty cycle",
    "fluid": r"backlog|fluid queue|arrivals per second",
    "latency": r"propagation|network delay|network detour|link latency",
    "database": r"database|sqlite|indexed lookup|query plan",
    "delivery": r"vehicle|fleet|logistics",
    "business": r"break.even|fixed cost",
    "irrigation": r"hectare|irrigat",
    "building": r"wall heat|heat transfer|u.value",
    "sound": r"wavelength|acoustic|beats|sound wave",
    "vote": r"plurality|ranked|voting",
}
number = r"(-?(?:\d+(?:\.\d+)?|\.\d+))"


def match(text, raw):
    for key, m in models.items():
        if text in (m.question.lower().replace("²", "^2").replace("−", "-"), m.name.lower(), key):
            return key, {}
    selected = next((key for key, pattern in aliases.items() if re.search(pattern, text)), None)
    if not selected:
        selected = next(
            (
                k
                for k, m in models.items()
                if text.startswith(m.name.lower() + " ") or text.startswith(k + " ") and "=" in text
            ),
            None,
        )
    if not selected:
        return None, {}
    model = models[selected]
    values = {}
    if selected == "elements" and (
        m := re.search(
            r"(?:atomic number (?:of )?|element[ =:]+)([A-Za-z]{1,2})\b", raw, re.IGNORECASE
        )
    ):
        values["element"] = m[1].capitalize()
    if selected == "balance":
        eq = re.sub(r"^balance(?: the)?(?: equation)?[: ]*", "", raw.strip(), flags=re.IGNORECASE)
        if "->" in eq or "→" in eq:
            values["equation"] = eq
    if selected == "calculus":
        if m := re.search(r"x\^(\d+)", text):
            values["power"] = int(m[1])
        if m := re.search("from " + number + " to " + number, text):
            values.update(lower=float(m[1]), upper=float(m[2]))
    if selected == "coins":
        words = [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
        ]
        m = re.search(r"(\w+) heads? in (\w+)", text)
        if m:
            for key, raw_num in zip(["heads", "flips"], m.groups()):
                values[key] = words.index(raw_num) if raw_num in words else int(raw_num)
    if selected in ("triangle", "map") and (
        m := re.search(number + r"(?: km| m)? (?:by|and|x) " + number, text)
    ):
        values.update(zip(list(model.inputs)[:2], map(float, m.groups())))
    for key, field in model.inputs.items():
        if field["unit"] == "text":
            continue
        hits = re.findall(r"\b" + key + r"\s*(?:of|to|=|:|is)?\s*" + number, text)
        unit = field["unit"]
        if (
            unit
            and unit not in ("number", "ratio", "count")
            and sum(f["unit"] == unit for f in model.inputs.values()) == 1
        ):
            suffix = {
                "Ω": "(?:ohms?|ω)",
                "°": "(?:°|deg(?:rees?)?)",
                "m²": r"m\^?2",
                "mm²": r"mm\^?2",
                "s": "(?:s|seconds?)",
                "ha": "(?:ha|hectares?)",
            }.get(unit, re.escape(unit.lower()))
            hits += re.findall(number + r"\s*" + suffix + r"(?![\w/²^])", text)
        nums = set(map(float, hits))
        if len(nums) > 1:
            raise ValueError(f"Confirm one {key} value before building")
        if nums:
            values[key] = nums.pop()
    return selected, values
