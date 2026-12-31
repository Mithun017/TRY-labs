import json
import sys
from pathlib import Path

from try_labs.api import app
from try_labs.registry import adapter

for name, data in [("openapi", app.openapi()), ("ces", adapter.json_schema())]:
    path = Path("contracts") / (name + ".json")
    path.parent.mkdir(exist_ok=True)
    txt = json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        if txt != path.read_text(encoding="utf8"):
            raise SystemExit("Stale " + name)
    else:
        path.write_text(txt, encoding="utf8")
