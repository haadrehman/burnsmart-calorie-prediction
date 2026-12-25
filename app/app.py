"""BurnSmart Streamlit frontend. Run: .venv/bin/streamlit run app/app.py"""
import json
import re
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # project root, so `src` imports
from src.config import FIGURES_DIR, MODELS_DIR, REPORTS_DIR  # noqa: E402

MODEL_PATH, INFO_PATH = MODELS_DIR / "best_model.joblib", MODELS_DIR / "model_info.json"
SESSION_TYPES = {"Short cardio session (lab data)": "lab", "Gym session": "gym"}
# (feature, label, step, is_int)
INPUTS = [
    ("Age", "Age", 1, True),
    ("Height_cm", "Height (cm)", 1.0, False),
    ("Weight_kg", "Weight (kg)", 0.5, False),
    ("Duration_min", "Workout duration (min)", 1.0, False),
    ("Heart_Rate", "Average heart rate (bpm)", 1, True),
]

st.set_page_config(page_title="BurnSmart", page_icon="🔥", layout="wide")


@st.cache_resource
def load_model():
    # joblib unpickles; safe here because best_model.joblib is produced locally by src.train
    return joblib.load(MODEL_PATH), json.loads(INFO_PATH.read_text())


def show_md(path):
    """Render a report, dropping its H1 title and markdown image links (images are shown with st.image)."""
    if not path.exists():
        st.warning(f"Missing {path.relative_to(REPORTS_DIR.parent)}. Run `.venv/bin/python -m src.train` first.")
        return
    text = re.sub(r"^# .*\n", "", path.read_text(), count=1)
    text = re.sub(r"^## ", "#### ", text, flags=re.M)  # keep report headings below st.subheader
    st.markdown(re.sub(r"!\[.*?\]\(.*?\)", "", text))


def show_image(name, where=st):
    p = FIGURES_DIR / name
    # if/else statement, not a ternary: Streamlit "magic" would st.write() a bare expression's return value
    if p.exists():
        where.image(str(p), width="stretch")
    else:
        where.warning(f"Missing figure {name}")


st.title("BurnSmart: Calorie Burn Predictor")
st.write("Predicts calories burned in a workout using a model trained on two merged public datasets.")

if not (MODEL_PATH.exists() and INFO_PATH.exists()):
    st.error("Run `.venv/bin/python -m src.train` first")
    st.stop()
model, info = load_model()

tab_pred, tab_models, tab_data = st.tabs(["Predict", "Model comparison", "About the data"])

with tab_pred:
    source = SESSION_TYPES[st.radio("Session type", list(SESSION_TYPES), horizontal=True)]
    ranges = info["train_ranges_by_source"][source]
    st.caption("Slider ranges match what the model saw for this session type in training.")
    left, right = st.columns(2)
    with left:
        row = {"Gender": st.selectbox("Gender", ["male", "female"])}
    for i, (feat, label, step, is_int) in enumerate(INPUTS):
        lo, hi = ranges[feat]["min"], ranges[feat]["max"]
        cast = int if is_int else float
        lo, hi = cast(lo), cast(hi)
        mid = cast(round((lo + hi) / 2))
        # key includes source so switching session type rebuilds sliders with the new range/default
        with (left if i < 2 else right):
            row[feat] = st.slider(label, lo, hi, mid, step=cast(step), key=f"{feat}_{source}",
                                  format="%d" if is_int else ("%.1f" if step < 1 else "%.0f"))
    row["source"] = source

    if st.button("Predict", type="primary"):
        X = pd.DataFrame([row])[info["features"]]
        kcal = max(0.0, float(model.predict(X)[0]))
        st.metric("Estimated calories burned", f"≈ {kcal:.0f} kcal")
        st.caption(f"Model: {info['model']}")
        if 25 <= row["Duration_min"] <= 35:
            st.info("Few training examples exist around ~30 min, so this prediction is less certain.")

with tab_models:
    st.subheader("Test-set results (with `source`)")
    results = REPORTS_DIR / "results.csv"
    if results.exists():
        # R² kept at 4 decimals: at 2 decimals 0.9994 and 0.9980 both show as "1" and hide the ranking
        df = pd.read_csv(results)
        r2 = df["R²"].map("{:.4f}".format)
        st.dataframe(df.round(2).assign(**{"R²": r2}), hide_index=True)
    show_image("model_comparison.png")
    show_image("pred_vs_actual.png", st.columns([1, 2, 1])[1])
    st.subheader("Ablation: with vs without source")
    show_md(REPORTS_DIR / "ablation.md")
    st.subheader("Conclusion")
    show_md(REPORTS_DIR / "conclusion.md")

with tab_data:
    st.subheader("How the two datasets were merged")
    show_md(REPORTS_DIR / "merge_report.md")
    show_image("calories_by_source.png")
    show_image("feature_importance.png", st.columns([1, 2, 1])[1])
    st.subheader("Sources")
    st.markdown(
        "- Lab data (exercise + calories): https://www.kaggle.com/datasets/fmendes/fmendesdat263xdemos\n"
        "- Gym data: https://www.kaggle.com/datasets/valakhorasani/gym-members-exercise-dataset"
    )
