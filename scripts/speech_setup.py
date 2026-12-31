"""Install only the reviewed, pinned optional recognition model."""

import hashlib
import urllib.request
import zipfile
from pathlib import Path

cache = Path("data/models")
cache.mkdir(parents=True, exist_ok=True)
archive = cache / "english.zip"
if not archive.exists():
    urllib.request.urlretrieve(
        "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip", archive
    )
if (
    hashlib.sha256(archive.read_bytes()).hexdigest()
    != "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"
):
    raise SystemExit("Unexpected model checksum, remove cached archive and verify upstream.")
with zipfile.ZipFile(archive) as z:
    z.extractall(cache)
print("English model ready")
