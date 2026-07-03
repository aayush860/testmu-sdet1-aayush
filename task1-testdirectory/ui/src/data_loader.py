"""Loads test data files from ui/data/."""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"


def load_data(filename: str):
    return json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))
