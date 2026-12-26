# BurnSmart: Predicting Calories Burned During Exercise

**Team:** M.Faiq Abdullah (510682), M.Haad Rehman (501714)
**Course:** CS 245 Machine Learning Lab, NUST
**GitHub:** https://github.com/haadrehman/burnsmart-calorie-prediction

## Problem

Fitness apps and gym machines show a calorie number, but it is often a rough guess that ignores heart rate or body size.
BurnSmart predicts calories burned in a workout from age, gender, height, weight, duration and average heart rate.

**Task type:** regression (the target, `Calories`, is a number in kcal).

## Datasets

| Name in this project | Source | Rows |
|---|---|---|
| **lab**: `exercise.csv` + `calories.csv` | https://www.kaggle.com/datasets/fmendes/fmendesdat263xdemos | 15,000 |
| **gym**: `gym_members_exercise_tracking.csv` | https://www.kaggle.com/datasets/valakhorasani/gym-members-exercise-dataset | 973 |

## Data & licenses

- **Gym Members Exercise Dataset** (`gym_members_exercise_tracking.csv`): by vala khorasani, licensed under Apache 2.0, https://www.kaggle.com/datasets/valakhorasani/gym-members-exercise-dataset. **Included** in `data/raw/`, with its license in [data/raw/LICENSE-gym-dataset.txt](data/raw/LICENSE-gym-dataset.txt).
- **fmendes-DAT263x-demos** (`exercise.csv`, `calories.csv`): by Fernando Fernandez (fmendes). No license is stated on Kaggle, so these files are **not included** in this repository. To get them:
  1. Download the dataset from https://www.kaggle.com/datasets/fmendes/fmendesdat263xdemos
  2. Put `exercise.csv` and `calories.csv` in `data/raw/`
  3. Run the pipeline (see [How to run](#how-to-run))

`data/processed/merged.csv` is built from both datasets, so it is not included either; `src.data_prep` recreates it.

The code in this repository is MIT-licensed (see [LICENSE](LICENSE)). The MIT license covers the code only, not the datasets.

## How the merge works

`src/data_prep.py` builds one table from both sources:

1. **Lab:** `exercise.csv` and `calories.csv` are inner-joined on `User_ID` (15,000 rows, no rows lost).
2. **Gym:** columns are renamed and converted to the lab's units:

| Shared column | Lab original | Gym original | Gym conversion |
|---|---|---|---|
| Age | Age | Age | none |
| Gender | Gender | Gender | lowercase (both sources) |
| Height_cm | Height | Height (m) | × 100 |
| Weight_kg | Weight | Weight (kg) | none |
| Duration_min | Duration | Session_Duration (hours) | × 60 |
| Heart_Rate | Heart_Rate | Avg_BPM | none |
| Calories | Calories | Calories_Burned | none |
| source | constant `lab` | constant `gym` | — |

3. Columns that are not shared are dropped: User_ID and Body_Temp (lab); Max_BPM, Resting_BPM, Workout_Type, Fat_Percentage, Water_Intake, Workout_Frequency, Experience_Level and BMI (gym).
4. Cleaning drops exact duplicates, nulls and impossible values (height outside 100–230 cm, heart rate outside 40–220 bpm, calories ≤ 0, duration ≤ 0). **0 rows were removed** from either source.

Result: `data/processed/merged.csv` with **8 columns and 15,973 rows** (15,000 lab + 973 gym).
The two sources barely overlap: lab sessions run 1–30 min at 67–128 bpm, gym sessions run 30–120 min at 120–169 bpm.
Full details are in [reports/merge_report.md](reports/merge_report.md).

## Setup (macOS)

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

If XGBoost fails to import because `libomp` is missing, run `brew install libomp`.

## How to run

1. Download the lab data (see [Data & licenses](#data--licenses)).
2. Run from the project root:

```bash
.venv/bin/python -m src.data_prep     # merge + clean -> data/processed/merged.csv, reports/merge_report.md
.venv/bin/python -m src.train         # train 4 models + ablation -> reports/, models/best_model.joblib
.venv/bin/streamlit run app/app.py    # web app
```

## Evaluation setup

- One train/test split (`test_size=0.2`, stratified by `source`, `RANDOM_STATE = 42`), reused for every model and experiment. Test set: 3,195 rows (3,000 lab, 195 gym).
- sklearn `Pipeline` with a `ColumnTransformer` (one-hot for Gender/source, scaling for numeric columns), fitted on training rows only.
- Metrics: test MAE, RMSE, R²; 5-fold cross-validated R² on the training set; test MAE split by source.

## Results (with `source`)

| Model | MAE | RMSE | R² | CV R² (mean ± std) | MAE lab | MAE gym |
|---|---|---|---|---|---|---|
| **XGBoost** | **1.98** | **5.34** | **0.9994** | 0.9991 ± 0.0001 | 1.09 | 15.66 |
| RandomForest | 3.29 | 9.62 | 0.9980 | 0.9974 ± 0.0005 | 1.62 | 28.94 |
| DecisionTree | 7.29 | 16.03 | 0.9944 | 0.9933 ± 0.0006 | 4.86 | 44.69 |
| LinearRegression | 21.18 | 38.27 | 0.9680 | 0.9684 ± 0.0015 | 15.75 | 104.75 |

MAE and RMSE are in kcal. The best model (XGBoost) is saved as `models/best_model.joblib`.

![Model comparison](reports/figures/model_comparison.png)

## Ablation: removing `source`

All 4 models were retrained on the same split without the `source` feature ([reports/ablation.md](reports/ablation.md)):

| Model | MAE overall (with → without) | R² (with → without) |
|---|---|---|
| XGBoost | 1.98 → 1.90 | 0.9994 → 0.9994 |
| RandomForest | 3.29 → 3.27 | 0.9980 → 0.9980 |
| DecisionTree | 7.29 → 7.23 | 0.9944 → 0.9944 |
| LinearRegression | 21.18 → 42.75 | 0.9680 → 0.9333 |

- **Tree models barely change** (largest MAE change: 4.0%). In the Random Forest, `source` gets only 0.007 of the feature importance; `Duration_min` gets 0.971.
- **But that doesn't prove one universal calorie formula.** Duration and heart rate already reveal which dataset a row comes from, so dropping the label cannot hide it.
- **Linear Regression depends on `source`:** its MAE roughly doubles without it (+101.8%), because a straight line needs the label as a separate offset for each dataset.

## Conclusion

- **XGBoost wins** with a test MAE of 1.98 kcal. Calories depend on duration × intensity × body size, a curved, multiplicative relationship. Tree ensembles learn curves and interactions; a straight line cannot (Linear MAE 21.2).
- **Lab vs gym:** lab MAE is 1.09 kcal (lab calories average ~90), gym MAE is 15.66 kcal (gym calories average ~906). That is about 1% and 2% of a typical value. R² within each source is 0.999 (lab) and 0.994 (gym).
- **No leakage found:** XGBoost trained on shuffled calories scores R² = -0.104, and only 3 of 3,195 test rows have an identical feature row in training.

## Limitations

- **The high R² is partly the gap between datasets:** 82% of all calorie variance is just lab vs gym, which is easy to predict.
- **The datasets look formula-generated:** Duration × Heart_Rate alone correlates 0.975 (lab) and 0.969 (gym) with calories, so real-world accuracy would likely be lower.
- **The gym data is small:** only 778 gym training rows (vs 12,000 lab).
- **There is a data gap around ~30 min:** no training data exists there at high heart rate, or for long low-heart-rate sessions. The app shows a warning for durations of 25–35 min.
- **Calories may be measured differently** in the two datasets.
- **No hyperparameter tuning** was done, on purpose, to keep the comparison fair.

## The app

`app/app.py` (Streamlit) has three tabs:

- **Predict:** choose *Short cardio session (lab data)* or *Gym session*, set the inputs, and get a calorie estimate. Slider ranges come from the training data for the chosen session type.
- **Model comparison:** the results table, figures, ablation and conclusion.
- **About the data:** the merge report, the calorie distribution and the feature importance figures, plus links to the datasets.

## Project structure

```
.
├── app/
│   └── app.py                  # Streamlit frontend
├── data/
│   ├── raw/                    # original CSVs (never edited)
│   │   ├── exercise.csv        # download yourself (not in repo)
│   │   ├── calories.csv        # download yourself (not in repo)
│   │   ├── gym_members_exercise_tracking.csv
│   │   └── LICENSE-gym-dataset.txt
│   └── processed/
│       ├── merged.csv          # 15,973 rows x 8 columns (generated, not in repo)
│       └── test_indices.csv    # the single shared test split
├── models/
│   ├── best_model.joblib       # XGBoost pipeline (gitignored)
│   └── model_info.json         # features, metrics, per-source ranges
├── reports/
│   ├── merge_report.md
│   ├── results.md / results.csv
│   ├── ablation.md
│   ├── conclusion.md
│   ├── slides_outline.md
│   ├── video_script.md
│   └── figures/
│       ├── calories_by_source.png
│       ├── model_comparison.png
│       ├── pred_vs_actual.png
│       └── feature_importance.png
├── src/
│   ├── __init__.py
│   ├── config.py               # all paths + RANDOM_STATE = 42
│   ├── data_prep.py            # merge + clean
│   └── train.py                # 4 models, ablation, reports
├── requirements.txt
├── CLAUDE.md
├── LICENSE                     # MIT (code only)
└── README.md
```
