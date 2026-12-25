# BurnSmart

CS 245 ML Lab project. Goal: predict calories burned during exercise (regression).

## Layout
- `data/raw/` — original CSVs (exercise.csv, calories.csv, gym_members_exercise_tracking.csv)
- `data/processed/` — cleaned/derived data
- `src/` — Python package; `src/config.py` holds all paths and `RANDOM_STATE`
- `models/` — trained models (`*.joblib`, gitignored)
- `reports/figures/` — plots
- `app/` — Streamlit app
- `archive/` — original download (gitignored)

## Rules
- Never edit `data/raw`. Write derived data to `data/processed`.
- All randomness uses `RANDOM_STATE` from `src/config.py`.
- Import paths from `src/config.py`; don't hardcode them.
- Run scripts as `.venv/bin/python -m src.<module>` from the project root.
