"""Locate and load the layout: pages.yaml if present, otherwise the shipped pages.example.yaml."""
from pathlib import Path

import yaml

HERE = Path(__file__).parent


def path():
    mine = HERE / "pages.yaml"
    return mine if mine.exists() else HERE / "pages.example.yaml"


def load():
    return yaml.safe_load(path().read_text(encoding="utf-8"))
