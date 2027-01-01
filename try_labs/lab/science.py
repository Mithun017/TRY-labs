"""Bounded analytic and numeric lessons. No general expression interpreter."""

import math
import re
from fractions import Fraction

from try_labs.lab.catalog import choice, register, series
from try_labs.lab.catalog import field as f
from try_labs.lab.core import C, M, P, R, chemref, mathref, physref


@register(
    "calculus",
    "Power integral",
    M,
    "Integrate x² from 0 to 3",
    {
        "power": f(2, "degree", 1, 8, 1),
        "lower": f(0, "number", -100, 100),
        "upper": f(3, "number", -100, 100),
        "at": f(1, "number", -100, 100),
    },
    {"integral": "number", "area": "number", "derivative": "number", "intercept": "number"},
    "∫ xⁿ dx = xⁿ⁺¹ / (n+1) · slope = nxⁿ⁻¹",
    "Integer powers. Geometric area splits at zero.",
    "OpenStax Calculus 1 · integration",
)
def calculus(power, lower, upper, at, seed):
    def F(x):
        return x ** (power + 1) / (power + 1)

    signed = F(upper) - F(lower)
    area = abs(F(upper)) + abs(F(lower)) if lower * upper < 0 else abs(signed)
    slope = power * at ** (power - 1)
    b = at**power - slope * at
    rows = series("x", "function", lower, upper, lambda x: x**power)
    for row in rows:
        row["tangent"] = slope * row["x"] + b
    return [signed, area, slope, b], rows, [f"At {at:g}, tangent y = {slope:g}x + ({b:g})."]


@register(
    "triangle",
    "Right triangle",
    M,
    "Triangle with legs 3 and 4",
    {"base": f(3, "m", 0.01), "height": f(4, "m", 0.01), "rotation": f(0, "°", -360, 360)},
    {"hypotenuse": "m", "angle": "°", "radians": "rad", "area": "m²"},
    "c = √(a² + b²) · θ = atan2(b,a)",
    "Euclidean plane. Rotation about the origin preserves distance.",
    mathref,
    "path",
)
def triangle(base, height, rotation, seed):
    a = math.atan2(height, base)
    u = math.radians(rotation)
    return (
        [math.hypot(base, height), math.degrees(a), a, base * height / 2],
        [
            {"x m": x * math.cos(u) - y * math.sin(u), "y m": x * math.sin(u) + y * math.cos(u)}
            for x, y in [(0, 0), (base, 0), (base, height), (0, 0)]
        ],
        [],
    )


@register(
    "matrix",
    "Linear systems",
    M,
    "Solve a two by two linear system",
    {"a": f(2), "b": f(1), "c": f(1), "d": f(2), "u": f(5), "v": f(4)},
    {
        "determinant": "number",
        "x": "number",
        "y": "number",
        "system": "status",
        "eigenvalues": "status",
    },
    "ax+by=u, cx+dy=v · det = ad−bc",
    "Two equations. Decimal coefficients interpreted as exact fractions.",
    mathref,
)
def matrix(a, b, c, d, u, v, seed):
    a, b, c, d, u, v = [Fraction(str(x)) for x in (a, b, c, d, u, v)]
    det = a * d - b * c
    dx, dy = u * d - b * v, a * v - u * c
    state = (
        "Unique"
        if det
        else "Inconsistent"
        if dx or dy or (not any([a, b, c, d]) and (u or v))
        else "Underdetermined"
    )
    h = float(a + d) / 2
    root = complex(h * h - float(det)) ** 0.5
    return (
        [
            float(det),
            float(dx / det) if det else "—",
            float(dy / det) if det else "—",
            state,
            f"{h + root:.5g}, {h - root:.5g}",
        ],
        [
            {"a": float(a), "b": float(b), "rhs": float(u)},
            {"a": float(c), "b": float(d), "rhs": float(v)},
        ],
        [],
    )


@register(
    "decay",
    "Differential equation",
    M,
    "Compare exponential decay with Euler integration",
    {
        "initial": f(1, "number"),
        "rate": f(1, "1/s", 0, 5),
        "duration": f(1, "s", 0.01, 10),
        "steps": f(100, "steps", 1, 500, 1),
    },
    {"numerical": "number", "exact": "number", "error": "number"},
    "y′ = −ky · y(t) = y₀ exp(−kt)",
    "Forward Euler with a nonnegative update factor.",
    mathref,
)
def decay(initial, rate, duration, steps, seed):
    dt = duration / steps
    if rate * dt > 1:
        raise ValueError("Increase integration steps to keep k Δt ≤ 1")
    rows = [
        {
            "time s": i * dt,
            "Euler": initial * (1 - rate * dt) ** i,
            "exact": initial * math.exp(-rate * i * dt),
        }
        for i in range(steps + 1)
    ]
    a, b = rows[-1]["Euler"], rows[-1]["exact"]
    return [a, b, abs(a - b)], rows, []


