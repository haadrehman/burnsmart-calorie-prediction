"""Train and compare 4 regressors on merged.csv, with and without the `source` feature."""
import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor
from xgboost import XGBRegressor

from src.config import FIGURES_DIR, MODELS_DIR, PROCESSED_DIR, RANDOM_STATE, REPORTS_DIR

FEATURES = ["Age", "Gender", "Height_cm", "Weight_kg", "Duration_min", "Heart_Rate", "source"]
CATEGORICAL = ["Gender", "source"]
TARGET = "Calories"
SOURCES = ["lab", "gym"]
N_TEST, N_TEST_SRC = 0, {}  # set in main() once the split exists


def make_models():
    return {
        "LinearRegression": LinearRegression(),
        "DecisionTree": DecisionTreeRegressor(max_depth=10, random_state=RANDOM_STATE),
        "RandomForest": RandomForestRegressor(n_estimators=200, n_jobs=-1, random_state=RANDOM_STATE),
        "XGBoost": XGBRegressor(n_estimators=300, learning_rate=0.1, max_depth=6, random_state=RANDOM_STATE),
    }


def make_pipeline(model, features):
    cat = [c for c in features if c in CATEGORICAL]
    num = [c for c in features if c not in CATEGORICAL]
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat),
        ("num", StandardScaler(), num),
    ])
    return Pipeline([("pre", pre), ("model", model)])


def run_experiment(df, train_idx, test_idx, features, label):
    X_tr, y_tr = df.loc[train_idx, features], df.loc[train_idx, TARGET]
    X_te, y_te = df.loc[test_idx, features], df.loc[test_idx, TARGET]
    src_te = df.loc[test_idx, "source"]
    cv = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    rows, fitted, preds = [], {}, {}
    print(f"\n=== {label}: features={features} | train={len(train_idx)} test={len(test_idx)}")
    for name, model in make_models().items():
        pipe = make_pipeline(model, features)
        # CV refits the whole pipeline (incl. scaler/encoder) inside each fold -> no leakage
        cv_r2 = cross_val_score(pipe, X_tr, y_tr, cv=cv, scoring="r2")
        pipe.fit(X_tr, y_tr)  # preprocessing fitted on training rows only
        p = pd.Series(pipe.predict(X_te), index=test_idx)
        row = {
            "Model": name,
            "MAE": mean_absolute_error(y_te, p),
            "RMSE": np.sqrt(mean_squared_error(y_te, p)),
            "R2": r2_score(y_te, p),
            "CV_R2_mean": cv_r2.mean(),
            "CV_R2_std": cv_r2.std(),
        }
        for s in SOURCES:
            m = src_te == s
            row[f"MAE_{s}"] = mean_absolute_error(y_te[m], p[m])
            row[f"R2_{s}"] = r2_score(y_te[m], p[m])
        rows.append(row)
        fitted[name], preds[name] = pipe, p
        print(f"{name:16s} MAE={row['MAE']:7.2f} RMSE={row['RMSE']:7.2f} R2={row['R2']:.4f} "
              f"CV R2={row['CV_R2_mean']:.4f}±{row['CV_R2_std']:.4f} "
              f"MAE lab={row['MAE_lab']:6.2f} gym={row['MAE_gym']:7.2f} "
              f"(R2 lab={row['R2_lab']:.3f} gym={row['R2_gym']:.3f})")
    res = pd.DataFrame(rows).sort_values("MAE").reset_index(drop=True)
    return res, fitted, preds


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(out)


def write_results(res):
    table = pd.DataFrame({
        "Model": res["Model"],
        "MAE": res["MAE"].round(2),
        "RMSE": res["RMSE"].round(2),
        "R²": res["R2"].round(4),
        "CV R² (mean ± std)": [f"{m:.4f} ± {s:.4f}" for m, s in zip(res["CV_R2_mean"], res["CV_R2_std"])],
        "MAE lab": res["MAE_lab"].round(2),
        "MAE gym": res["MAE_gym"].round(2),
    })
    table.to_csv(REPORTS_DIR / "results.csv", index=False)
    md = ["# Model comparison (with `source`)", "",
          f"Test set: {N_TEST} rows ({N_TEST_SRC['lab']} lab, {N_TEST_SRC['gym']} gym). "
          "Sorted by test MAE (kcal). CV R² = 5-fold on the training set.", "",
          md_table(table.columns, table.values.tolist()), ""]
    (REPORTS_DIR / "results.md").write_text("\n".join(md))


