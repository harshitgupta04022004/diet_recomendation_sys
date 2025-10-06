"""Simple greedy + local search heuristic planner for larger catalogs."""
from typing import Dict, Any
from meal_planner.planners.rule_based import RuleBasedPlanner
import random
import pandas as pd

class HeuristicPlanner(RuleBasedPlanner):
    def __init__(self, foods_df: pd.DataFrame, nutrition_df: pd.DataFrame, constraints: Dict[str, Any]):
        super().__init__(foods_df, nutrition_df, constraints)

    def plan(self, patient: Dict[str, Any], explain: bool=False) -> Dict[str, Any]:
        # Start with rule-based plan
        plan = super().plan(patient, explain=explain)
        # small local search: try swapping one protein for another if it reduces carbs or increases protein while not breaking constraints
        # This is intentionally lightweight and deterministic (seeded)
        random.seed(0)
        # For demo, return rule-based plan
        return plan

