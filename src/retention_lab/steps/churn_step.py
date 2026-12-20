"""Phase 3: churn model training, evaluation and monitoring outputs."""

import joblib
import matplotlib.pyplot as plt
import shap

from ..features.build import LABEL, NUMERIC, features, snapshots, split
from ..models import calibration, churn, monitoring
from ..plots import MUTED, SERIES, save
from ..warehouse import connect
from .common import MODELS, REPORTS, write_json, write_table

OUT = REPORTS / "churn"


def reliability_plot(y, preds, path):
    fig, ax = plt.subplots(figsize=(5.2, 4.4))
    hi = 0
    for (name, p), c in zip(preds.items(), SERIES, strict=False):
        r = calibration.reliability(y, p)
        ax.plot(r["mean_pred"], r["observed"], marker="o", ms=5, color=c, label=name)
        hi = max(hi, r["mean_pred"].max(), r["observed"].max())
    ax.plot([0, hi], [0, hi], ls="--", lw=1, color=MUTED, label="perfect")
    ax.set(
        xlabel="mean predicted 3-month churn", ylabel="observed churn rate", title="Reliability, test months"
    )
    ax.legend()
    save(fig, path)


def lift_plot(tab, path):
    fig, ax = plt.subplots(figsize=(5.6, 3.6))
    ax.bar(tab["decile"], tab["lift"], color=SERIES[0], width=0.7)
    ax.axhline(1, color=MUTED, lw=1, ls="--")
    ax.set(
        xlabel="risk decile (1 = highest score)", ylabel="lift vs base rate", title="Decile lift, logistic"
    )
    ax.set_xticks(tab["decile"])
    for x, v in zip(tab["decile"][:2], tab["lift"][:2], strict=True):
        ax.text(x, v + 0.05, f"{v:.1f}x", ha="center", fontsize=9)
    save(fig, path)


def main():
    con = connect(read_only=True)
    df = snapshots(con, (3, 16))
    s = split(df)
    tr, va, te = s["train"], s["valid"], s["test"]
    y = te[LABEL]

    leak = churn.single_feature_auc(tr, features(include_leaky=True))
    write_table(leak, OUT / "leakage_scan.csv")
    flagged = leak.loc[leak["flag"], "feature"].tolist()
    cols = [c for c in features(include_leaky=True) if c not in flagged]

    lr = churn.fit_logistic(tr, cols)
    MODELS.mkdir(parents=True, exist_ok=True)
    joblib.dump(lr, MODELS / "churn_logistic.joblib")
    gb = churn.fit_lgbm(tr, va, cols)
    p_lr, p_gb = churn.predict(lr, te), churn.predict(gb, te)

    # calibrate on validation months, score on test
    platt = calibration.Platt().fit(churn.predict(lr, va), va[LABEL])
    iso = calibration.Isotonic().fit(churn.predict(gb, va), va[LABEL])
    preds = {"logistic": p_lr, "lightgbm": p_gb, "lightgbm + isotonic": iso.predict(p_gb)}

    metrics = {}
    for k, p in preds.items():
        metrics[k] = churn.scores(y, p) | {"ece": calibration.ece(y, p)}
    metrics["logistic + platt"] = churn.scores(y, platt.predict(p_lr)) | {
        "ece": calibration.ece(y, platt.predict(p_lr))
    }
    lift_lr, lift_gb = churn.decile_table(y, p_lr), churn.decile_table(y, p_gb)
    write_table(lift_lr, OUT / "decile_lift_logistic.csv")
    write_table(lift_gb, OUT / "decile_lift_lightgbm.csv")
    write_table(churn.odds_ratios(lr), OUT / "odds_ratios.csv")

    stab = churn.coefficient_stability(df, [(3, 6), (6, 9), (9, 12), (12, 16)], cols)
    stab["max_minus_min"] = stab.max(axis=1) - stab.min(axis=1)
    write_table(stab.reset_index(), OUT / "coef_stability.csv")
    sub = tr.sample(min(150_000, len(tr)), random_state=0)
    drop = churn.drop_column_importance(sub, va.sample(min(100_000, len(va)), random_state=0), cols)
    write_table(drop, OUT / "drop_column_importance.csv")

    te_scored = te.assign(score=p_lr)
    tr_scored = tr.assign(score=churn.predict(lr, tr))
    psi = monitoring.psi_report(tr_scored, te_scored, ["score"] + NUMERIC)
    write_table(psi, OUT / "psi.csv")

    reliability_plot(y, preds, OUT / "reliability.png")
    lift_plot(lift_lr, OUT / "decile_lift.png")

    xs = te[cols].sample(min(5000, len(te)), random_state=0)
    sv = shap.TreeExplainer(gb).shap_values(xs)
    sv = sv[1] if isinstance(sv, list) else sv
    plt.figure()
    shap.summary_plot(sv, xs, show=False, max_display=12)
    save(plt.gcf(), OUT / "shap_summary.png")

    write_json(
        {
            "rows": {k: len(v) for k, v in s.items()},
            "base_rate": {k: float(v[LABEL].mean()) for k, v in s.items()},
            "features": cols,
            "dropped_by_leakage_scan": flagged,
            "metrics_test": metrics,
            "top_decile_lift": {"logistic": lift_lr["lift"].iloc[0], "lightgbm": lift_gb["lift"].iloc[0]},
            "top2_decile_capture": {
                "logistic": lift_lr["cum_capture"].iloc[1],
                "lightgbm": lift_gb["cum_capture"].iloc[1],
            },
            "lgbm_best_iteration": gb.best_iteration_,
            "score_psi": float(psi.loc[psi["variable"] == "score", "psi"].iloc[0]),
            "max_feature_psi": float(psi.loc[psi["variable"] != "score", "psi"].max()),
        },
        "churn",
    )
    return lr


if __name__ == "__main__":
    main()
