# BurnSmart: slides outline (7 slides)

All numbers are taken from `merge_report.md`, `results.md`, `ablation.md` and `conclusion.md`.

---

## Slide 1: BurnSmart: Predicting Calories Burned During Exercise

- M.Faiq Abdullah (510682) · M.Haad Rehman (501714)
- CS 245 Machine Learning Lab, NUST
- Pitch: *Predict calories burned in a workout from six simple inputs.*

**Figure:** none (title slide)

**Speaker notes (Faiq):** Introduce both of us and the one-line pitch. Keep it under 15 seconds.

---

## Slide 2: Problem: calorie estimates are often wrong

- Apps and gym machines all show a calorie number
- Many estimates ignore heart rate or body size
- Goal: predict calories from age, gender, height, weight, duration and heart rate
- Task type: **regression** (output in kcal)

**Figure:** none (text slide)

**Speaker notes (Faiq):** People use these numbers to plan diet and training, so a bad estimate misleads them. We frame this as a regression problem.

---

## Slide 3: Datasets and how we merged them

- Two Kaggle datasets: **15,000 lab** sessions + **973 gym** sessions = **15,973 rows**
- Gym units converted: height **m × 100 → cm**, duration **hours × 60 → min**, Avg_BPM → Heart_Rate
- 8 shared columns, including a **`source`** column (lab / gym)
- Cleaning removed **0** rows (no duplicates, nulls or impossible values)

**Figure:** `reports/figures/calories_by_source.png`

**Speaker notes (Faiq):** Point at the two panels: lab calories average ~90, gym calories ~906. The sources barely overlap: lab sessions run 1–30 min, gym sessions 30–120 min.

---

## Slide 4: Models and evaluation setup

- 4 models: Linear Regression, Decision Tree, Random Forest, XGBoost (no tuning, so the comparison is fair)
- **One** 80/20 split, stratified by `source`, reused everywhere (test set: 3,195 rows)
- Metrics: MAE, RMSE, R² + **5-fold CV** R² on the training set
- MAE reported **separately for lab and gym** rows

**Figure:** none (or a simple pipeline diagram: inputs → ColumnTransformer → model)

**Speaker notes (Haad):** Preprocessing lives inside a Pipeline and is fitted on training rows only, so nothing leaks from the test set.

---

## Slide 5: Results

- **XGBoost:** MAE 1.98 kcal, R² 0.9994
- Random Forest: MAE 3.29 · Decision Tree: MAE 7.29
- Linear Regression: MAE 21.18 (worst)
- CV R² matches test R² (XGBoost: 0.9991 ± 0.0001), so the results are stable

**Figure:** `reports/figures/model_comparison.png`

**Speaker notes (Haad):** Read the MAE bars from the top. Lower MAE is better: XGBoost's 1.98 kcal against Linear Regression's 21.18 kcal.

---

## Slide 6: Winner: XGBoost, and why

- Calories ≈ duration × intensity × body size: a **curved, multiplicative** relationship
- Trees learn curves and interactions; a straight line cannot
- Lab rows: MAE **1.09** kcal (~1% of a typical value)
- Gym rows: MAE **15.66** kcal (~2% of a typical value)

**Figure:** `reports/figures/pred_vs_actual.png`

**Speaker notes (Haad):** Points close to the dashed line are good predictions. Gym error is larger in kcal, but similar as a share of the typical value.

---

## Slide 7: Conclusion and honest limitations

- R² of 0.9994 is inflated: **82%** of the calorie variance is just the gap between datasets
- Ablation: removing `source` barely changes the tree models (largest change 4.0%), but duration and heart rate already reveal the dataset
- **Data gap around ~30 min**: no training data at high heart rate there; only 778 gym training rows
- Both datasets **look** formula-generated (Duration × Heart_Rate correlates 0.975 lab / 0.969 gym with calories)

**Figure:** `reports/figures/feature_importance.png` (`source` gets only 0.007 importance; `Duration_min` gets 0.971)

**Speaker notes (Haad):** No leakage was found (the shuffled-target R² is -0.104), but real-world accuracy would be lower. The app warns users near 30 minutes.