@register(
    "balance",
    "Balance equations",
    C,
    "Balance H2 + O2 -> H2O",
    {"equation": choice("H2 + O2 -> H2O")},
    {"balanced": "status", "coefficients": "status"},
    "Atom matrix · Aν = 0",
    "Abstract atom counts only. Simple elements, integer subscripts and a unique positive ratio. No charges or parentheses.",
    chemref,
)
def balance(equation, seed):
    sides = equation.replace(" ", "").replace("→", "->").split("->")
    if len(sides) != 2:
        raise ValueError("Use -> between sides")
    left, right = [part.split("+") for part in sides]
    names = left + right
    if len(names) > 8:
        raise ValueError("Limit eight species")
    counts = []
    for name in names:
        if not re.fullmatch(r"(?:[A-Z][a-z]?[1-9]?\d?)+", name) or len(name) > 32:
            raise ValueError("Use simple molecular formulas")
        atoms = {}
        for k, v in re.findall(r"([A-Z][a-z]?)(\d*)", name):
            if k not in [
                "H",
                "He",
                "Li",
                "Be",
                "B",
                "C",
                "N",
                "O",
                "F",
                "Ne",
                "Na",
                "Mg",
                "Al",
                "Si",
                "P",
                "S",
                "Cl",
                "Ar",
                "K",
                "Ca",
                "Fe",
                "Cu",
                "Zn",
                "Ag",
                "Au",
            ] or v.startswith("0"):
                raise ValueError("Unsupported element or subscript")
            atoms[k] = atoms.get(k, 0) + int(v or 1)
        counts.append(atoms)
    keys = sorted(set().union(*counts))
    matrix = [
        [Fraction(x.get(k, 0) * (1 if i < len(left) else -1)) for i, x in enumerate(counts)]
        for k in keys
    ]
    rows = [r[:] for r in matrix]
    pivots = []
    for j in range(len(names)):
        i = len(pivots)
        p = next((h for h in range(i, len(rows)) if rows[h][j]), None)
        if p is None:
            continue
        rows[i], rows[p] = rows[p], rows[i]
        rows[i] = [x / rows[i][j] for x in rows[i]]
        for h in range(len(rows)):
            if h != i:
                rows[h] = [x - rows[h][j] * v for x, v in zip(rows[h], rows[i])]
        pivots.append(j)
    free = set(range(len(names))) - set(pivots)
    if len(free) != 1:
        raise ValueError("Need one independent balancing ratio")
    j = free.pop()
    coefs = [Fraction(1)] * len(names)
    for i, p in enumerate(pivots):
        coefs[p] = -rows[i][j]
    mult = math.lcm(*(v.denominator for v in coefs))
    coef = [int(v * mult) for v in coefs]
    if min(coef) < 1:
        raise ValueError("No strictly positive balance")
    out = []
    for key, row in zip(keys, matrix):
        l = sum(max(v, 0) * n for n, v in zip(coef, row))
        r = sum(max(-v, 0) * n for n, v in zip(coef, row))
        if l != r:
            raise ValueError("Atom count mismatch")
        out.append(
            {
                "element": key,
                "before left": int(sum(max(x, 0) for x in row)),
                "before right": int(sum(max(-x, 0) for x in row)),
                "left": int(l),
                "right": int(r),
            }
        )
    terms = [(str(v) if v != 1 else "") + x for x, v in zip(names, coef)]
    return (
        [
            " + ".join(terms[: len(left)]) + " → " + " + ".join(terms[len(left) :]),
            ", ".join(map(str, coef)),
        ],
        out,
        ["Simplest integer ratio. No prediction of reactivity."],
    )


