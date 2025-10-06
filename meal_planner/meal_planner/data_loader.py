"""
data_loader.py

Robustly loads and validates patient.json, foods.csv, and nutrition.csv.
Ensures all nutrition food_ids exist in foods.csv and fixes minor naming mismatches.
"""

from pathlib import Path
import pandas as pd
import json
from typing import Tuple, Dict, Any


def _read_csv(path: Path) -> pd.DataFrame:
    """Read CSV safely and clean up headers and whitespace."""
    df = pd.read_csv(path, dtype=str).fillna("")
    df.columns = [c.strip() for c in df.columns]
    for col in df.columns:
        df[col] = df[col].astype(str).str.strip()
    return df


def load_all_inputs(
    patient_path: str, foods_path: str, nutrition_path: str
) -> Tuple[Dict[str, Any], pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Load patient, foods, nutrition, and optional doctor constraints."""

    patient_file = Path(patient_path)
    foods_file = Path(foods_path)
    nutrition_file = Path(nutrition_path)

    if not patient_file.exists():
        raise FileNotFoundError(f"Missing patient file: {patient_file}")
    if not foods_file.exists():
        raise FileNotFoundError(f"Missing foods.csv file: {foods_file}")
    if not nutrition_file.exists():
        raise FileNotFoundError(f"Missing nutrition.csv file: {nutrition_file}")

    # Load JSON and CSVs
    with open(patient_file, "r", encoding="utf-8") as fh:
        patient = json.load(fh)

    foods_df = _read_csv(foods_file)
    nutrition_df = _read_csv(nutrition_file)

    if "food_id" not in foods_df.columns:
        raise ValueError("foods.csv must contain 'food_id' column")
    if "food_id" not in nutrition_df.columns:
        raise ValueError("nutrition.csv must contain 'food_id' column")

    # Normalize IDs (lowercase + strip)
    foods_df["food_id"] = foods_df["food_id"].str.strip().str.lower()
    nutrition_df["food_id"] = nutrition_df["food_id"].str.strip().str.lower()

    # Fix common mismatches (map nutrition → foods)
    alias_map = {
        "tea_unsweetened": "tea_no_sugar",
        "fruit_apple": "apple",
    }

    for old, new in alias_map.items():
        nutrition_df.loc[nutrition_df["food_id"] == old, "food_id"] = new

    # Validate alignment
    foods_set = set(foods_df["food_id"])
    nutrition_set = set(nutrition_df["food_id"])
    missing = nutrition_set - foods_set
    if missing:
        raise ValueError(
            f"nutrition.csv contains food_id(s) not present in foods.csv: {missing}"
        )

    # Load optional doctor constraints
    constraints = {}
    dc_path = patient_file.parent / "doctor_constraints.json"
    if dc_path.exists():
        with open(dc_path, "r", encoding="utf-8") as fh:
            constraints = json.load(fh)

    return patient, foods_df, nutrition_df, constraints
