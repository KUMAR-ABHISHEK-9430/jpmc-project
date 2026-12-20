"""Monthly churn hazard."""

import numpy as np


def seasonality(month):
    # peaks in Jan (month 0) and dips mid-year
    return np.cos(2 * np.pi * month / 12)


def hazard_logit(h, s, month, fee, tenure):
    """Logit of monthly churn probability before interventions."""
    return (
        h["b0"]
        + h["engagement"] * s["eng_t"]
        + h["extra_products"] * (s["n_products"] - 1)
        + h["salary_credit"] * s["salary"]
        + h["price_x_fee"] * s["price_sens"] * fee
        + h["complaints_3m"] * np.minimum(s["complaints_3m"], 3)
        + h["new_customer"] * (tenure < 6)
        + h["seasonality"] * seasonality(month)
    )
