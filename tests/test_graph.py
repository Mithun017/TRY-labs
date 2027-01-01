import pytest

from try_labs.graph import Graph, Laboratory, Wire, execute
from try_labs.registry import Prompt, adapter, compile_question


def test_flagship():
    s = compile_question(
        Prompt(
            question="One mole of ideal gas in 10 L from 300 K to 450 K. Force on a locked piston of area 0.01 square metres? Target 300 kPa"
        )
    )
    a, b, c = execute(s)
    assert a.outputs["volume_si"] == 0.01
    assert a.outputs["initial"] == pytest.approx(249.434, abs=0.001)
    assert a.outputs["pressure"] == pytest.approx(374.151, abs=0.001)
    assert a.outputs["change"] == 50
    assert b.samples[0]["force N"] == pytest.approx(2494.34, abs=0.01)
    assert b.outputs["force"] == pytest.approx(3741.51, abs=0.01)
    assert b.outputs["displacement"] == 0 and b.outputs["net"] == -b.outputs["reaction"]
    assert c.outputs["temperature"] == pytest.approx(360.82, abs=0.02)
    t = adapter.validate_json(s.model_dump_json())
    t.nodes[1].values["area"] *= 2
    assert execute(t)[0] == a and execute(t)[1].outputs["force"] == 2 * b.outputs["force"]
    s.nodes[0].values["volume"] *= 2
    x, y, z = execute(s)
    assert x.outputs["pressure"] == a.outputs["pressure"] / 2
    assert y.outputs["force"] == b.outputs["force"] / 2
    assert "Outside" in z.notes[-1]
    assert Laboratory().run(s).observations[0] == x


def test_guard():
    for wire in [
        Wire(source="gas", output="pressure", target="load", port="area"),
        Wire(source="gas", output="pressure", target="load", port="pressure"),
        Wire(source="load", output="force", target="gas", port="end"),
    ]:
        with pytest.raises(ValueError):
            Graph(wires=Graph().wires + [wire])
    for question in ["ideal gas at -10 K", "ideal gas in 0 L", "unregistered topic"]:
        with pytest.raises(ValueError):
            compile_question(Prompt(question=question))
    assert list(
        execute(compile_question(Prompt(question="Solve x² - 5x + 6 = 0")))[0].outputs.values()
    )[:2] == [2, 3]
    assert (
        execute(compile_question(Prompt(question="Dilute 100 mL of 1 mol/L to 500 mL")))[0].outputs[
            "concentration"
        ]
        == 0.2
    )