@register(
    "moles",
    "Molecular mass",
    C,
    "Calculate moles of water",
    {"mass": f(18.015, "g", 0), "molecule": choice("H2O", "H2O", "CO2", "N2", "O2", "CH4")},
    {"moles": "mol", "molar_mass": "g/mol", "shape": "status"},
    "n = m / Σ(count × atomic weight)",
    "Schematic VSEPR geometry only. Rounded atomic weights.",
    "CIAAW abridged atomic weights · H, C, N, O",
)
def moles(mass, molecule, seed):
    data = {"H": (1, 1.008), "C": (6, 12.011), "N": (7, 14.007), "O": (8, 15.999)}
    rows = [
        {"atom": k, "atomic number": data[k][0], "count": int(n or 1), "g/mol": data[k][1]}
        for k, n in re.findall(r"([HCNO])(\d*)", molecule)
    ]
    total = sum(r["count"] * r["g/mol"] for r in rows)
    return (
        [mass / total, total, {"H2O": "Bent", "CH4": "Tetrahedral"}.get(molecule, "Linear")],
        rows,
        [],
    )


@register(
    "equilibrium",
    "Reversible equilibrium",
    C,
    "Explore a reversible equilibrium",
    {"total": f(1, "mol/L", 0, 50), "ratio": f(3, "ratio", 0, 10000)},
    {"product": "mol/L", "reactant": "mol/L"},
    "A ⇌ B · K = [B]/[A]",
    "Ideal concentration ratio, 1 to 1 interconversion.",
    chemref,
)
def equilibrium(total, ratio, seed):
    a = total / (1 + ratio)
    return [total - a, a], [], ["Total concentration is conserved."]


@register(
    "heat",
    "Sensible heat",
    C,
    "Heat a sample at constant heat capacity",
    {"mass": f(1, "kg", 0.001), "capacity": f(4200, "J/(kg K)", 0.01), "difference": f(10, "ΔK")},
    {"energy": "J"},
    "Q = mcΔT",
    "No phase change, losses or work.",
    chemref,
)
def heat(mass, capacity, difference, seed):
    return (
        [mass * capacity * difference],
        series("ΔK", "energy J", 0, difference, lambda t: mass * capacity * t),
        [],
    )


@register(
    "ph",
    "Ideal pH",
    C,
    "Find pH from hydrogen ion activity",
    {"activity": f(0.001, "activity", 1e-14, 1, 0.0001)},
    {"pH": "pH"},
    "pH = −log₁₀ aH⁺",
    "Positive dimensionless activity, illustrative dilute regime.",
    chemref,
)
def ph(activity, seed):
    return [-math.log10(activity)], [], []


@register(
    "kinetics",
    "First-order kinetics",
    C,
    "Plot first order reaction decay",
    {"initial": f(1, "mol/L", 0, 50), "rate": f(0.1, "1/s", 0.0001, 5), "time": f(10, "s", 0, 1000)},
    {"remaining": "mol/L", "half_life": "s"},
    "C = C₀ exp(−kt)",
    "Abstract first-order disappearance, fixed rate constant.",
    chemref,
)
def kinetics(initial, rate, time, seed):
    rows = series("time s", "mol/L", 0, time, lambda t: initial * math.exp(-rate * t))
    return [rows[-1]["mol/L"], math.log(2) / rate], rows, []


@register(
    "isobar",
    "Fixed pressure gas",
    C,
    "Expand an ideal gas at constant pressure",
    {
        "moles": f(1, "mol", 0.001, 500),
        "temperature": f(300, "K", 0.01, 5000),
        "pressure": f(100, "kPa", 0.01, 100000),
    },
    {"volume": "L"},
    "V = nRT / P",
    "Ideal gas, absolute pressure held constant.",
    chemref,
)
def isobar(moles, temperature, pressure, seed):
    return (
        [moles * R * temperature / pressure],
        series(
            "temperature K",
            "volume L",
            temperature / 2,
            temperature,
            lambda t: moles * R * t / pressure,
        ),
        [],
    )


@register(
    "projectile",
    "Projectile motion",
    P,
    "Launch a projectile horizontally",
    {
        "speed": f(10, "m/s", 0, 1000),
        "angle": f(0, "°", -90, 90),
        "height": f(20, "m", 0.01, 10000),
        "gravity": f(9.81, "m/s²", 0.01, 100, 0.01),
        "time": f(1, "s", 0, 200),
    },
    {"drop": "m", "distance": "m", "flight": "s", "velocity": "m/s"},
    "x = vₓt · y = h + vᵧt − gt²/2",
    "Vacuum, flat ground. Sampling stops at impact.",
    physref,
    "path",
)
def projectile(speed, angle, height, gravity, time, seed):
    vx, vy = speed * math.cos(math.radians(angle)), speed * math.sin(math.radians(angle))
    end = (vy + math.sqrt(vy**2 + 2 * gravity * height)) / gravity
    t = min(time, end)
    rows = [
        {
            "x m": vx * u,
            "height m": max(0, height + vy * u - gravity * u * u / 2),
            "time s": u,
            "vy m/s": vy - gravity * u,
        }
        for j in range(101)
        for u in [end * j / 100]
    ]
    return (
        [gravity * t * t / 2 - vy * t, vx * t, end, vy - gravity * t],
        rows,
        [f"Evaluated at {t:g} s, capped at impact."],
    )


