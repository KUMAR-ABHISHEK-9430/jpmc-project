"""Point-in-time feature snapshots for the churn model."""

import numpy as np
import pandas as pd

NUMERIC = [
    "logins",
    "logins_3m_avg",
    "txn_3m_avg",
    "log_spend_3m",
    "log_balance_3m",
    "complaints_3m",
    "ext_transfers_3m",
    "salary_months_3m",
    "n_products",
    "products_change_3m",
    "logins_mom_change",
    "tenure_months",
    "fee_level",
]
CATEGORICAL = ["age_band", "income_band", "acq_channel", "region"]
# uses future rows; kept only to show the leakage scan catches it
LEAKY = ["months_to_last_row"]
LABEL = "churn_next_3m"

SPLITS = {"train": (3, 12), "valid": (13, 14), "test": (15, 16)}


def snapshots(con, months=None):
    """One row per customer active at the end of snapshot month s; label looks at s+1..s+3."""
    where = "" if months is None else f"WHERE month BETWEEN {months[0]} AND {months[1]}"
    df = con.execute(
        f"""
        SELECT customer_id, month AS snapshot, close_month,
               logins, logins_3m_avg, txn_3m_avg, spend_3m_avg, balance_3m_avg,
               complaints_3m, ext_transfers_3m, salary_months_3m, n_products,
               coalesce(products_change_3m, 0) AS products_change_3m,
               coalesce(logins_mom_change, 0) AS logins_mom_change,
               tenure_months, fee_level, age_band, income_band, acq_channel, region,
               months_to_last_row, churned_this_month, churn_next_3m
        FROM customer_month {where}
        ORDER BY month, customer_id
        """
    ).df()
    # must be on book at the end of the snapshot month
    df = df[~df["churned_this_month"]].drop(columns="churned_this_month")
    df["log_spend_3m"] = np.log1p(df["spend_3m_avg"])
    df["log_balance_3m"] = np.log1p(df["balance_3m_avg"].fillna(df["balance_3m_avg"].median()))
    df["feature_max_month"] = df["snapshot"]
    df["label_start_month"] = df["snapshot"] + 1
    df[LABEL] = df[LABEL].astype(int)
    for c in CATEGORICAL:
        df[c] = df[c].astype("category")
    return df.reset_index(drop=True)


def split(df):
    return {k: df[df["snapshot"].between(*v)] for k, v in SPLITS.items()}


def features(include_leaky=False):
    return NUMERIC + CATEGORICAL + (LEAKY if include_leaky else [])


__all__ = ["snapshots", "split", "features", "NUMERIC", "CATEGORICAL", "LABEL", "SPLITS", "pd"]
