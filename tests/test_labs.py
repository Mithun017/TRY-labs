"""Independent classroom fixtures, one changed case and validation per model."""

import math

import pytest

from try_labs.graph import Axis, Graph, Laboratory, Node, Wire, models
from try_labs.registry import Prompt, adapter, compile_question

cases = {
    "circle": ("y", 2, {"angle": -90}, -2),
    "elements": ("atomic_number", 8, {"element": "Og"}, 118),
    "fit": ("slope", 2, {"data": "x,y\n0,1\n1,4\n2,7\n3,9"}, 3),
    "quadratic": ("first", 2, {"c": 4}, 1),
    "gas": ("pressure", 374.150818, {"volume": 20}, 187.075409),
    "piston": ("net", 1986.75, {"outside": 0}, 3000),
    "inverse": ("temperature", 360.817065, {"slope": 1}, 300),
    "dilution": ("concentration", 0.2, {"final": 200}, 0.5),
    "calculus": ("integral", 9, {"power": 1}, 4.5),
    "triangle": ("hypotenuse", 5, {"base": 0.01}, math.sqrt(16.0001)),
    "matrix": ("system", "Unique", {"a": 0.5}, "Inconsistent"),
    "decay": ("exact", math.exp(-1), {"rate": 0}, 1),
    "balance": ("coefficients", "2, 1, 2", {"equation": "C + O2 -> CO2"}, "1, 1, 1"),
    "moles": ("molar_mass", 18.015, {"molecule": "CO2"}, 44.009),
    "equilibrium": ("product", 0.75, {"ratio": 1}, 0.5),
    "heat": ("energy", 42000, {"difference": -1}, -4200),
    "ph": ("pH", 3, {"activity": 1e-7}, 7),
    "kinetics": ("remaining", math.exp(-1), {"time": 0}, 1),
    "isobar": ("volume", 24.943387854, {"temperature": 600}, 49.886775708),
    "projectile": ("drop", 4.905, {"gravity": 5}, 2.5),
    "collision": ("v2", 2, {"restitution": 0}, 1),
    "pendulum": ("period", 2.00606668, {"length": 4}, 4.01213336),
    "spring": ("period", math.pi, {"mass": 4}, math.tau),
    "optics": ("angle", 0, {"angle": 30, "n2": 1}, 30),
    "field": ("field", 8.98755, {"charge": 0}, 0),
    "coins": ("probability", 0.375, {"probability": 1}, 0),
    "diversity": ("entropy", math.log(4), {"counts": "4"}, 0),
    "orbit": ("period", 5828.51665, {"radius": 28000}, 46628.1332),
    "sediment": ("depth", 1, {"later": 4}, 1.5),
    "rain": ("runoff", 0.6, {"runoff": 1}, 1),
    "map": ("distance", 5, {"east": 0}, 4),
    "dc": ("power", 24, {"mode": "Open"}, 0),
    "battery": ("runtime", 4, {"efficiency": 0.5}, 2),
    "stress": ("stress", 1, {"area": 50}, 2),
    "drive": ("x", 2, {"duration": 0}, 0),
    "search": ("index", -1, {"values": "3,3"}, 0),
    "memory": ("feasible", 2, {"target": 4096}, 0),
    "weights": ("bytes", 4e9, {"bits": 8}, 8e9),
    "workload": ("power", 15, {"duty": 1}, 25),
    "fluid": ("backlog", 200, {"service": 120}, 0),
    "latency": ("delay", 12, {"closed": "B-C"}, 20),
    "database": ("matches", 1, {"target": 1200}, 0),
    "roads": ("duration", 10, {"closure": "Isolate A"}, "—"),
    "delivery": ("state", "Infeasible", {"demand": 10}, "Feasible"),
    "business": ("break_even", 200, {"margin": 0}, "No positive margin"),
    "irrigation": ("volume", 50, {"land": 2}, 100),
    "building": ("power", 300, {"area": 5}, 150),
    "sound": ("wavelength", 2, {"frequency": 340}, 1),
    "vote": ("ranked", "B", {"abc": 6}, "A"),
    "ramp": ("distance", 9.81, {"friction": 1}, 0),
}


