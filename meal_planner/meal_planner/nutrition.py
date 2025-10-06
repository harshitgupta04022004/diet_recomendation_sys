"""
nutrition.py

Handles nutrient scaling and aggregation.
Supports both 'calories' and 'per_100g_calories' style CSVs.
"""

from typing import Dict, Any, Iterable
import pandas as pd


def _num(x):
    try:
        return float(x)
    except Exception:
        return 0.0


def per_amount(nutr_row: pd.Series, grams: float) -> Dict[str, float]:
    """Scale nutrient row per given grams."""
    if nutr_row is None or nutr_row.empty:
        return {}

    # Normalize keys (allow both direct and per_100g_*)
    data = nutr_row.to_dict()
    keys = [
        "calories", "carbs_g", "protein_g", "fat_g",
        "fiber_g", "sodium_mg", "potassium_mg", "water_g", "glycemic_index"
    ]

    per100 = {}
    for k in keys:
        val = data.get(k)
        if val is None:
            val = data.get(f"per_100g_{k}", 0)
        per100[k] = _num(val)

    factor = grams / 100.0
    result = {k: round(v * factor, 2) for k, v in per100.items()}

    # Calculate glycemic load if possible
    result["glycemic_load"] = round(result["carbs_g"] * result.get("glycemic_index", 0) / 100, 2)
    return result


def sum_nutrients(items: Iterable[Dict[str, Any]]) -> Dict[str, float]:
    """Sum all nutrient dicts from a list of food items."""
    totals = {}
    for it in items:
        nutr = it.get("nutrients", {})
        for k, v in nutr.items():
            totals[k] = totals.get(k, 0.0) + _num(v)
    for k in totals:
        totals[k] = round(totals[k], 2)
    return totals
