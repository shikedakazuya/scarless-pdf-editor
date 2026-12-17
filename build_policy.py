import json, os
from pathlib import Path

def signing_enabled():
    meta = json.loads(Path(__file__).with_name("project.json").read_text(encoding="utf-8"))
    return meta.get("signing") is True and os.environ.get("SCARLESS_SIGNING") == "1"
