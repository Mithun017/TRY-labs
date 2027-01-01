"""Generate a searchable model inventory using the same declarations as the browser."""

import sys
from pathlib import Path

from try_labs.graph import models

p = Path("docs/LAB_MATRIX.md")
prefix = p.read_text(encoding="utf8").split("## Registry")[0].rstrip()
lines = [
    prefix,
    "",
    "## Registry",
    f"{len(models)} canvas models across {len({m.subject for m in models.values()})} subjects. In addition, the five original studies have dedicated editors. The ramp and laptop blocks reuse those same engines. Every key below is available through GET /api/v1/labs and /canvas, routed through try_labs/graph.py. Inputs are editable defaults within declared bounds. The equation describes the calculation. See tests/test_labs.py for a reference and a counterexample per key, scripts/e2e.py for browser export and reimport, and evidence-pack/tasks/CHR-015.md and CHR-016.md for verification status.",
    "",
    "Subject | Versioned key | Example | Input units | Method | Assumptions and source",
    "---|---|---|---|---|---",
]
for k, m in sorted(models.items(), key=lambda x: (x[1].subject, x[0])):
    units = ", ".join(name + " " + (s["unit"] or "scalar") for name, s in m.inputs.items())
    lines.append(
        " | ".join(
            c.replace("|", "&#124;")
            for c in [
                m.subject,
                k + " v1.0",
                m.question,
                units,
                m.formula,
                m.limits + " " + m.reference,
            ]
        )
    )
text = "\n".join(lines) + "\n"
if "--check" in sys.argv:
    if p.read_text(encoding="utf8") != text:
        raise SystemExit("Refresh docs/LAB_MATRIX.md")
else:
    p.write_text(text, encoding="utf8")
