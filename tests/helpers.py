import json
from pathlib import Path

SAMPLES = Path(__file__).resolve().parent.parent / "contracts" / "samples"


def read(name: str) -> str:
    return (SAMPLES / name).read_text(encoding="utf-8")


def load_json(name: str) -> dict:
    return json.loads(read(name))