@register(
    "collision",
    "Linear collision",
    P,
    "Collide two masses",
    {
        "m1": f(1, "kg", 0.01),
        "m2": f(1, "kg", 0.01),
        "u1": f(2, "m/s"),
        "u2": f(0, "m/s"),
        "restitution": f(1, "ratio", 0, 1),
    },
    {"v1": "m/s", "v2": "m/s", "momentum": "kg m/s", "loss": "J"},
    "m₁u₁ + m₂u₂ = m₁v₁ + m₂v₂",
    "One-dimensional isolated impact, first body approaching from the left.",
    physref,
)
def collision(m1, m2, u1, u2, restitution, seed):
    if u1 < u2:
        raise ValueError("Bodies must approach")
    p = m1 * u1 + m2 * u2
    a = (p - m2 * restitution * (u1 - u2)) / (m1 + m2)
    b = a + restitution * (u1 - u2)
    if abs(p - m1 * a - m2 * b) > 1e-9 * max(1, abs(m1 * u1) + abs(m2 * u2)):
        raise ValueError("Momentum mismatch")
    return (
        [a, b, p, m1 * m2 / (m1 + m2) * (1 - restitution**2) * (u1 - u2) ** 2 / 2],
        [{"state": "Before", "v1": u1, "v2": u2}, {"state": "After", "v1": a, "v2": b}],
        ["Momentum conserved."],
    )


def oscillation(w, a, unit):
    t = math.tau / w
    return (
        [t, w / math.tau],
        [
            {"time s": x, unit: a * math.cos(w * x), "rate per s": -w * a * math.sin(w * x)}
            for j in range(121)
            for x in [t * j / 60]
        ],
        [],
    )


@register(
    "pendulum",
    "Simple pendulum",
    P,
    "Swing a pendulum",
    {
        "length": f(1, "m", 0.001),
        "gravity": f(9.81, "m/s²", 0.001, 100, 0.01),
        "angle": f(5, "°", 0, 10),
    },
    {"period": "s", "frequency": "Hz"},
    "T = 2π√(L/g)",
    "Small angles up to 10 degrees. No damping.",
    physref,
)
def pendulum(length, gravity, angle, seed):
    return oscillation(math.sqrt(gravity / length), angle, "angle °")


@register(
    "spring",
    "Mass and spring",
    P,
    "Oscillate a mass on a spring",
    {"mass": f(1, "kg", 0.001), "stiffness": f(4, "N/m", 0.001), "amplitude": f(0.5, "m", 0)},
    {"period": "s", "frequency": "Hz", "energy": "J"},
    "ω = √(k/m) · E = kA²/2",
    "Linear horizontal spring without damping.",
    physref,
)
def spring(mass, stiffness, amplitude, seed):
    v, r, n = oscillation(math.sqrt(stiffness / mass), amplitude, "position m")
    return [*v, stiffness * amplitude**2 / 2], r, n


@register(
    "optics",
    "Ray refraction",
    P,
    "Refract a ray at normal incidence",
    {"n1": f(1, "ratio", 1, 5), "n2": f(1.5, "ratio", 1, 5), "angle": f(0, "°", 0, 90)},
    {"angle": "°", "state": "status"},
    "n₁ sin θ₁ = n₂ sin θ₂",
    "Angles measured from the normal. Ideal planar interface.",
    "OpenStax University Physics III · refraction",
    "path",
)
def optics(n1, n2, angle, seed):
    a = math.radians(angle)
    v = n1 * math.sin(a) / n2
    b = math.asin(v) if v <= 1 else a
    return (
        [math.degrees(b) if v <= 1 else "—", "Refraction" if v <= 1 else "Total internal reflection"],
        [
            {"x": -math.sin(a), "y": math.cos(a)},
            {"x": 0, "y": 0},
            {"x": math.sin(b), "y": math.cos(b) * (1 if v > 1 else -1)},
        ],
        ["Schematic unit-length rays."],
    )


