"""Printable companion generated from the reviewed event ledger and Git."""

from html import escape
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from scripts.evidence.__main__ import STAGES, URL, history, reading_copy, records, verify


def render(path):
    events = records()
    verify(events)
    width, _height = A4
    c = Canvas(str(path), pagesize=A4, invariant=1)
    c.setTitle("Trylabs | Codex Evidence Pack")
    c.setAuthor("Mithun017")
    ink = "#112537"
    teal = "#006677"
    muted = "#41576B"

    def text(x, y, value, size=10, color=ink, font="Helvetica"):
        c.setFont(font, size)
        c.setFillColor(HexColor(color))
        c.drawString(x, y, value)

    def rule(y):
        c.setStrokeColor(HexColor("#CEDDE3"))
        c.line(44, y, width - 44, y)

    def page(label):
        text(44, 793, "Trylabs", 17, teal, "Helvetica-Bold")
        text(350, 795, "CODEX EVIDENCE PACK    /    " + label, 9, muted, "Helvetica-Bold")
        rule(778)
        rule(50)
        text(44, 31, "Mithun017   /   github.com/Mithun017/TRY-labs", 9, teal)
        c.linkURL(URL, (44, 26, 300, 44))
        text(width - 73, 31, f"{c.getPageNumber():02}", 10, ink, "Helvetica-Bold")

    def para(value, x, y, w, size=10.5):
        safe = escape(
            reading_copy(str(value))
            .replace("–", "-")
            .replace("—", "-")
            .replace("→", "to")
            .replace("≥", ">=")
            .replace("Δ", "Delta")
        )
        p = Paragraph(
            safe,
            ParagraphStyle(
                "body",
                fontName="Helvetica",
                fontSize=size,
                leading=size * 1.38,
                textColor=HexColor(muted),
            ),
        )
        _, h = p.wrap(w, 1000)
        p.drawOn(c, x, y - h)
        return y - h

    page("OVERVIEW")
    text(44, 734, "Scientific team and simulation studio", 26, ink, "Helvetica-Bold")
    para(
        "The solo participant defined the product and revised its presentation. Codex implemented local solvers, a multi-page interface, browser checks and release automation. Results describe synthetic models under explicit assumptions.",
        44,
        712,
        503,
        11.5,
    )
    c.drawImage(
        "evidence-pack/artifacts/desk-results.png",
        44,
        246,
        width - 88,
        394,
        preserveAspectRatio=True,
        anchor="c",
    )
    text(44, 218, "Reproduce the experiment", 14, teal, "Helvetica-Bold")
    para(
        "Extract the source ZIP, run docker compose up --build and open http://127.0.0.1:8719. Choose Team and the gas and locked piston example. Run the team, inspect the pressure handoff and fork the area. Replay an earlier revision to check which results were reused.",
        44,
        201,
        500,
    )
    para(
        "Workshop on 19 December 2026 per owner. Target before 10 January 2027. Official deadline and eligibility unverified. This report uses Trylabs throughout. See linked records for historical wording.",
        44,
        145,
        500,
        10,
    )
    text(44, 83, "Capture cutoff   " + events[-1]["timestamp_utc"], 9, teal, "Helvetica-Bold")
    c.showPage()
    page("LIFECYCLE")
    text(44, 737, "Eight stages of work", 24, ink, "Helvetica-Bold")
    y = 703
    for stage in STAGES:
        entries = [e for e in events if e["stage"] == stage and e["kind"] == "summary"]
        if not entries:
            entries = [e for e in events if e["stage"] == stage]
        text(44, y - 12, stage, 11, teal, "Helvetica-Bold")
        message = entries[-1]["sanitized_text"] if entries else "Pending"
        y = min(y - 52, para(message, 137, y, 411, 10) - 18)
        rule(y + 7)
    text(44, y - 15, "Coverage and limits", 14, ink, "Helvetica-Bold")
    y = para(
        f"{len(events)} reviewed event records. Desktop work was manually summarized. Per-turn model, reasoning effort and token usage were not exposed. Do not interpret missing counts as zero. Dates are UTC capture times. The last response may follow this export.",
        44,
        y - 28,
        505,
    )
    y = para(
        "Local passes and GitHub checks are separate. No hosted deployment or challenge submission is claimed. The source index and manifest provide full links, machine-readable records and commit hashes.",
        44,
        y - 12,
        505,
    )
    if y < 56:
        raise ValueError("Lifecycle overflow")
    c.showPage()
    page("TRACE")
    text(44, 736, "Implementation history", 24, ink, "Helvetica-Bold")
    text(44, 712, "Select a revision to inspect its public diff.", 11, muted)
    y = 680
    for line in reversed(history().splitlines()):
        h, subject = line.split(" ", 1)
        if y < 115:
            c.showPage()
            page("TRACE")
            y = 744
        text(44, y - 11, h[:10], 10, teal, "Courier-Bold")
        c.linkURL(URL + "/commit/" + h, (44, y - 15, 125, y + 2))
        y = para(subject, 132, y, 414, 10) - 19
        rule(y + 8)
    c.showPage()
    page("LEDGER")
    y = 741
    for e in events:
        if e["kind"] != "summary" and e["stage"] != "Understand":
            continue
        chunks = [
            e[k]
            for k in ("sanitized_text", "issue", "fix", "tests", "observed_result", "limitations")
            if e[k]
        ]
        message = " ".join(chunks)
        expected = 55 + (len(message) // 88 + 1) * 15
        if y - expected < 60:
            c.showPage()
            page("LEDGER")
            y = 741
        text(44, y, e["task_id"] + "   /   " + e["stage"], 11, teal, "Helvetica-Bold")
        text(397, y, e["timestamp_utc"][:19].replace("T", " ") + " UTC", 9, muted)
        c.linkURL(
            URL + "/blob/main/evidence-pack/events/" + e["event_id"] + ".json",
            (44, y - 3, 200, y + 13),
        )
        y = para(message, 44, y - 10, 506, 10)
        if e["ci_url"]:
            text(44, y - 16, "GitHub Actions run " + e["ci_url"].split("/")[-1], 9, teal)
            c.linkURL(e["ci_url"], (44, y - 19, 260, y - 5))
            y -= 18
        if y < 58:
            raise ValueError("Ledger overflow")
        rule(y - 12)
        y -= 33
    c.save()


if __name__ == "__main__":
    Path("dist").mkdir(exist_ok=True)
    render(Path("dist/CODEX_EVIDENCE_PACK.pdf"))
