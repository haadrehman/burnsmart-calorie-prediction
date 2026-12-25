# BurnSmart merge report

Two sources merged into one table: **lab** (exercise.csv + calories.csv, joined on User_ID) and **gym** (gym_members_exercise_tracking.csv).

## Rows per source

| Step | Lab removed | Lab rows | Gym removed | Gym rows |
|---|---|---|---|---|
| loaded | 0 | 15000 | 0 | 973 |
| exact duplicates | 0 | 15000 | 0 | 973 |
| nulls | 0 | 15000 | 0 | 973 |
| impossible values | 0 | 15000 | 0 | 973 |
| **final merged** | | | | **15973 total** |

Impossible = height outside 100–230 cm, heart rate outside 40–220 bpm, calories ≤ 0, duration ≤ 0, or gender not male/female.

## Column mapping

| Shared column | Lab original | Lab conversion | Gym original | Gym conversion |
|---|---|---|---|---|
| Age | Age | none | Age | none |
| Gender | Gender | lowercase | Gender | lowercase |
| Height_cm | Height | none (already cm) | Height (m) | x 100 |
| Weight_kg | Weight | none (already kg) | Weight (kg) | none |
| Duration_min | Duration | none (already min) | Session_Duration (hours) | x 60 |
| Heart_Rate | Heart_Rate | none (bpm) | Avg_BPM | none (bpm) |
| Calories | Calories (calories.csv) | none (kcal) | Calories_Burned | none (kcal) |
| source | — | constant `lab` | — | constant `gym` |

Dropped (not shared): User_ID, Body_Temp (lab); Max_BPM, Resting_BPM, Workout_Type, Fat_Percentage, Water_Intake, Workout_Frequency, Experience_Level, BMI (gym).

## Numeric summary by source (min / mean / max)

| Column | Lab | Gym |
|---|---|---|
| Age | 20.0 / 42.8 / 79.0 | 18.0 / 38.7 / 59.0 |
| Height_cm | 123.0 / 174.5 / 222.0 | 150.0 / 172.3 / 200.0 |
| Weight_kg | 36.0 / 75.0 / 132.0 | 40.0 / 73.9 / 129.9 |
| Duration_min | 1.0 / 15.5 / 30.0 | 30.0 / 75.4 / 120.0 |
| Heart_Rate | 67.0 / 95.5 / 128.0 | 120.0 / 143.8 / 169.0 |
| Calories | 1.0 / 89.5 / 314.0 | 303.0 / 905.4 / 1783.0 |

## Gender counts

| Source | female | male |
|---|---|---|
| gym | 462 | 511 |
| lab | 7553 | 7447 |

![Calories by source](figures/calories_by_source.png)
