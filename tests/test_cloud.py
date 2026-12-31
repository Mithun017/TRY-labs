import pytest

from try_labs.plugins.cloud import Capacity, Cloud, trial


def test_cloud():
    s = Cloud(fail_s=0, horizon_s=3, recover_s=2, loss=4)
    result = trial(s, 1)
    assert result["dropped"] > 100 and result["successful"] > 0
    assert result["attempts"] > result["arrivals"] and result["recovery s"] > 0
    p = Capacity()
    r = p.run(s)
    p.validate_result(s, r)
    assert r == p.run(s)
    assert r.rows[-1]["seed"] == s.seed + 2
    assert trial(Cloud(rpm=0), 2)["arrivals"] == 0
    blocked = trial(Cloud(replicas=1, loss=1, fail_s=0, horizon_s=3, recover_s=4, retries=0), 3)
    assert blocked["dropped"] == blocked["arrivals"] == 300
    overload = trial(Cloud(db_rps=1, horizon_s=4, fail_s=2), 4)
    assert overload["failed"] > 0
    with pytest.raises(ValueError):
        Cloud(loss=8)
    with pytest.raises(ValueError):
        Cloud(rpm=100000, horizon_s=600)
