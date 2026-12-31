import pytest

from try_labs.plugins.hardware import Hardware, Memory, hardware
from try_labs.registry import Prompt


def test_hardware():
    s = hardware(Prompt(question="40 GB in each of four laptops"))
    p = Memory()
    before = p.run(s)
    assert [r["status"] for r in before.rows] == ["feasible", "rejected", "feasible", "unresolved"]
    s.devices[3].module_gb = 32
    s.devices[3].approved = "8+32"
    after = p.run(s)
    assert before.rows[:3] == after.rows[:3]
    assert after.rows[-1]["status"] == "feasible"
    assert after.metrics[1].value == 0.5
    with pytest.raises(ValueError):
        hardware(Prompt(question="40 GB total pool"))
    assert hardware(Prompt(question="only the second laptop 32 GB")).devices[0].target_gb == 16
    assert Memory().run(Hardware(target_gb=64)).rows[2]["status"] == "unresolved"