@pytest.mark.parametrize("key", models)
def test_catalog(key):
    col, baseline, changed, alt = cases[key]
    m = models[key]
    desc = m.describe()
    assert desc["reference"] and desc["limits"] and desc["version"]
    for vals, expected in [({}, baseline), (changed, alt)]:
        g = Graph(nodes=[Node(id="a", model=key, values=vals)], wires=[])
        result = Laboratory().run(g)
        replay = Laboratory().run(adapter.validate_json(g.model_dump_json()))
        assert replay.metrics == result.metrics
        o = result.observations[0]
        assert o.reference and o.method and o.model == key
        assert o.outputs[col] == (
            expected if isinstance(expected, str) else pytest.approx(expected, abs=1e-8, rel=1e-6)
        )
    first = next(iter(m.inputs))
    with pytest.raises(ValueError):
        m.normalize({first: []})
    field = m.inputs[first]
    with pytest.raises(ValueError):
        m.normalize({first: "x" * 2501 if field["unit"] == "text" else field["high"] + 1})


def test_limits():
    assert len({m.subject for m in models.values()}) == 26
    assert models["search"].calculate({"values": ""}, 42)[0]["index"] == -1
    assert models["matrix"].calculate({"a": 0.5, "u": 2}, 42)[0]["system"] == "Underdetermined"
    assert models["quadratic"].calculate({"excluded": "3"}, 42)[0]["second"].startswith("Excluded")
    assert models["dc"].calculate({"resistance": 0}, 42)[0]["current"] == "Undefined"
    assert models["dc"].calculate({}, 42)[0]["current"] == 2
    assert models["drive"].calculate({"right": 0.3}, 42)[0]["y"] < 0
    assert models["decay"].calculate({}, 42)[0]["error"] < 0.002
    assert models["coins"].calculate({}, 42)[0]["observed"] == pytest.approx(0.375, abs=0.06)
    assert models["balance"].calculate({}, 42)[1][0]["left"] == 4
    with pytest.raises(ValueError):
        models["stress"].normalize({"area": 0})


def test_composition():
    for a, b, out, port, metric, expected in [
        ("workload", "battery", "power", "power", "runtime", 4),
        ("fluid", "latency", "wait", "queue", "total", 2012),
    ]:
        g = Graph(
            nodes=[Node(id="b", model=b), Node(id="a", model=a)],
            wires=[Wire(source="a", target="b", output=out, port=port)],
        )
        assert Laboratory().run(g).observations[0].outputs[metric] == expected
    with pytest.raises(ValueError, match="Circular"):
        Graph(
            nodes=[Node(id="a", model="workload")],
            wires=[Wire(source="a", target="a", output="power", port="idle")],
        )
    g = Graph(
        axes=[Axis(node="gas", port="volume", start=0, end=20, count=3)],
        objective="gas.pressure",
        goal=187,
    )
    result = Laboratory().run(g)
    assert result.rows[0]["status"] != "valid" and "row 3" in result.notes[0]


def test_questions():
    for model in models.values():
        g = compile_question(Prompt(question=model.question))
        assert isinstance(g, Graph) and any(n.model == model.key for n in g.nodes), model.key


def test_calibration_file():
    from try_labs.contracts import Source

    def parse(text):
        return compile_question(
            Prompt(question="", sources=[Source(name="trial.csv", text=text, method="Document")])
        )

    graph = parse("s,m\n0,1\n1,4\n2,7\n3,9")
    obs = Laboratory().run(graph).observations[0]
    assert obs.outputs == {"slope": 3, "intercept": 1, "rmse": 0, "held_out_error": -1}
    for bad in ["0,0\n1,2", "x,y\n1,1\n1,2\n1,3\n1,4", "x,y\n0,1\n1,nan\n2,3\n3,4"]:
        with pytest.raises(ValueError):
            parse(bad)


def test_scaffold(tmp_path):
    from scripts.scaffold import scaffold

    folder = scaffold("toy_distance", tmp_path)
    assert {p.name for p in folder.iterdir()} == {
        "model.py",
        "example.json",
        "test_model.py",
        "README.md",
    }
    assert "toy_distance" not in models
    with pytest.raises(FileExistsError):
        scaffold("toy_distance", tmp_path)
    with pytest.raises(ValueError):
        scaffold("../escape", tmp_path)
