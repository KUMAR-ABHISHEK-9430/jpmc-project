"""Analysis frames pulled from the warehouse."""

import joblib
import pandas as pd

from ..features.build import snapshots
from .common import MODELS


def score_month(con, month):
    """Churn score at the end of `month` from the saved logistic model."""
    snap = snapshots(con, (month, month))
    m = joblib.load(MODELS / "churn_logistic.joblib")
    snap["risk_score"] = m.predict_proba(snap[m.cols_])[:, 1]
    return snap


def experiment_frame(con, cfg):
    o = cfg["offer"]
    m0, m1 = o["month"], o["month"] + o["window"] - 1
    df = con.execute(
        f"""
        SELECT o.customer_id, o.arm = 'treatment' AS treated, o.accepted,
               coalesce(cl.close_month BETWEEN {m0} AND {m1}, FALSE)::INT AS churn_3m,
               coalesce(cp.complaints, 0) AS complaints,
               post.n_products AS products_m{m1}, post.balance AS balance_m{m1}
        FROM stg_offer_assignment o
        LEFT JOIN stg_closures cl USING (customer_id)
        LEFT JOIN (
            SELECT customer_id, sum(complaints) AS complaints FROM stg_activity
            WHERE month BETWEEN {m0} AND {m1} GROUP BY 1
        ) cp USING (customer_id)
        LEFT JOIN customer_month post ON post.customer_id = o.customer_id AND post.month = {m1}
        ORDER BY o.customer_id
        """
    ).df()
    pre = score_month(con, m0 - 1)[
        [
            "customer_id",
            "risk_score",
            "logins_3m_avg",
            "txn_3m_avg",
            "balance_3m_avg",
            "income_band",
            "tenure_months",
            "region",
            "n_products",
        ]
    ].rename(columns={"n_products": "products_pre"})
    df = df.merge(pre, on="customer_id", how="left")
    df["tenure_band"] = pd.cut(df["tenure_months"], [5, 12, 36, 1000], labels=["6-12m", "1-3y", "3y+"])
    df["risk_decile"] = 10 - pd.qcut(df["risk_score"].rank(method="first"), 10, labels=False)
    return df
