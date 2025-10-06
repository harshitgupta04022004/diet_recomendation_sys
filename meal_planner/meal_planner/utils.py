"""Utility functions"""
from typing import Dict, Any
import math

def kcal_to_kj(kcal: float) -> float:
    return kcal * 4.184

def round_to(x: float, step: float=0.1) -> float:
    return round(round(x/step) * step, 4)

def compliance_score(daily_totals: Dict[str, float], constraints: Dict[str, Any]) -> int:
    """
    Simple compliance scoring (0-100) by counting how many constraints met.
    """
    checks = []
    # calories
    if "daily_calories_target" in constraints:
        target = constraints["daily_calories_target"]
        checks.append(abs(daily_totals.get("calories", 0) - target) <= 0.1 * target)
    if "daily_protein_min_g" in constraints:
        checks.append(daily_totals.get("protein_g", 0) >= constraints["daily_protein_min_g"])
    if "daily_carb_max_g" in constraints:
        checks.append(daily_totals.get("carbs_g", 0) <= constraints["daily_carb_max_g"])
    if "max_sugar_daily_g" in constraints:
        checks.append(daily_totals.get("sugar_g", 0) <= constraints["max_sugar_daily_g"])
    if "min_fiber_daily_g" in constraints:
        checks.append(daily_totals.get("fiber_g", 0) >= constraints["min_fiber_daily_g"])

    score = int(100 * sum(checks) / max(1, len(checks)))
    return score

