"""Build the DuckDB warehouse from raw parquet and run validation checks."""

import argparse
from pathlib import Path

import duckdb
import yaml

ROOT = Path(__file__).resolve().parents[2]
SQL = ROOT / "sql"
LAYERS = ["00_staging", "10_marts"]


def params(cfg, data_dir):
    return {
        "raw": str(Path(data_dir) / "raw"),
        "start_date": cfg["start_date"],
        "last_month": cfg["n_months"] - 1,
    }


def render(path, p):
    text = path.read_text()
    for k, v in p.items():
        text = text.replace("{" + k + "}", str(v))
    return text


def connect(data_dir="data", read_only=False):
    return duckdb.connect(str(Path(data_dir) / "warehouse.duckdb"), read_only=read_only)


def build(cfg, data_dir="data"):
    p = params(cfg, data_dir)
    con = connect(data_dir)
    for layer in LAYERS:
        for f in sorted((SQL / layer).glob("*.sql")):
            con.execute(render(f, p))
    return con


def validate(con, cfg, data_dir="data"):
    p = params(cfg, data_dir)
    return con.execute(render(SQL / "90_validation" / "checks.sql", p)).df()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/sim.yaml")
    ap.add_argument("--data", default="data")
    a = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(a.config).read_text())
    con = build(cfg, a.data)
    res = validate(con, cfg, a.data)
    print(res.to_string(index=False))
    if (res["failures"] > 0).any():
        raise SystemExit("validation failed")


if __name__ == "__main__":
    main()