@register(
    "field",
    "Electric field",
    P,
    "Measure the field of a point charge",
    {"charge": f(1, "nC", -100, 100), "radius": f(1, "m", 0.001)},
    {"field": "N/C"},
    "Eᵣ = kq/r²",
    "Isolated point charge in vacuum. Signed radial component.",
    "OpenStax University Physics II · Coulomb law",
)
def field(charge, radius, seed):
    return (
        [8.98755 * charge / radius**2],
        series("distance m", "N/C", radius / 2, radius * 2, lambda x: 8.98755 * charge / x**2),
        [],
    )


# Z and symbols from https://www.ciaaw.org/atomic-weights.htm (2024 table).
symbols = [
    "H",
    "He",
    "Li",
    "Be",
    "B",
    "C",
    "N",
    "O",
    "F",
    "Ne",
    "Na",
    "Mg",
    "Al",
    "Si",
    "P",
    "S",
    "Cl",
    "Ar",
    "K",
    "Ca",
    "Sc",
    "Ti",
    "V",
    "Cr",
    "Mn",
    "Fe",
    "Co",
    "Ni",
    "Cu",
    "Zn",
    "Ga",
    "Ge",
    "As",
    "Se",
    "Br",
    "Kr",
    "Rb",
    "Sr",
    "Y",
    "Zr",
    "Nb",
    "Mo",
    "Tc",
    "Ru",
    "Rh",
    "Pd",
    "Ag",
    "Cd",
    "In",
    "Sn",
    "Sb",
    "Te",
    "I",
    "Xe",
    "Cs",
    "Ba",
    "La",
    "Ce",
    "Pr",
    "Nd",
    "Pm",
    "Sm",
    "Eu",
    "Gd",
    "Tb",
    "Dy",
    "Ho",
    "Er",
    "Tm",
    "Yb",
    "Lu",
    "Hf",
    "Ta",
    "W",
    "Re",
    "Os",
    "Ir",
    "Pt",
    "Au",
    "Hg",
    "Tl",
    "Pb",
    "Bi",
    "Po",
    "At",
    "Rn",
    "Fr",
    "Ra",
    "Ac",
    "Th",
    "Pa",
    "U",
    "Np",
    "Pu",
    "Am",
    "Cm",
    "Bk",
    "Cf",
    "Es",
    "Fm",
    "Md",
    "No",
    "Lr",
    "Rf",
    "Db",
    "Sg",
    "Bh",
    "Hs",
    "Mt",
    "Ds",
    "Rg",
    "Cn",
    "Nh",
    "Fl",
    "Mc",
    "Lv",
    "Ts",
    "Og",
]


@register(
    "elements",
    "Periodic table",
    C,
    "Explore the periodic table",
    {"element": choice("O", *symbols)},
    {"atomic_number": "count", "electrons": "count", "period": "period"},
    "Z = proton count = electron count for a neutral atom",
    "Neutral atoms only. Symbols and atomic numbers, no inferred masses or isotope claims.",
    "CIAAW 2024 · https://www.ciaaw.org/atomic-weights.htm",
)
def elements(element, seed):
    z = symbols.index(element) + 1
    period = next(i + 1 for i, last in enumerate([2, 10, 18, 36, 54, 86, 118]) if z <= last)
    return (
        [z, z, period],
        [{"element": element, "Z": z, "period": period}],
        ["Select another element to compare neutral atoms."],
    )


@register(
    "circle",
    "Circle and vector",
    M,
    "Rotate a vector on a circle",
    {"radius": f(2, "m", 0.001), "angle": f(90, "°", -360, 360)},
    {"x": "m", "y": "m", "area": "m²", "arc": "m", "radians": "rad"},
    "v = r(cos θ, sin θ) · A = πr² · s = r|θ|",
    "Plane geometry. Positive angles turn counterclockwise from the positive x-axis. Arc length uses radians.",
    "OpenStax Algebra and Trigonometry 2e · unit circle",
    "path",
)
def circle(radius, angle, seed):
    theta = math.radians(angle)
    rows = [
        {"x m": radius * math.cos(t), "y m": radius * math.sin(t), "angle rad": t}
        for j in range(101)
        for t in [theta * j / 100]
    ]
    return (
        [rows[-1]["x m"], rows[-1]["y m"], math.pi * radius**2, radius * abs(theta), theta],
        rows,
        [],
    )
