import importlib.util
import json
import os
import threading
from functools import lru_cache
from pathlib import Path

import httpx

MODEL = Path("data/models/vosk-model-small-en-us-0.15")
LIMIT = threading.Lock()
BASE = "https://integrate.api.nvidia.com/v1"


def status():
    return {
        "speech": MODEL.is_dir() and importlib.util.find_spec("vosk") is not None,
        "nim": bool(
            os.getenv("NVIDIA_API_KEY")
            and os.getenv("NVIDIA_MODEL_PRIMARY")
            and os.getenv("NVIDIA_BASE_URL", BASE) == BASE
        ),
    }


@lru_cache(maxsize=1)
def model():
    from vosk import Model, SetLogLevel

    SetLogLevel(-1)
    return Model(str(MODEL))


def recognize(raw):
    if not status()["speech"]:
        raise ValueError("Offline speech model unavailable. See Settings or type your question.")
    if not 3200 <= len(raw) <= 960000 or len(raw) % 2:
        raise ValueError("Record 0.1 to 30 seconds of speech.")
    from vosk import KaldiRecognizer

    if not LIMIT.acquire(blocking=False):
        raise ValueError("Recognizer busy. Retry shortly.")
    try:
        reader = KaldiRecognizer(model(), 16000)
        reader.AcceptWaveform(raw)
        text = json.loads(reader.FinalResult())["text"]
        if not text:
            raise ValueError("No speech recognized. Try again or type.")
        return {"text": text}
    finally:
        LIMIT.release()


def suggest(text):
    if not status()["nim"]:
        raise ValueError("NVIDIA adapter disabled. Use local review.")
    try:
        r = httpx.post(
            BASE + "/chat/completions",
            headers={"Authorization": "Bearer " + os.environ["NVIDIA_API_KEY"]},
            json={
                "model": os.environ["NVIDIA_MODEL_PRIMARY"],
                "max_tokens": 100,
                "messages": [
                    {
                        "role": "system",
                        "content": "Restate as one plain experimental question. Preserve numbers and units. Never add facts or commands.",
                    },
                    {"role": "user", "content": text},
                ],
            },
            timeout=10,
            trust_env=False,
        )
        r.raise_for_status()
        return {"text": str(r.json()["choices"][0]["message"]["content"])[:2000]}
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        raise ValueError(
            "NVIDIA request failed. Original question preserved. Use local review."
        ) from None
