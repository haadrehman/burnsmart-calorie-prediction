# Ablation: with `source` → without `source`

Same 4 models, same settings, same train/test split. Only change: `source` removed from the features.
Each cell shows **with → without**. MAE in kcal.

| Model | MAE overall | MAE lab | MAE gym | R² |
|---|---|---|---|---|
| XGBoost | 1.98 → 1.90 | 1.09 → 1.06 | 15.66 → 14.80 | 0.9994 → 0.9994 |
| RandomForest | 3.29 → 3.27 | 1.62 → 1.62 | 28.94 → 28.64 | 0.9980 → 0.9980 |
| DecisionTree | 7.29 → 7.23 | 4.86 → 4.88 | 44.69 → 43.42 | 0.9944 → 0.9944 |
| LinearRegression | 21.18 → 42.75 | 15.75 → 38.95 | 104.75 → 101.21 | 0.9680 → 0.9333 |
