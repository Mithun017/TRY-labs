import pytest

from scripts.backup import copy
from try_labs import store
from try_labs.registry import Prompt, adapter, compile_question


def test_restart(tmp_path, monkeypatch):
    path = tmp_path / "local"
    monkeypatch.setenv("TRY_LABS_DB", str(path))
    store.init()
    rid = store.enqueue(
        "owner", "test", "key", adapter.validate_python({"domain": "physics.incline"})
    )
    store.init()
    copy(path, tmp_path / "archive")
    with pytest.raises(FileExistsError):
        copy(path, tmp_path / "archive")
    copy(tmp_path / "archive", tmp_path / "restored")
    monkeypatch.setenv("TRY_LABS_DB", str(tmp_path / "restored"))
    with store.transaction() as db:
        assert store.owned(db, "owner", rid)["state"] == "queued"
    with store.transaction(True) as db:
        db.execute("pragma user_version=2")
    with pytest.raises(RuntimeError):
        store.init()


def test_bad_input():
    with pytest.raises(ValueError):
        adapter.validate_python({})
    with pytest.raises(ValueError):
        compile_question(Prompt(question="Set gravity to -2"))
