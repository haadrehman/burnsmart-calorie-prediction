# BurnSmart: voice-over teleprompter

Generated from `reports/video_script.md` by `video/build_video.py`. Play `BurnSmart_Video_silent.mp4` and read each line when its time comes up.

| Time | Speaker | Say | On screen |
|---|---|---|---|
| 0:00–0:12 | **Faiq** | Hi, I'm Faiq, and this is Haad. This is BurnSmart, a model that predicts how many calories you burn in a workout. | Slide 1: title + team |
| 0:12–0:30 | **Faiq** | Apps and gym machines all show a calorie number, but it's often wrong. Many ignore heart rate or body size. We use both. It's a regression task: the output is a number in kilocalories. | Slide 2: problem |
| 0:30–0:56 | **Faiq** | We merged two Kaggle datasets: 15,000 short lab sessions and 973 longer gym sessions. The units differed, so we converted gym height from metres to centimetres, and duration from hours to minutes. We kept 8 shared columns, including a source column for lab or gym. That's 15,973 rows. | Slide 3: datasets + `calories_by_source.png` |
| 0:56–1:16 | **Haad** | We compared four models: Linear Regression, a Decision Tree, a Random Forest and XGBoost. They all share one 80/20 split, stratified by source. We report MAE, RMSE, R², five-fold cross-validation, and the error for lab and gym rows. | Slide 4: models + evaluation |
| 1:16–1:28 | **Haad** | XGBoost wins, with an average error of 1.98 kilocalories. Random Forest is next at 3.29. Linear Regression is last at 21.18. | Slide 5: `model_comparison.png` |
| 1:28–1:42 | **Haad** | Calories grow with duration times intensity times body size. That's a curve, and trees learn curves. XGBoost is off by 1.09 kilocalories on lab rows, and 15.66 on gym rows. | Slide 6: `pred_vs_actual.png` |
| 1:42–2:00 | **Haad** | Honestly, 82% of the variance is just the gap between datasets, so R² looks inflated. Removing source barely changes the trees, because duration gives the dataset away. Few examples exist near 30 minutes, and both datasets look formula-generated. | Slide 7: `feature_importance.png` |
| 2:00–2:20 | **Faiq** | This is data_prep.py. First, we load exercise and calories and inner-join them on User_ID. All 15,000 rows match, so nothing is lost. | `src/data_prep.py`: `load_lab()`, the `merge(... on="User_ID")` line |
| 2:20–2:42 | **Faiq** | Here's the unit conversion. Gym height is multiplied by 100 to get centimetres. Session duration is multiplied by 60 to get minutes. Avg_BPM becomes Heart_Rate, and gender is lowercased for both sources. | `src/data_prep.py`: `to_shared()`, the gym branch (`* 100`, `* 60`, `Avg_BPM`) |
| 2:42–3:00 | **Faiq** | Every row gets a source label, lab or gym. Then we drop duplicates, nulls and impossible values. In our data, that removed zero rows. The result is saved as merged.csv. | `src/data_prep.py`: `out["source"] = source`, then `clean()` |
| 3:00–3:12 | **Haad** | In train.py, we split the data once, 80/20, stratified by source, and save the test indices. Every model uses that same split. | `src/train.py`: `train_test_split(..., stratify=df["source"])` + saving test indices |
| 3:12–3:24 | **Haad** | Each model sits in a Pipeline. A ColumnTransformer one-hot encodes gender and source, and scales the numbers. It's fitted on training rows only, so nothing leaks. | `src/train.py`: `make_pipeline()` with the `ColumnTransformer` |
| 3:24–3:34 | **Haad** | These are the four models, with fixed settings and no tuning, to keep the comparison fair. | `src/train.py`: `make_models()` |
| 3:34–3:45 | **Haad** | And here's the ablation. We rerun all four models on the same split, with source removed. | `src/train.py`: `main()`, the second `run_experiment(...)` call without `source` |
| 3:45–4:00 | **Haad** | Here's the app. I pick a short cardio session, set 20 minutes at 100 beats per minute, and press Predict. *(pause)* That's the estimate in kilocalories. | App, Predict tab: *Short cardio session*, 20 min, 100 bpm → Predict |
| 4:00–4:12 | **Haad** | Now a gym session: 75 minutes at 140 beats. The slider ranges change to match the gym data. *(pause)* A much bigger number, as expected. | App: switch to *Gym session*, 75 min, 140 bpm → Predict |
| 4:12–4:20 | **Haad** | At 28 minutes, the app warns us that few training examples exist around 30 minutes. | App: back to *Short cardio session*, duration 28 min → Predict; the blue note appears |
| 4:20–4:30 | **Haad** | The Model comparison tab shows the full results and our conclusion. Thanks for watching! | App: Model comparison tab, scroll past the table and charts |
