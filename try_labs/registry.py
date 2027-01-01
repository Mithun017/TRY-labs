import re
from typing import Annotated

from pydantic import Field, TypeAdapter

from try_labs.contracts import Source, Strict
from try_labs.graph import Graph, Laboratory, interpret
from try_labs.plugins.cloud import Capacity, Cloud
from try_labs.plugins.hardware import Hardware, Memory, hardware
from try_labs.plugins.physics import Change, Incline, Physics
from try_labs.plugins.routes import Links, Network, Roads, Urban

PLUGINS = [Physics(), Memory(), Capacity(), Links(), Roads(), Laboratory()]
REGISTRY = {p.model().domain: p for p in PLUGINS}
CES = Annotated[Incline | Hardware | Cloud | Network | Urban | Graph, Field(discriminator="domain")]
adapter = TypeAdapter(CES)


class Prompt(Strict):
    question: str = Field(max_length=2000)
    sources: list[Source] = Field(default_factory=list, max_length=10)


def compile_question(q):
    text = q.question.lower().strip()
    graph = interpret(q)
    if graph is not None:
        return graph
    if re.search(r"(?<!\w)-\s*\d", text):
        raise ValueError("Negative values are unsupported. Verify inputs.")
    if not q.sources and re.search(r"network|packet|link|road|rainfall|street", text):
        cls = Network if re.search("network|packet|link", text) else Urban
        names = re.findall(r"\b[a-d]-[a-d]\b", text)
        return cls(question=q.question, closed=[n.upper() for n in names] if names else ["B-D"])
    if not q.sources and re.search(r"cloud|replica|requests per minute|rpm", text):
        params = {}
        for k, pat in [
            ("rpm", r"([\d,]+)\s*(?:rpm|requests per minute)"),
            ("loss", r"(?:lose|remove)\s+(\d+)\s+replica"),
            ("fail_s", r"at\s+(\d+)\s+seconds?"),
        ]:
            if m := re.search(pat, text):
                params[k] = int(m[1].replace(",", ""))
        return Cloud(question=q.question, **params)
    if re.search(r"laptop|memory|ram\b|gigabyte|\bgb\b|model:", text) or any(
        re.search(r"model[,:]|ddr|firmware", x.text, re.IGNORECASE) for x in q.sources
    ):
        return hardware(q)
    if re.search(r"ramp|block|gravity|incline|friction", text):
        s = Incline(question=q.question, sources=q.sources)
        if "halve gravity" in text or "half gravity" in text:
            s.baseline.gravity_m_s2 /= 2
        for key, pattern in [
            ("angle_deg", r"(\d+(?:\.\d+)?)\s*(?:°|deg)"),
            ("gravity_m_s2", r"gravity\s*(?:to|=|of)?\s*(\d+(?:\.\d+)?)"),
        ]:
            if m := re.search(pattern, text):
                setattr(s.baseline, key, float(m[1]))
        if m := re.search(r"(\d+|one|two|three|four|five|six)\s+blocks?", text):
            n = m[1]
            count = (
                int(n)
                if n.isdigit()
                else ["zero", "one", "two", "three", "four", "five", "six"].index(n)
            )
            if count < 1 or count > 6:
                raise ValueError("Choose one to six blocks")
            s.masses_kg = [float(i + 1) for i in range(count)]
        if "frictionless" in text or "remove friction" in text or "zero friction" in text:
            f = s.baseline.model_copy(update={"mu_static": 0.0, "mu_kinetic": 0.0})
            if m := re.search(r"(\d+(?:\.\d+)?|one)\s*(?:seconds?|s\b)", text):
                s.interventions = [Change(at_s=1.0 if m[1] == "one" else float(m[1]), forces=f)]
            else:
                s.baseline = f
        return Incline.model_validate(s.model_dump())
    raise ValueError("Unsupported question. Search the lab catalog or request a model.")
