import math

from try_labs.lab.catalog import choice, register, series
from try_labs.lab.catalog import field as f

M, C, P = "Mathematics", "Chemistry", "Physics"
mathref = "OpenStax Algebra and Trigonometry 2e · polynomial functions"
chemref = "OpenStax Chemistry 2e · solutions and ideal gases"
physref = "OpenStax University Physics · mechanics"
R = 8.314462618


@register(
    "quadratic",
    "Quadratic roots",
    M,
    "Solve x² − 5x + 6 = 0",
    {"a": f(1), "b": f(-5), "c": f(6), "excluded": choice("none")},
    {"first": "number", "second": "number", "discriminant": "number"},
    "x = (−b ± √(b² − 4ac)) / 2a",
    "Real roots of a quadratic. Exclude any zero of the original linear denominator.",
    mathref,
)
def quadratic(a, b, c, excluded, seed):
    if not a:
        raise ValueError("Quadratic coefficient a cannot be zero")
    d = b * b - 4 * a * c
    reject = None if excluded == "none" else float(excluded)
    if reject is not None and not math.isfinite(reject):
        raise ValueError("Invalid exclusion")
    if d < 0:
        roots = ["No real roots"] * 2
    else:
        q = -0.5 * (b + math.copysign(math.sqrt(d), b))
        roots = sorted([q / a, c / q if q else 0])
        roots = [
            "Excluded denominator zero"
            if reject is not None and math.isclose(v, reject, abs_tol=1e-10)
            else v
            for v in roots
        ]
    span = 1 + math.sqrt(abs(d)) / abs(2 * a)
    x = -b / (2 * a)
    return (
        [*roots, d],
        series("x", "f(x)", x - span, x + span, lambda t: a * t * t + b * t + c),
        [
            f"Polynomial numerator {a}x² + ({b})x + ({c})",
            f"Real factor form a(x − {roots[0]})(x − {roots[1]})"
            if all(isinstance(r, float) for r in roots)
            else "Only admissible real roots are solutions.",
        ],
    )


@register(
    "dilution",
    "Solution dilution",
    C,
    "Dilute 100 mL of 1 mol/L to 500 mL",
    {
        "concentration": f(1, "mol/L", 0, 100),
        "initial": f(100, "mL", 0.01, 10000),
        "final": f(500, "mL", 0.01, 10000),
    },
    {"concentration": "mol/L", "solute": "mol"},
    "C₂ = C₁ V₁ / V₂",
    "Ideal dilution, no solute loss. Final volume cannot decrease.",
    chemref,
)
def dilution(concentration, initial, final, seed):
    if final < initial:
        raise ValueError("Dilution requires a final volume at least as large as initial volume")
    return (
        [concentration * initial / final, concentration * initial / 1000],
        series("volume mL", "mol/L", initial, final, lambda v: concentration * initial / v),
        ["Solute amount stays fixed."],
    )


@register(
    "gas",
    "Ideal gas chamber",
    C,
    "Heat one mole of ideal gas in 10 L from 300 K to 450 K",
    {
        "volume": f(10, "L", 0.001, 1000),
        "moles": f(1, "mol", 0.001, 1000),
        "start": f(300, "K", 0.01, 5000),
        "end": f(450, "K", 0.01, 5000),
    },
    {"pressure": "kPa", "initial": "kPa", "slope": "kPa/K", "change": "%", "volume_si": "m³"},
    "P = nRT / V · R = 8.314462618 J/(mol K)",
    "Ideal gas at fixed volume. Absolute temperatures and pressures only. Temperature is the sweep axis, not time.",
    "NIST CODATA · molar gas constant, rounded as specified",
    "gas",
)
def gas(volume, moles, start, end, seed):
    k = moles * R / volume
    return (
        [k * end, k * start, k, 100 * (end / start - 1), volume / 1000],
        series("temperature K", "pressure kPa", start, end, lambda t: k * t),
        [
            f"{volume:g} L = {volume / 1000:g} m³. Absolute pressure = {moles:g} × {R} × T / {volume / 1000:g} Pa."
        ],
    )


@register(
    "piston",
    "Locked piston",
    P,
    "Find the force on a locked piston",
    {
        "pressure": f(300000, "Pa", 0, 1e15),
        "area": f(0.01, "m²", 0.00001, 100, 0.001),
        "outside": f(101325, "Pa", 0, 1e9),
    },
    {"force": "N", "net": "N", "reaction": "N", "displacement": "m"},
    "F = PA · Fnet = (P − Pout)A",
    "Locked piston. Gas-side load differs from net pressure load. Support balances the net load.",
    physref,
    "load",
)
def piston(pressure, area, outside, seed):
    net = (pressure - outside) * area
    return (
        [pressure * area, net, -net, 0],
        [],
        [f"Gas load = {pressure:g} Pa × {area:g} m². External pressure is explicit. No motion."],
    )


@register(
    "inverse",
    "Pressure target",
    M,
    "Find the temperature at 300 kPa",
    {"slope": f(0.8314462618, "kPa/K", 1e-12, 1e10), "target": f(300, "kPa", 0.01, 1e8)},
    {"temperature": "K"},
    "T = P / slope = PV / (nR)",
    "Proportional pressure and absolute temperature. Zero intercept.",
    mathref,
    "target",
)
def inverse(slope, target, seed):
    return [target / slope], [], [f"T = {target:g} kPa / {slope:.10g} kPa per K"]