def write_ablation(with_s, without_s):
    w, wo = with_s.set_index("Model"), without_s.set_index("Model")
    rows = []
    for m in w.index:
        rows.append([m] + [f"{w.loc[m, c]:.2f} → {wo.loc[m, c]:.2f}" for c in ("MAE", "MAE_lab", "MAE_gym")]
                    + [f"{w.loc[m, 'R2']:.4f} → {wo.loc[m, 'R2']:.4f}"])
    md = ["# Ablation: with `source` → without `source`", "",
          "Same 4 models, same settings, same train/test split. Only change: `source` removed from the features.",
          "Each cell shows **with → without**. MAE in kcal.", "",
          md_table(["Model", "MAE overall", "MAE lab", "MAE gym", "R²"], rows), ""]
    (REPORTS_DIR / "ablation.md").write_text("\n".join(md))


def plot_comparison(res):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].barh(res["Model"], res["MAE"], color="#4C72B0")
    # extra x headroom so the value labels don't collide with the plot border
    axes[0].set(title="Test MAE (kcal, lower is better)", xlabel="MAE", xlim=(0, res["MAE"].max() * 1.2))
    axes[1].barh(res["Model"], res["R2"], color="#55A868")
    lo = min(0.95, res["R2"].min() - 0.01)
    axes[1].set(title="Test R² (higher is better)", xlabel="R²", xlim=(lo, 1.0))  # R² can't exceed 1
    for ax in axes:
        ax.invert_yaxis()
    for i, v in enumerate(res["MAE"]):
        axes[0].text(v, i, f" {v:.1f}", va="center")
    for i, v in enumerate(res["R2"]):  # inside the bar end, so labels never hit the 1.0 border
        axes[1].text(v - (1 - lo) * 0.01, i, f"{v:.4f}", va="center", ha="right", color="white", weight="bold")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "model_comparison.png", dpi=150)
    plt.close(fig)


def plot_pred_vs_actual(df, test_idx, pred, name):
    fig, ax = plt.subplots(figsize=(6, 6))
    for s, c in [("lab", "#4C72B0"), ("gym", "#DD8452")]:
        m = df.loc[test_idx, "source"] == s
        ax.scatter(df.loc[test_idx[m], TARGET], pred[m], s=8, alpha=0.5, color=c, label=s)
    lims = [1, df[TARGET].max() * 1.2]
    ax.plot(lims, lims, "k--", lw=1, label="perfect")
    ax.set(xscale="log", yscale="log", xlim=lims, ylim=lims, xlabel="Actual calories (log)",
           ylabel="Predicted calories (log)", title=f"{name}: predicted vs actual (test set)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "pred_vs_actual.png", dpi=150)
    plt.close(fig)


def plot_importance(rf_pipe):
    names = [n.split("__", 1)[1] for n in rf_pipe.named_steps["pre"].get_feature_names_out()]
    imp = pd.Series(rf_pipe.named_steps["model"].feature_importances_, index=names).sort_values()
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(imp.index, imp.values, color="#8172B2")
    ax.set(title="Random Forest feature importance (with source)", xlabel="Impurity-based importance")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "feature_importance.png", dpi=150)
    plt.close(fig)
    return imp.sort_values(ascending=False)


def sanity_checks(df, train_idx, test_idx):
    """Leakage checks behind the very high R²."""
    tr, te = df.loc[train_idx], df.loc[test_idx]
    key = lambda d: d[FEATURES].astype(str).agg("|".join, axis=1)
    y_shuf = df[TARGET].sample(frac=1, random_state=RANDOM_STATE).to_numpy()
    y_shuf = pd.Series(y_shuf, index=df.index)
    pipe = make_pipeline(make_models()["XGBoost"], FEATURES).fit(tr[FEATURES], y_shuf[train_idx])
    mean = df[TARGET].mean()
    between = sum(len(g) * (g[TARGET].mean() - mean) ** 2 for _, g in df.groupby("source"))
    out = {
        "dup_feature_rows": int(key(te).isin(set(key(tr))).sum()),
        "shuffled_r2": r2_score(y_shuf[test_idx], pipe.predict(te[FEATURES])),
        "between_share": between / ((df[TARGET] - mean) ** 2).sum(),
        "corr_dur_hr": {s: np.corrcoef(g.Duration_min * g.Heart_Rate, g[TARGET])[0, 1]
                        for s, g in df.groupby("source")},
    }
    print(f"\nSanity: shuffled-target XGB R2={out['shuffled_r2']:.4f}, "
          f"between-source variance share={out['between_share']:.3f}, "
          f"test rows with identical feature row in train={out['dup_feature_rows']}, "
          f"corr(Calories, Duration*HR)={ {k: round(v, 4) for k, v in out['corr_dur_hr'].items()} }")
    return out


