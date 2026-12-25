"""Locate and load the layout: $STREAMDECK_LAYOUT if set, else pages.yaml, else the shipped pages.example.yaml."""
import os
from pathlib import Path

import yaml

HERE = Path(__file__).parent


def path():
    if os.environ.get("STREAMDECK_LAYOUT"):
        return Path(os.environ["STREAMDECK_LAYOUT"])
    mine = HERE / "pages.yaml"
    return mine if mine.exists() else HERE / "pages.example.yaml"


def load():
    return yaml.safe_load(path().read_text(encoding="utf-8"))
