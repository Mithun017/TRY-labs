"""Planner protocol, validation, sweep reuse and native equivalence."""

import random
import subprocess
from graphlib import TopologicalSorter
from pathlib import Path

import pytest

from try_labs.agents import plan
from try_labs.graph import Axis, Graph, Laboratory


def test_planner_called_once_for_whole_sweep(monkeypatch):
    graph = Graph(axes=[Axis(node="gas", port="volume", start=10, end=20, count=5)])
    calls = []

    def propose(masks):
        calls.append(masks)
        return b"1\n6\n"

    monkeypatch.setattr(plan, "BINARY", Path(__file__))
    monkeypatch.setattr(plan, "native", propose)
    result = Laboratory().run(graph)
    assert calls == [[0, 1, 1]]
    assert result.checks[-1] == "Planner · Blood 0.0.30 · 2 rounds"
    assert len(result.rows) == 5
    monkeypatch.setattr(plan, "BINARY", Path(__file__).with_suffix(".missing"))
    control = Laboratory().run(graph)
    assert control.checks[-1] == "Planner · Python · 2 rounds"
    assert control.model_dump(exclude={"checks"}) == result.model_dump(exclude={"checks"})


@pytest.mark.parametrize(
    "invalid",
    [
        b"",
        b"seven",
        b"0",
        b"8",
        b"1\n1\n6",
        b"7",
        b"6\n1",
        b"1\n2",
        b"1\n2\n4",
        b"1" * 129,
        subprocess.TimeoutExpired("planner", 1),
        FileNotFoundError(),
    ],
)
def test_reject_unsafe_schedule(monkeypatch, invalid):
    def propose(masks):
        if isinstance(invalid, Exception):
            raise invalid
        return invalid

    monkeypatch.setattr(plan, "BINARY", Path(__file__))
    monkeypatch.setattr(plan, "native", propose)
    graph = Graph()
    assert plan.schedule(graph) == (list(graph.layers()), "Python fallback")


@pytest.mark.skipif(
    not plan.BINARY.is_file(), reason="Build the native planner to test the executable"
)
def test_native_oracle():
    rand = random.Random(8719)
    for size in range(1, 17):
        ids = rand.sample(range(size), size)
        for chain in (False, True):
            deps = {
                n: ids[max(0, i - 1) : i] if chain else [x for x in ids[:i] if rand.random() < 0.4]
                for i, n in enumerate(ids)
            }
            oracle = TopologicalSorter(deps)
            oracle.prepare()
            expected = []
            while oracle.is_active():
                ready = sorted(oracle.get_ready())
                expected.append(ready)
                oracle.done(*ready)
            masks = [sum(1 << dep for dep in deps[i]) for i in range(size)]
            assert plan.verify(masks, plan.native(masks)) == expected
    for masks in [[2, 1], [4, 0], [0] * 17, [], [-1]]:
        with pytest.raises(subprocess.CalledProcessError):
            plan.native(masks)
    graph = Graph()
    assert plan.schedule(graph) == (list(graph.layers()), "Blood 0.0.30")
