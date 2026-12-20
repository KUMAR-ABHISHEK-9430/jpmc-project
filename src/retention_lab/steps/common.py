"""Paths and small IO helpers shared by pipeline steps."""

import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "reports"
RESULTS = REPORTS / "results"
DATA = ROOT / "data"
MODELS = DATA / "models"


def load_cfg(path="configs/sim.yaml"):
    return yaml.safe_load((ROOT / path).read_text())


def _default(o):
    if isinstance(o, np.integer | np.bool_):
        return o.item()
    if isinstance(o, np.floating):
        return float(o)
    raise TypeError(type(o))


def write_json(obj, name):
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(obj, indent=2, default=_default))


def read_json(name):
    return json.loads((RESULTS / f"{name}.json").read_text())


def write_table(df, path, digits=4):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.round(digits).to_csv(path, index=False)
