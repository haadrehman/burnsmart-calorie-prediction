# Model comparison (with `source`)

Test set: 3195 rows (3000 lab, 195 gym). Sorted by test MAE (kcal). CV R² = 5-fold on the training set.

| Model | MAE | RMSE | R² | CV R² (mean ± std) | MAE lab | MAE gym |
|---|---|---|---|---|---|---|
| XGBoost | 1.98 | 5.34 | 0.9994 | 0.9991 ± 0.0001 | 1.09 | 15.66 |
| RandomForest | 3.29 | 9.62 | 0.998 | 0.9974 ± 0.0005 | 1.62 | 28.94 |
| DecisionTree | 7.29 | 16.03 | 0.9944 | 0.9933 ± 0.0006 | 4.86 | 44.69 |
| LinearRegression | 21.18 | 38.27 | 0.968 | 0.9684 ± 0.0015 | 15.75 | 104.75 |
