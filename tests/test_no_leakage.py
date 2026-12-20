from retention_lab.features.build import LABEL, LEAKY, features, snapshots, split
from retention_lab.models.churn import single_feature_auc


def test_features_dated_before_label_window(small_warehouse):
    con, *_ = small_warehouse
    df = snapshots(con, (3, 16))
    assert (df["feature_max_month"] < df["label_start_month"]).all()
    # label only counts closures after the snapshot
    churners = df[df[LABEL] == 1]
    assert (churners["close_month"] > churners["snapshot"]).all()
    assert (churners["close_month"] <= churners["snapshot"] + 3).all()


def test_rolling_features_ignore_future_rows(small_warehouse):
    con, *_ = small_warehouse
    full = snapshots(con, (3, 16)).set_index(["customer_id", "snapshot"])
    # rebuild month 10 rolling average from raw activity up to month 10 only
    check = (
        con.execute(
            """SELECT customer_id, avg(logins) AS manual FROM stg_activity
           WHERE month BETWEEN 8 AND 10
           GROUP BY 1 HAVING max(month) = 10"""
        )
        .df()
        .set_index("customer_id")
    )
    got = full.xs(10, level="snapshot")["logins_3m_avg"]
    both = check.join(got, how="inner")
    assert len(both) > 0
    assert (both["manual"] - both["logins_3m_avg"]).abs().max() < 1e-9


def test_splits_are_ordered_in_time(small_warehouse):
    con, *_ = small_warehouse
    s = split(snapshots(con, (3, 16)))
    assert s["train"]["snapshot"].max() < s["valid"]["snapshot"].min()
    assert s["valid"]["snapshot"].max() < s["test"]["snapshot"].min()


def test_leakage_scan_flags_future_feature(small_warehouse):
    con, *_ = small_warehouse
    df = snapshots(con, (3, 16))
    scan = single_feature_auc(df, features(include_leaky=True))
    flagged = set(scan.loc[scan["flag"], "feature"])
    assert set(LEAKY) <= flagged
    assert flagged == set(LEAKY)
