"""Time a naive and a tuned query with EXPLAIN ANALYZE and write a short report."""

import time
from pathlib import Path

from .warehouse import ROOT, connect


def timed(con, sql, reps=3):
    best = float("inf")
    for _ in range(reps):
        t = time.perf_counter()
        res = con.execute(sql).df()
        best = min(best, time.perf_counter() - t)
    return best, res


def main(data_dir="data", out=ROOT / "reports" / "sql_performance.md"):
    con = connect(data_dir, read_only=True)
    perf = ROOT / "sql" / "perf"
    naive, tuned = ((perf / f"latest_state_{k}.sql").read_text() for k in ("naive", "tuned"))
    t_naive, r_naive = timed(con, naive)
    t_tuned, r_tuned = timed(con, tuned)
    same = r_naive.round(6).equals(r_tuned.round(6))
    plan = con.execute("EXPLAIN ANALYZE " + tuned).fetchall()[0][1]
    lines = [
        "# SQL performance check",
        "",
        "Query: latest 12-month value proxy per customer, averaged by region.",
        "",
        "| version | best of 3 (s) |",
        "|---|---|",
        f"| naive (correlated max + full joins) | {t_naive:.3f} |",
        f"| tuned (QUALIFY first, join small result) | {t_tuned:.3f} |",
        "",
        f"Results identical: {same}. Speed-up: {t_naive / t_tuned:.1f}x.",
        "",
        "## EXPLAIN ANALYZE (tuned)",
        "",
        "```",
        plan.strip(),
        "```",
    ]
    Path(out).write_text("\n".join(lines) + "\n")
    print(f"naive {t_naive:.3f}s  tuned {t_tuned:.3f}s  same={same}")


if __name__ == "__main__":
    main()
