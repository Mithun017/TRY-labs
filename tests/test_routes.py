import pytest

from try_labs.plugins.routes import Links, Network, Roads, Urban
from try_labs.registry import REGISTRY, adapter


def test_routing():
    r = Roads().run(Urban())
    assert [x["minutes"] for x in r.rows] == [5, 10, 5]
    assert Roads().run(Urban(closed=["A-B", "A-C"])).rows[1]["path"] == "Disconnected"
    assert Links().run(Network(packets=1)).rows[0]["mean ms"] == pytest.approx(7.4)
    assert Links().run(Network(closed=["A-B", "A-C"])).rows[1]["dropped"] == 100
    assert Links().run(Network(spacing_ms=0, buffer_packets=0)).rows[0]["delivered"] == 1


@pytest.mark.parametrize("domain", REGISTRY)
def test_contract(domain):
    p = REGISTRY[domain]
    s = p.validate(p.manifest()["defaults"])
    assert adapter.validate_json(s.model_dump_json()) == s
    assert p.estimate_cost(s)
    r = p.collect(p.run(p.build_world(s)))
    p.validate_result(s, r)
    assert p.export(r)["metrics"]
    with pytest.raises(ValueError):
        p.validate(dict(s.model_dump(), schema_version="9"))
