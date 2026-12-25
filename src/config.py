from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
MODELS_DIR = ROOT / "models"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
APP_DIR = ROOT / "app"

EXERCISE_CSV = RAW_DIR / "exercise.csv"
CALORIES_CSV = RAW_DIR / "calories.csv"
GYM_CSV = RAW_DIR / "gym_members_exercise_tracking.csv"

RANDOM_STATE = 42
