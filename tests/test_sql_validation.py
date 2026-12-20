from retention_lab import warehouse


def test_validation_checks_pass(small_warehouse):
    con, cfg, out = small_warehouse
    res = warehouse.validate(con, cfg, out)
    assert len(res) >= 10
    assert (res["failures"] == 0).all(), res[res["failures"] > 0]


def test_staging_removes_duplicates(small_warehouse):
    con, *_ = small_warehouse
    raw = con.execute("SELECT count(*) FROM raw_activity").fetchone()[0]
    stg = con.execute("SELECT count(*) FROM stg_activity").fetchone()[0]
    assert stg < raw


def test_churn_label_looks_forward_only(small_warehouse):
    con, *_ = small_warehouse
    bad = con.execute(
        "SELECT count(*) FROM customer_month WHERE churn_next_3m AND close_month <= month"
    ).fetchone()[0]
    assert bad == 0


def test_cohort_retention_starts_at_one(small_warehouse):
    con, *_ = small_warehouse
    r = con.execute("SELECT min(retention), max(retention) FROM cohort_retention WHERE months_since_join = 0")
    assert r.fetchone() == (1.0, 1.0)
