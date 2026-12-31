import time

from chronos import store
from chronos.registry import REGISTRY, adapter


def work():
    job = store.claim()
    if not job:
        return False
    rid, attempt, raw = job
    try:
        s = adapter.validate_json(raw)
        p = REGISTRY[s.domain]
        world = p.build_world(s)
        r = p.collect(p.run(world))
        if not store.publish(rid, attempt, "validating", "Checking engine invariants"):
            return True
        p.validate_result(s, r)
        store.publish(rid, attempt, "succeeded", " · ".join(r.checks), p.export(r))
    except Exception as exc:  # noqa: BLE001 - isolate the entire trusted plugin boundary
        store.publish(
            rid, attempt, "failed", f"Calculation failed ({type(exc).__name__}). Check input limits."
        )
    return True


if __name__ == "__main__":
    store.init()
    while True:
        if not work():
            time.sleep(0.3)
