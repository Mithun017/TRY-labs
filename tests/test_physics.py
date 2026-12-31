import pytest

from try_labs.plugins.physics import Incline, Physics
from try_labs.registry import Prompt, compile_question


def calc(**kw):
    s = Incline(**kw)
    p = Physics()
    r = p.run(s)
    p.validate_result(s, r)
    return r.rows


smooth = {"mu_static": 0, "mu_kinetic": 0}


def test_oracle():
    r = calc(baseline=smooth)
    assert [r[200][k] for k in Physics.metrics] == pytest.approx([9.81, 9.81, 4.905], abs=1e-8)
    assert r == calc(baseline=smooth, masses_kg=[9])
    assert r[-1]["position_m"] == pytest.approx(
        calc(baseline=smooth, step_s=0.02)[-1]["position_m"], abs=1e-8
    )


def test_limits():
    assert calc(baseline={"mu_static": 0.8})[-1]["position_m"] == 0
    assert calc(baseline={"gravity_m_s2": 0})[-1]["position_m"] == 0
    assert calc(length_m=0.5)[-1]["position_m"] == 0.5
    assert calc(initial_speed_m_s=1, baseline={"angle_deg": 0})[-1]["speed_m_s"] == 0
    for v in (-1, 4, float("nan")):
        with pytest.raises(ValueError):
            calc(baseline={"mu_static": v})


def test_fork():
    s = compile_question(
        Prompt(question="three blocks. Halve gravity. Rewind to one second and remove friction")
    )
    child = Physics().run(s).rows
    parent = calc(baseline={"gravity_m_s2": 4.905})
    assert parent[:100] == child[:100]
    assert parent[100]["speed_m_s"] == child[100]["speed_m_s"]
    assert child[-1]["position_m"] > parent[-1]["position_m"]
