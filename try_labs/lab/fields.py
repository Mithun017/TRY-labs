"""Finite classroom scenarios. Physical input ranges are teaching limits."""

import math
from random import Random

from try_labs.lab.catalog import choice, register, series
from try_labs.lab.catalog import field as f

budget = "Trylabs synthetic budget · dimensional identity"
mechanics = "OpenStax University Physics I"


def path(x, y, fn, n=100):
    return [{x: a, y: b} for j in range(n + 1) for a, b in [fn(j / n)]]


@register(
    "coins",
    "Coin probability",
    "Probability and statistics",
    "Exactly two heads in three flips",
    {
        "flips": f(3, "flips", 1, 30, 1),
        "heads": f(2, "heads", 0, 30, 1),
        "probability": f(0.5, "ratio", 0, 1, 0.01),
        "trials": f(1000, "trials", 1, 10000, 1),
    },
    {"probability": "ratio", "observed": "ratio", "hits": "count"},
    "C(n,k) pᵏ (1−p)ⁿ⁻ᵏ",
    "Independent Bernoulli trials. Frequencies vary by seed.",
    "Binomial theorem · Python random.Random",
)
def coins(flips, heads, probability, trials, seed):
    if heads > flips:
        raise ValueError("Heads cannot exceed flips")
    p = math.comb(flips, heads) * probability**heads * (1 - probability) ** (flips - heads)
    rng = Random(seed)
    hits = 0
    rows = []
    for k in range(1, trials + 1):
        hits += sum(rng.random() < probability for _ in range(flips)) == heads
        if k % max(1, trials // 80) == 0 or k == trials:
            rows.append({"trials": k, "frequency": hits / k, "analytic": p})
    return [p, hits / trials, hits], rows, [f"Seed {seed} · {trials} trials"]


@register(
    "diversity",
    "Biodiversity index",
    "Biology and ecology",
    "Compare four equally common categories",
    {"counts": choice("10,10,10,10")},
    {"entropy": "nats", "categories": "count"},
    "H = −Σ pᵢ ln pᵢ",
    "Observational counts only, anonymous categories. Zero counts contribute zero.",
    "Shannon entropy · natural log",
)
def diversity(counts, seed):
    data = [int(t) for t in counts.split(",")]
    if not 1 <= len(data) <= 60 or min(data) < 0 or max(data) > 1e8 or not sum(data):
        raise ValueError("Use 1–60 nonnegative counts with positive total")
    rows = [
        {"category": i + 1, "proportion": p, "contribution": -p * math.log(p) if p else 0}
        for i, v in enumerate(data)
        for p in [v / sum(data)]
    ]
    return [sum(r["contribution"] for r in rows), sum(x > 0 for x in data)], rows, []


@register(
    "orbit",
    "Circular orbit",
    "Astronomy",
    "Compare orbital periods by radius",
    {"radius": f(7000, "km", 1, 1e10), "mu": f(398600.44, "km³/s²", 0.01, 1e15)},
    {"period": "s", "speed": "km/s"},
    "T = 2π√(r³/μ)",
    "Fixed primary, negligible satellite, circular orbit. Radius from centre.",
    mechanics,
    "path",
)
def orbit(radius, mu, seed):
    t = math.tau * math.sqrt(radius**3 / mu)
    rows = path(
        "x km", "y km", lambda z: (radius * math.cos(z * math.tau), radius * math.sin(z * math.tau))
    )
    for j, row in enumerate(rows):
        row["time s"] = j * t / 100
    return [t, math.sqrt(mu / radius)], rows, ["One period, 100 equal time intervals."]


@register(
    "sediment",
    "Sediment layers",
    "Earth science and geology",
    "Deposit sediment for 500 years",
    {
        "rate": f(2, "mm/year", 0),
        "years": f(500, "years", 1, 10000, 1),
        "switch": f(50, "%", 0, 100),
        "later": f(2, "mm/year", 0),
    },
    {"depth": "m"},
    "depth = Σ(rate × years) / 1000",
    "Two constant rates, no erosion, no compaction.",
    budget,
)
def sediment(rate, years, switch, later, seed):
    t = years * switch / 100
    rows = series(
        "year", "depth m", 0, years, lambda y: (min(y, t) * rate + max(0, y - t) * later) / 1000, 100
    )
    return [rows[-1]["depth m"]], rows, []


@register(
    "rain",
    "Water balance",
    "Climate and environment",
    "Rainfall on a catchment",
    {
        "rain": f(10, "mm", 0, 5000),
        "area": f(100, "m²", 0.01, 1e9),
        "runoff": f(0.6, "ratio", 0, 1, 0.01),
    },
    {"volume": "m³", "runoff": "m³", "losses": "m³"},
    "V = rain × area / 1000",
    "Uniform rain, fixed runoff fraction. No flood predictions.",
    budget,
)
def rain(rain, area, runoff, seed):
    v = rain * area / 1000
    return (
        [v, v * runoff, v * (1 - runoff)],
        series("rain mm", "runoff m³", 0, rain, lambda a: a * area * runoff / 1000),
        [],
    )


@register(
    "map",
    "Planar distance",
    "Geography and mapping",
    "Map a 3 by 4 km displacement",
    {"east": f(3, "km", -100, 100), "north": f(4, "km", -100, 100), "rise": f(0, "m", -5000, 5000)},
    {"distance": "km", "slope_length": "km", "grid_route": "km"},
    "d = √(east² + north²)",
    "Synthetic local tangent plane. Straight slope ignores terrain variation.",
    "Trylabs CC0 local grid, kilometres",
    "path",
)
def mapping(east, north, rise, seed):
    d = math.hypot(east, north)
    return (
        [d, math.hypot(d, rise / 1000), abs(east) + abs(north)],
        path("east km", "north km", lambda t: (east * t, north * t), 10),
        ["Grid travel follows east then north."],
    )


@register(
    "dc",
    "DC circuit",
    "Electrical and electronics",
    "Apply 12 V across 6 ohms",
    {
        "voltage": f(12, "V", 0, 1000),
        "resistance": f(6, "Ω", 0),
        "second": f(6, "Ω", 0.001),
        "mode": choice("Single", "Single", "Series", "Parallel", "Open"),
    },
    {"current": "A", "power": "W", "equivalent": "Ω"},
    "I = V/R · P = VI",
    "Ideal DC resistors and voltage source. No hardware guidance.",
    "OpenStax Physics · Ohm’s law",
    "circuit",
)
def dc(voltage, resistance, second, mode, seed):
    if mode == "Open":
        return [0, 0, "Open"], [], ["No conducting path."]
    r = resistance
    if mode == "Series":
        r += second
    if mode == "Parallel":
        r = r * second / (r + second)
    if not r:
        return ["Undefined", "Undefined", 0], [], ["Ideal short · no finite current inferred."]
    return [voltage / r, voltage**2 / r, r], series("V", "A", 0, voltage, lambda v: v / r), []


@register(
    "battery",
    "Battery runtime",
    "Energy and batteries",
    "How long will 60 Wh last at 15 W?",
    {
        "energy": f(60, "Wh", 0.01),
        "power": f(15, "W", 0.0001),
        "efficiency": f(1, "ratio", 0.001, 1, 0.01),
        "additional": f(0, "W", 0),
        "duty": f(0.5, "ratio", 0, 1, 0.01),
    },
    {"runtime": "h", "average": "W"},
    "t = Wh × efficiency / average power",
    "Constant base demand plus intermittent load, no battery health inference.",
    budget,
)
def battery(energy, power, efficiency, additional, duty, seed):
    demand = power + duty * additional
    t = energy * efficiency / demand
    return (
        [t, demand],
        series("time h", "remaining Wh", 0, t, lambda h: max(0, energy - h * demand / efficiency)),
        [],
    )


@register(
    "stress",
    "Axial stress",
    "Mechanical and materials engineering",
    "Load a bar with 100 N",
    {
        "force": f(100, "N"),
        "area": f(100, "mm²", 0.001),
        "modulus": f(200000, "MPa", 0.01),
        "limit": f(250, "MPa", 0.01),
    },
    {"stress": "MPa", "strain": "ratio"},
    "σ = F/A · ε = σ/E",
    "Uniform uniaxial loading. No design or failure prediction.",
    mechanics,
)
def stress(force, area, modulus, limit, seed):
    s = force / area
    return (
        [s, s / modulus if abs(s) <= limit else "Outside range"],
        series("force N", "stress MPa", 0, force, lambda v: v / area),
        [
            "Elastic strain withheld above limit."
            if abs(s) > limit
            else "Within supplied elastic range."
        ],
    )


@register(
    "drive",
    "Differential drive",
    "Robotics and controls",
    "Drive at equal wheel speeds for four seconds",
    {
        "left": f(0.5, "m/s", -10, 10, 0.05),
        "right": f(0.5, "m/s", -10, 10, 0.05),
        "track": f(0.4, "m", 0.1, 10),
        "duration": f(4, "s", 0, 100),
        "target_x": f(2, "m"),
        "target_y": f(0, "m"),
    },
    {"x": "m", "y": "m", "error": "m"},
    "v = (L+R)/2 · ω = (R−L)/track",
    "Constant wheel speeds, no slip, initial heading east.",
    "Planar rigid-body kinematics",
    "path",
)
def drive(left, right, track, duration, target_x, target_y, seed):
    w = (right - left) / track
    v = (right + left) / 2
    if abs(w * duration) > 40:
        raise ValueError("Choose a shorter path to resolve its turns")
    rows = path(
        "x m",
        "y m",
        lambda z: (
            (v * math.sin(w * duration * z) / w, v * 2 * math.sin(w * duration * z / 2) ** 2 / w)
            if w
            else (v * duration * z, 0)
        ),
    )
    for i, row in enumerate(rows):
        row["time s"] = i * duration / 100
    x, y = rows[-1]["x m"], rows[-1]["y m"]
    return [x, y, math.hypot(target_x - x, target_y - y)], rows, []


@register(
    "delivery",
    "Fleet capacity",
    "Logistics and operations research",
    "Can two vehicles carry eleven units?",
    {
        "vehicles": f(2, "vehicles", 1, 100, 1),
        "capacity": f(5, "units", 1, 1000, 1),
        "demand": f(11, "units", 0, 100000, 1),
    },
    {"state": "status", "shortfall": "units", "required": "vehicles"},
    "capacity = vehicles × load limit",
    "One trip each, identical vehicles, divisible unit orders.",
    budget,
)
def delivery(vehicles, capacity, demand, seed):
    gap = max(0, demand - vehicles * capacity)
    return (
        ["Infeasible" if gap else "Feasible", gap, math.ceil(demand / capacity)],
        [
            {"vehicle": i + 1, "assigned": max(0, min(capacity, demand - i * capacity))}
            for i in range(vehicles)
        ],
        [f"Capacity {vehicles * capacity}, demand {demand}."],
    )


@register(
    "business",
    "Break-even",
    "Economics and business",
    "Find break-even at 50 per item",
    {
        "fixed": f(10000, "currency", 0),
        "margin": f(50, "currency/item"),
        "sold": f(100, "items", 0, 100000, 1),
    },
    {"break_even": "items", "profit": "currency"},
    "profit = margin × sold − fixed cost",
    "Illustrative linear contribution model. Constant margin.",
    budget,
)
def business(fixed, margin, sold, seed):
    b = math.ceil(fixed / margin) if margin > 0 else "No positive margin" if fixed else 0
    return (
        [b, sold * margin - fixed],
        series(
            "items",
            "profit",
            0,
            max(sold, b * 2 if isinstance(b, int) else 100),
            lambda q: q * margin - fixed,
        ),
        [],
    )


@register(
    "irrigation",
    "Water budget",
    "Agriculture and resource planning",
    "Apply 5 mm to one hectare",
    {"depth": f(5, "mm", 0), "land": f(1, "ha", 0), "budget": f(80, "m³", 0)},
    {"volume": "m³", "balance": "m³"},
    "V = depth in mm × hectares × 10",
    "Uniform application without loss. No yield prediction.",
    budget,
)
def irrigation(depth, land, budget, seed):
    v = depth * land * 10
    return [v, budget - v], series("hectares", "volume m³", 0, land, lambda x: x * depth * 10), []


@register(
    "building",
    "Wall heat transfer",
    "Architecture and building science",
    "Calculate steady heat transfer",
    {"area": f(10, "m²", 0.01), "u": f(2, "W/(m² K)", 0, 100), "difference": f(15, "ΔK", -150, 150)},
    {"power": "W"},
    "Q̇ = UAΔT",
    "Single homogeneous surface, steady conditions, no air leakage.",
    budget,
)
def building(area, u, difference, seed):
    return [area * u * difference], series("ΔK", "power W", 0, difference, lambda x: area * u * x), []


@register(
    "sound",
    "Waves and beats",
    "Acoustics and sound",
    "Find the wavelength of a 170 Hz wave",
    {
        "speed": f(340, "m/s", 0.01, 5000),
        "frequency": f(170, "Hz", 0.001, 20000),
        "second": f(175, "Hz", 0.001, 20000),
        "wave": choice("Sine", "Sine", "Triangle"),
    },
    {"wavelength": "m", "beats": "Hz"},
    "λ = v / f · beat frequency = |f₂ − f₁|",
    "Silent, normalized, linear superposition. Beat rate refers to fundamentals.",
    mechanics,
)
def sound(speed, frequency, second, wave, seed):
    def sample(t):
        a = math.sin(math.tau * t)
        return a if wave == "Sine" else 2 * math.asin(a) / math.pi

    return (
        [speed / frequency, abs(second - frequency)],
        series(
            "time s",
            "combined amplitude",
            0,
            5 / max(frequency, second),
            lambda t: sample(frequency * t) + sample(second * t),
            240,
        ),
        [],
    )


@register(
    "vote",
    "Ranked voting",
    "Social science and decision models",
    "Compare plurality with ranked choice",
    {
        "abc": f(4, "votes", 0, 10000, 1),
        "bca": f(3, "votes", 0, 10000, 1),
        "cba": f(2, "votes", 0, 10000, 1),
    },
    {"plurality": "status", "ranked": "status"},
    "Eliminate the least popular option and transfer ballots",
    "Anonymous synthetic preferences ABC, BCA and CBA. Earlier letter wins ties. No population inference.",
    "Trylabs synthetic three-option tally",
)
def vote(abc, bca, cba, seed):
    ballots = {"ABC": abc, "BCA": bca, "CBA": cba}
    if not sum(ballots.values()):
        raise ValueError("At least one vote is required")
    first = {k[0]: v for k, v in ballots.items()}
    order = sorted(first, key=lambda k: (-first[k], k))
    last = order[-1]
    second = {k: first[k] for k in order[:2]}
    for k, n in ballots.items():
        if k[0] == last:
            second[k[1]] += n
    return (
        [order[0], min(second, key=lambda k: (-second[k], k))],
        [
            {"candidate": k, "first": v, "final": second.get(k, "Eliminated")}
            for k, v in first.items()
        ],
        [f"{last} eliminated. Ballots transferred by second preference."],
    )
