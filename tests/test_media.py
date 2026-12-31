from pathlib import Path

import pytest

from try_labs import providers
from try_labs.contracts import Source
from try_labs.plugins.hardware import extract, hardware
from try_labs.registry import Prompt


def test_separator_and_conflict():
    assert (
        extract(Source(name="Example", method="ocr", text="Model: Test\nLayout; 8+32")).approved
        == "8+32"
    )
    with pytest.raises(ValueError):
        extract(Source(name="Example", method="ocr", text="Model: T\nSlots: 2\nSlots: 8"))
    s = hardware(
        Prompt(
            question="forty gigabytes in each laptop",
            sources=[
                Source(
                    name="devices.csv", method="csv", text=Path("fixtures/devices.csv").read_text()
                )
            ],
        )
    )
    assert s.target_gb == 40 and len(s.devices) == 4


def test_provider_failure(monkeypatch):
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    with pytest.raises(ValueError):
        providers.suggest("test")
    with pytest.raises(ValueError):
        providers.recognize(b"")