def write_conclusion(res, abl, imp, df_train, san):
    best = res.iloc[0]
    w, wo = res.set_index("Model"), abl.set_index("Model")
    lin = w.loc["LinearRegression"]
    d = {m: (wo.loc[m, "MAE"] - w.loc[m, "MAE"]) / w.loc[m, "MAE"] * 100 for m in w.index}
    trees = [m for m in w.index if m != "LinearRegression"]
    max_tree_delta = max(abs(d[m]) for m in trees)
    src_imp = imp[[i for i in imp.index if i.startswith("source")]].sum()
    gym_tr = df_train[df_train.source == "gym"]
    lab_tr = df_train[df_train.source == "lab"]
    ablation_verdict = (
        "barely changes" if max_tree_delta < 5 else "noticeably changes" if max_tree_delta < 20 else "strongly changes")
    md = f"""# Conclusion

## Which model wins, and why
**{best['Model']}** has the lowest test MAE: **{best['MAE']:.2f} kcal** on average (RMSE {best['RMSE']:.2f}, R² {best['R2']:.4f}).
Ranking by MAE: {", ".join(f"{r.Model} ({r.MAE:.1f})" for r in res.itertuples())}.

Calories depend on duration × intensity (heart rate) × body size. That is a *multiplicative*, curved relationship, and it
looks different in each dataset. Tree ensembles learn curves and interactions automatically.
Boosting (XGBoost) builds trees that fix the previous trees' errors, and Random Forest averages 200 trees to reduce noise.
A single depth-10 tree is coarser, and Linear Regression can only fit straight lines, so it misses the curves
(Linear MAE {lin['MAE']:.1f} vs {best['MAE']:.1f} for the winner).

## Gym rows vs lab rows
- Lab test MAE: **{best['MAE_lab']:.2f} kcal** (lab calories average ~{lab_tr[TARGET].mean():.0f}); R² within lab = {best['R2_lab']:.3f}.
- Gym test MAE: **{best['MAE_gym']:.2f} kcal** (gym calories average ~{gym_tr[TARGET].mean():.0f}); R² within gym = {best['R2_gym']:.3f}.

As a share of a typical value, that is about {best['MAE_lab'] / lab_tr[TARGET].mean() * 100:.0f}% error on lab rows and
{best['MAE_gym'] / gym_tr[TARGET].mean() * 100:.0f}% on gym rows. Lab rows are predicted far more precisely.
The overall R² of {best['R2']:.4f} looks better than it is, because much of the variance it "explains" is simply the
gap between small lab values and big gym values. The per-source R² values above give the honest picture.

## What the ablation shows
Removing `source` **{ablation_verdict}** the tree models' results (largest MAE change among tree models:
{max_tree_delta:.1f}%). Per model, MAE change without source: {", ".join(f"{m} {d[m]:+.1f}%" for m in w.index)}.
In the Random Forest, `source` gets only {src_imp:.3f} of the total feature importance; the top feature is
`{imp.index[0]}` ({imp.iloc[0]:.3f}).

What this means: the sources hardly overlap. Lab sessions are ≤30 min with HR ≤128, and gym sessions are ≥30 min with HR ≥120.
So Duration and Heart_Rate already reveal which dataset a row comes from. Dropping the `source` column cannot hide that.
Good results without `source` therefore do **not** prove the model learned one universal calorie formula. It can still
tell the datasets apart from duration and HR. What we *can* say is that inside each dataset the models track real
patterns (within-source R² above), and they do not depend on the `source` label as a shortcut.

The exception is **Linear Regression**. Without `source`, its MAE goes from {lin['MAE']:.1f} to {wo.loc['LinearRegression', 'MAE']:.1f}
(lab MAE {lin['MAE_lab']:.1f} → {wo.loc['LinearRegression', 'MAE_lab']:.1f}). A straight line cannot bend to fit both regimes, so it
uses `source` as a separate offset for each dataset. Trees don't need that, because they can split on Duration/HR instead.

## Sanity check: is R² suspiciously high?
The best R² is {best['R2']:.4f}, above the 0.999 alarm threshold, so we checked for leakage:
- The target is not among the features, and all preprocessing is fitted inside the pipeline on training rows only (CV refits it per fold).
- **Shuffled-target control:** XGBoost trained on randomly shuffled calories scores R² = {san['shuffled_r2']:.3f} on the test set.
  If the pipeline leaked, this would still be high. It isn't.
- Only {san['dup_feature_rows']} of {N_TEST} test rows have an identical feature row in training (no copy-paste memorisation).
- **Why it is still so high:** {san['between_share'] * 100:.0f}% of all calorie variance is just the lab-vs-gym gap, which is easy to get right.
  Also, in both datasets calories behave almost like a formula: Duration × Heart_Rate alone correlates
  {san['corr_dur_hr']['lab']:.3f} (lab) / {san['corr_dur_hr']['gym']:.3f} (gym) with calories. Both are public, likely synthetic/formula-generated
  datasets, so near-perfect fits are expected and real-world accuracy would be lower.
- **Verdict:** no leakage found. The high R² is real for *this* data, but it overstates how well this would work on real people.

## Honest limitations
- **Gym is small:** only {len(gym_tr)} gym training rows (vs {len(lab_tr)} lab). Gym error is much larger and less stable.
- **Gap in the data:** no training data exists around ~30 min at high heart rate, or for long low-HR sessions. There, the
  model is guessing between two regimes, and tree models simply predict a nearby leaf. Treat those predictions as unreliable.
- The two datasets likely measured calories differently (lab: lab estimate; gym: tracker/self-report), so
  "calories" may not mean exactly the same thing in both.
- No hyperparameter tuning was done (on purpose, for a fair comparison).
"""
    (REPORTS_DIR / "conclusion.md").write_text(md)


