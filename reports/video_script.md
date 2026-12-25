# BurnSmart: video script (target 4:30, hard limit 5:00)

Speakers: **Faiq** (problem + data) · **Haad** (models + results + demo)

| Time | On screen | What to say |
|---|---|---|
| 0:00–0:12 | Slide 1: title + team | **Faiq:** Hi, I'm Faiq, and this is Haad. This is BurnSmart, a model that predicts how many calories you burn in a workout. |
| 0:12–0:30 | Slide 2: problem | **Faiq:** Apps and gym machines all show a calorie number, but it's often wrong. Many ignore heart rate or body size. We use both. It's a regression task: the output is a number in kilocalories. |
| 0:30–0:56 | Slide 3: datasets + `calories_by_source.png` | **Faiq:** We merged two Kaggle datasets: 15,000 short lab sessions and 973 longer gym sessions. The units differed, so we converted gym height from metres to centimetres, and duration from hours to minutes. We kept 8 shared columns, including a source column for lab or gym. That's 15,973 rows. |
| 0:56–1:16 | Slide 4: models + evaluation | **Haad:** We compared four models: Linear Regression, a Decision Tree, a Random Forest and XGBoost. They all share one 80/20 split, stratified by source. We report MAE, RMSE, R², five-fold cross-validation, and the error for lab and gym rows. |
| 1:16–1:28 | Slide 5: `model_comparison.png` | **Haad:** XGBoost wins, with an average error of 1.98 kilocalories. Random Forest is next at 3.29. Linear Regression is last at 21.18. |
| 1:28–1:42 | Slide 6: `pred_vs_actual.png` | **Haad:** Calories grow with duration times intensity times body size. That's a curve, and trees learn curves. XGBoost is off by 1.09 kilocalories on lab rows, and 15.66 on gym rows. |
| 1:42–2:00 | Slide 7: `feature_importance.png` | **Haad:** Honestly, 82% of the variance is just the gap between datasets, so R² looks inflated. Removing source barely changes the trees, because duration gives the dataset away. Few examples exist near 30 minutes, and both datasets look formula-generated. |
| 2:00–2:20 | `src/data_prep.py`: `load_lab()`, the `merge(... on="User_ID")` line | **Faiq:** This is data_prep.py. First, we load exercise and calories and inner-join them on User_ID. All 15,000 rows match, so nothing is lost. |
| 2:20–2:42 | `src/data_prep.py`: `to_shared()`, the gym branch (`* 100`, `* 60`, `Avg_BPM`) | **Faiq:** Here's the unit conversion. Gym height is multiplied by 100 to get centimetres. Session duration is multiplied by 60 to get minutes. Avg_BPM becomes Heart_Rate, and gender is lowercased for both sources. |
| 2:42–3:00 | `src/data_prep.py`: `out["source"] = source`, then `clean()` | **Faiq:** Every row gets a source label, lab or gym. Then we drop duplicates, nulls and impossible values. In our data, that removed zero rows. The result is saved as merged.csv. |
| 3:00–3:12 | `src/train.py`: `train_test_split(..., stratify=df["source"])` + saving test indices | **Haad:** In train.py, we split the data once, 80/20, stratified by source, and save the test indices. Every model uses that same split. |
| 3:12–3:24 | `src/train.py`: `make_pipeline()` with the `ColumnTransformer` | **Haad:** Each model sits in a Pipeline. A ColumnTransformer one-hot encodes gender and source, and scales the numbers. It's fitted on training rows only, so nothing leaks. |
| 3:24–3:34 | `src/train.py`: `make_models()` | **Haad:** These are the four models, with fixed settings and no tuning, to keep the comparison fair. |
| 3:34–3:45 | `src/train.py`: `main()`, the second `run_experiment(...)` call without `source` | **Haad:** And here's the ablation. We rerun all four models on the same split, with source removed. |
| 3:45–4:00 | App, Predict tab: *Short cardio session*, 20 min, 100 bpm → Predict | **Haad:** Here's the app. I pick a short cardio session, set 20 minutes at 100 beats per minute, and press Predict. *(pause)* That's the estimate in kilocalories. |
| 4:00–4:12 | App: switch to *Gym session*, 75 min, 140 bpm → Predict | **Haad:** Now a gym session: 75 minutes at 140 beats. The slider ranges change to match the gym data. *(pause)* A much bigger number, as expected. |
| 4:12–4:20 | App: back to *Short cardio session*, duration 28 min → Predict; the blue note appears | **Haad:** At 28 minutes, the app warns us that few training examples exist around 30 minutes. |
| 4:20–4:30 | App: Model comparison tab, scroll past the table and charts | **Haad:** The Model comparison tab shows the full results and our conclusion. Thanks for watching! |

## Recording tips

- Before recording, run `.venv/bin/streamlit run app/app.py` and open the Predict tab, so the demo starts instantly.
- In the code segments, zoom the editor to about 150% and highlight each line as you mention it.
- Don't read out the app's predicted numbers from this script; read them off the screen.
