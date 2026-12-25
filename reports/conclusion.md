# Conclusion

## Which model wins, and why
**XGBoost** has the lowest test MAE: **1.98 kcal** on average (RMSE 5.34, R² 0.9994).
Ranking by MAE: XGBoost (2.0), RandomForest (3.3), DecisionTree (7.3), LinearRegression (21.2).

Calories depend on duration × intensity (heart rate) × body size. That is a *multiplicative*, curved relationship, and it
looks different in each dataset. Tree ensembles learn curves and interactions automatically.
Boosting (XGBoost) builds trees that fix the previous trees' errors, and Random Forest averages 200 trees to reduce noise.
A single depth-10 tree is coarser, and Linear Regression can only fit straight lines, so it misses the curves
(Linear MAE 21.2 vs 2.0 for the winner).

## Gym rows vs lab rows
- Lab test MAE: **1.09 kcal** (lab calories average ~90); R² within lab = 0.999.
- Gym test MAE: **15.66 kcal** (gym calories average ~906); R² within gym = 0.994.

As a share of a typical value, that is about 1% error on lab rows and
2% on gym rows. Lab rows are predicted far more precisely.
The overall R² of 0.9994 looks better than it is, because much of the variance it "explains" is simply the
gap between small lab values and big gym values. The per-source R² values above give the honest picture.

## What the ablation shows
Removing `source` **barely changes** the tree models' results (largest MAE change among tree models:
4.0%). Per model, MAE change without source: XGBoost -4.0%, RandomForest -0.4%, DecisionTree -0.8%, LinearRegression +101.8%.
In the Random Forest, `source` gets only 0.007 of the total feature importance; the top feature is
`Duration_min` (0.971).

What this means: the sources hardly overlap. Lab sessions are ≤30 min with HR ≤128, and gym sessions are ≥30 min with HR ≥120.
So Duration and Heart_Rate already reveal which dataset a row comes from. Dropping the `source` column cannot hide that.
Good results without `source` therefore do **not** prove the model learned one universal calorie formula. It can still
tell the datasets apart from duration and HR. What we *can* say is that inside each dataset the models track real
patterns (within-source R² above), and they do not depend on the `source` label as a shortcut.

The exception is **Linear Regression**. Without `source`, its MAE goes from 21.2 to 42.8
(lab MAE 15.8 → 39.0). A straight line cannot bend to fit both regimes, so it
uses `source` as a separate offset for each dataset. Trees don't need that, because they can split on Duration/HR instead.

## Sanity check: is R² suspiciously high?
The best R² is 0.9994, above the 0.999 alarm threshold, so we checked for leakage:
- The target is not among the features, and all preprocessing is fitted inside the pipeline on training rows only (CV refits it per fold).
- **Shuffled-target control:** XGBoost trained on randomly shuffled calories scores R² = -0.104 on the test set.
  If the pipeline leaked, this would still be high. It isn't.
- Only 3 of 3195 test rows have an identical feature row in training (no copy-paste memorisation).
- **Why it is still so high:** 82% of all calorie variance is just the lab-vs-gym gap, which is easy to get right.
  Also, in both datasets calories behave almost like a formula: Duration × Heart_Rate alone correlates
  0.975 (lab) / 0.969 (gym) with calories. Both are public, likely synthetic/formula-generated
  datasets, so near-perfect fits are expected and real-world accuracy would be lower.
- **Verdict:** no leakage found. The high R² is real for *this* data, but it overstates how well this would work on real people.

## Honest limitations
- **Gym is small:** only 778 gym training rows (vs 12000 lab). Gym error is much larger and less stable.
- **Gap in the data:** no training data exists around ~30 min at high heart rate, or for long low-HR sessions. There, the
  model is guessing between two regimes, and tree models simply predict a nearby leaf. Treat those predictions as unreliable.
- The two datasets likely measured calories differently (lab: lab estimate; gym: tracker/self-report), so
  "calories" may not mean exactly the same thing in both.
- No hyperparameter tuning was done (on purpose, for a fair comparison).
