"""Write an unregistered teaching model and fixtures for local review."""

import json
import keyword
import re
import sys
from pathlib import Path


def scaffold(name, base=Path("test-results/scaffolds")):
    if not re.fullmatch("[a-z][a-z0-9_]{2,29}", name) or keyword.iskeyword(name):
        raise ValueError("Use a short lowercase Python identifier")
    folder = base / name
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "model.py").write_text(
        f'''from try_labs.lab.catalog import field, register

@register(
    "{name}", "Example distance", "Physics", "Find distance at a constant speed",
    {{"speed":field(2,"m/s",0,100),"duration":field(3,"s",0,60)}},
    {{"distance":"m"}}, "s = vt", "Constant forward motion only",
    "Definition of uniform speed",
)
def {name}(speed,duration,seed):
    return [speed*duration],[],[]
''',
        encoding="utf8",
    )
    fixture = {
        "domain": "lab.graph",
        "nodes": [{"id": "n1", "model": name, "values": {"speed": 2, "duration": 3}}],
        "wires": [],
    }
    (folder / "example.json").write_text(json.dumps(fixture, indent=2), encoding="utf8")
    (folder / "test_model.py").write_text(
        f'''import pytest
import model
from try_labs.lab.catalog import models

def test_reference():
    m=models["{name}"]
    assert m.calculate({{}},42)[0]["distance"]==6
    assert m.calculate({{"speed":0}},42)[0]["distance"]==0
    with pytest.raises(ValueError):
        m.calculate({{"duration":-1}},42)
''',
        encoding="utf8",
    )
    (folder / "README.md").write_text(
        "Draft only. The field declarations define the schema. Replace the example with a reviewed model and independent cases. See docs/PLUGINS.md before registration.",
        encoding="utf8",
    )
    return folder


if __name__ == "__main__":
    print(scaffold(sys.argv[1]))