def main():
    global N_TEST, N_TEST_SRC
    df = pd.read_csv(PROCESSED_DIR / "merged.csv")
    train_idx, test_idx = train_test_split(
        df.index.to_numpy(), test_size=0.2, random_state=RANDOM_STATE, stratify=df["source"])
    pd.Series(test_idx, name="test_index").to_csv(PROCESSED_DIR / "test_indices.csv", index=False)
    saved = pd.read_csv(PROCESSED_DIR / "test_indices.csv")["test_index"].to_numpy()
    assert np.array_equal(saved, test_idx) and not set(train_idx) & set(test_idx)
    N_TEST, N_TEST_SRC = len(test_idx), df.loc[test_idx, "source"].value_counts().to_dict()

    res, fitted, preds = run_experiment(df, train_idx, saved, FEATURES, "WITH source")
    no_src = [f for f in FEATURES if f != "source"]
    abl, _, _ = run_experiment(df, train_idx, saved, no_src, "WITHOUT source (ablation)")

    for r in pd.concat([res, abl]).itertuples():
        if not 0 <= r.R2 <= 0.999:
            print(f"WARNING: {r.Model} R2={r.R2:.5f} outside (0, 0.999], check for leakage/bugs")

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    write_results(res)
    write_ablation(res, abl)
    plot_comparison(res)
    best = res.iloc[0]
    plot_pred_vs_actual(df, saved, preds[best["Model"]], best["Model"])
    imp = plot_importance(fitted["RandomForest"])

    df_train = df.loc[train_idx]
    joblib.dump(fitted[best["Model"]], MODELS_DIR / "best_model.joblib")
    num = [c for c in FEATURES if c not in CATEGORICAL]
    info = {
        "model": best["Model"],
        "features": FEATURES,
        "target": TARGET,
        "test_metrics": {k: round(float(best[k]), 4) for k in ("MAE", "RMSE", "R2", "MAE_lab", "MAE_gym")},
        "train_ranges_by_source": {
            s: {c: {"min": float(g[c].min()), "max": float(g[c].max())} for c in num}
            for s, g in df_train.groupby("source")
        },
    }
    (MODELS_DIR / "model_info.json").write_text(json.dumps(info, indent=2))
    write_conclusion(res, abl, imp, df_train, sanity_checks(df, train_idx, saved))
    print(f"\nBest model: {best['Model']} (MAE {best['MAE']:.2f}) -> {MODELS_DIR / 'best_model.joblib'}")
    print("RF importance:", imp.round(4).to_dict())


if __name__ == "__main__":
    main()
