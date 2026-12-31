import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from try_labs.plugins.hardware import COLUMNS, devices

folder = Path("fixtures")
folder.mkdir(exist_ok=True)
with (folder / "devices.csv").open("w", newline="", encoding="utf8") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(COLUMNS)
    for d in devices():
        values = [
            str(getattr(d, k)) if getattr(d, k) is not None else "unknown" for k in COLUMNS.values()
        ]
        out.writerow(values)
        text = "\n".join(f"{k}: {v}" for k, v in zip(COLUMNS, values))
        img = Image.new("RGB", (820, 920), "white")
        draw = ImageDraw.Draw(img)
        draw.multiline_text(
            (64, 48), text, font=ImageFont.truetype("arial.ttf", 46), fill="#0a1420", spacing=23
        )
        img.save(folder / (d.model + ".png"))
