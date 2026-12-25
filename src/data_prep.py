"""Merge lab (exercise+calories) and gym datasets into one shared-schema table."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.config import (CALORIES_CSV, EXERCISE_CSV, FIGURES_DIR, GYM_CSV,
                        PROCESSED_DIR, REPORTS_DIR)

COLS = ["Age", "Gender", "Height_cm", "Weight_kg", "Duration_min", "Heart_Rate", "Calories", "source"]
NUMERIC = [c for c in COLS if c not in ("Gender", "source")]

# (original column, shared column, conversion) per source
MAPPING = {
    "lab": [
        ("Age", "Age", "none"),
        ("Gender", "Gender", "lowercase"),
        ("Height", "Height_cm", "none (already cm)"),
        ("Weight", "Weight_kg", "none (already kg)"),
        ("Duration", "Duration_min", "none (already min)"),
        ("Heart_Rate", "Heart_Rate", "none (bpm)"),
        ("Calories (calories.csv)", "Calories", "none (kcal)"),
    ],
    "gym": [
        ("Age", "Age", "none"),
        ("Gender", "Gender", "lowercase"),
        ("Height (m)", "Height_cm", "x 100"),
        ("Weight (kg)", "Weight_kg", "none"),
        ("Session_Duration (hours)", "Duration_min", "x 60"),
        ("Avg_BPM", "Heart_Rate", "none (bpm)"),
        ("Calories_Burned", "Calories", "none (kcal)"),
    ],
}


def load_lab():
    ex, cal = pd.read_csv(EXERCISE_CSV), pd.read_csv(CALORIES_CSV)
    df = ex.merge(cal, on="User_ID", how="inner")
    print(f"[lab] exercise={len(ex)}, calories={len(cal)}, inner join on User_ID={len(df)}")
    return df


def load_gym():
    df = pd.read_csv(GYM_CSV)
    print(f"[gym] {len(df)} rows; columns: {list(df.columns)}")
    return df


def to_shared(df, source):
    if source == "lab":
        out = pd.DataFrame({
            "Age": df["Age"], "Gender": df["Gender"], "Height_cm": df["Height"],
            "Weight_kg": df["Weight"], "Duration_min": df["Duration"],
            "Heart_Rate": df["Heart_Rate"], "Calories": df["Calories"],
        })
    else:
        out = pd.DataFrame({
            "Age": df["Age"], "Gender": df["Gender"], "Height_cm": df["Height (m)"] * 100,
            "Weight_kg": df["Weight (kg)"], "Duration_min": df["Session_Duration (hours)"] * 60,
            "Heart_Rate": df["Avg_BPM"], "Calories": df["Calories_Burned"],
        })
    out["Gender"] = out["Gender"].str.strip().str.lower()
    out["source"] = source
    return out


def clean(raw, source):
    """Return cleaned shared-schema frame and a list of (step, rows removed, rows left)."""
    steps = [("loaded", 0, len(raw))]
    df = raw.drop_duplicates()  # exact duplicates on the full source row
    steps.append(("exact duplicates", len(raw) - len(df), len(df)))
    df = to_shared(df, source)
    n = len(df)
    df = df.dropna()
    steps.append(("nulls", n - len(df), len(df)))
    n = len(df)
    ok = (df["Height_cm"].between(100, 230) & df["Heart_Rate"].between(40, 220)
          & (df["Calories"] > 0) & (df["Duration_min"] > 0) & df["Gender"].isin(["male", "female"]))
    df = df[ok]
    steps.append(("impossible values", n - len(df), len(df)))
    for step, removed, left in steps[1:]:
        print(f"[{source}] {step}: removed {removed}, {left} left")
    return df, steps


def write_report(merged, steps):
    lines = ["# BurnSmart merge report", "",
             "Two sources merged into one table: **lab** (exercise.csv + calories.csv, joined on User_ID) "
             "and **gym** (gym_members_exercise_tracking.csv).", "",
             "## Rows per source", "",
             "| Step | Lab removed | Lab rows | Gym removed | Gym rows |", "|---|---|---|---|---|"]
    for (name, lr, ll), (_, gr, gl) in zip(steps["lab"], steps["gym"]):
        lines.append(f"| {name} | {lr} | {ll} | {gr} | {gl} |")
    lines.append(f"| **final merged** | | | | **{len(merged)} total** |")
    lines += ["", "Impossible = height outside 100–230 cm, heart rate outside 40–220 bpm, "
              "calories ≤ 0, duration ≤ 0, or gender not male/female.", "",
              "## Column mapping", "",
              "| Shared column | Lab original | Lab conversion | Gym original | Gym conversion |",
              "|---|---|---|---|---|"]
    for (lo, shared, lc), (go, _, gc) in zip(MAPPING["lab"], MAPPING["gym"]):
        lines.append(f"| {shared} | {lo} | {lc} | {go} | {gc} |")
    lines.append("| source | — | constant `lab` | — | constant `gym` |")
    lines += ["", "Dropped (not shared): User_ID, Body_Temp (lab); Max_BPM, Resting_BPM, Workout_Type, "
              "Fat_Percentage, Water_Intake, Workout_Frequency, Experience_Level, BMI (gym).", "",
              "## Numeric summary by source (min / mean / max)", "",
              "| Column | Lab | Gym |", "|---|---|---|"]
    stats = merged.groupby("source")[NUMERIC].agg(["min", "mean", "max"])
    for c in NUMERIC:
        cell = lambda s: " / ".join(f"{stats.loc[s, (c, a)]:.1f}" for a in ("min", "mean", "max"))
        lines.append(f"| {c} | {cell('lab')} | {cell('gym')} |")
    g = merged.groupby(["source", "Gender"]).size().unstack(fill_value=0)
    lines += ["", "## Gender counts", "", "| Source | female | male |", "|---|---|---|"]
    for s in g.index:
        lines.append(f"| {s} | {g.loc[s, 'female']} | {g.loc[s, 'male']} |")
    lines += ["", "![Calories by source](figures/calories_by_source.png)", ""]
    (REPORTS_DIR / "merge_report.md").write_text("\n".join(lines))


def plot(merged):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (src, color) in zip(axes, [("lab", "#4C72B0"), ("gym", "#DD8452")]):
        cal = merged.loc[merged["source"] == src, "Calories"]
        ax.hist(cal, bins=40, color=color, edgecolor="white")
        ax.axvline(cal.mean(), color="black", ls="--", lw=1, label=f"mean {cal.mean():.0f}")
        ax.set(title=f"{src} (n={len(cal)})", xlabel="Calories burned (kcal)", ylabel="Sessions")
        ax.legend()
    fig.suptitle("Calories distribution per source (separate x-axes)")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "calories_by_source.png", dpi=150)
    plt.close(fig)


def main():
    lab, lab_steps = clean(load_lab(), "lab")
    gym, gym_steps = clean(load_gym(), "gym")
    merged = pd.concat([lab, gym], ignore_index=True)[COLS]
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    merged.to_csv(PROCESSED_DIR / "merged.csv", index=False)
    write_report(merged, {"lab": lab_steps, "gym": gym_steps})
    plot(merged)
    print(f"\nmerged: {len(merged)} rows x {merged.shape[1]} cols -> {PROCESSED_DIR / 'merged.csv'}")
    print(merged.groupby("source")[NUMERIC].mean().round(1).to_string())


if __name__ == "__main__":
    main()
