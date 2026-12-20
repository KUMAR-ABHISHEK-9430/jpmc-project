import os
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def cfg():
    return yaml.safe_load((ROOT / "configs" / "sim.yaml").read_text())


def small_cfg(cfg, n):
    c = dict(cfg)
    c["n_customers"] = n
    return c


def pytest_collection_modifyitems(config, items):
    if os.environ.get("RUN_SLOW") == "1":
        return
    skip = pytest.mark.skip(reason="set RUN_SLOW=1")
    for it in items:
        if "slow" in it.keywords:
            it.add_marker(skip)


@pytest.fixture
def rng():
    return np.random.default_rng(0)


@pytest.fixture(scope="session")
def small_warehouse(cfg, tmp_path_factory):
    """Small end-to-end dataset: simulate, then build the warehouse."""
    from retention_lab import warehouse
    from retention_lab.simulate import run as sim_run

    out = tmp_path_factory.mktemp("data")
    sim_run.main(["--n", "4000", "--out", str(out)])
    c = small_cfg(cfg, 4000)
    con = warehouse.build(c, out)
    return con, c, out
