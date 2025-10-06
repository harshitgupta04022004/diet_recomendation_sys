"""Rule-based greedy planner using Indian diabetic plate method and time-based diversity."""

from typing import Dict, Any
import pandas as pd
import math

from meal_planner.nutrition import per_amount, sum_nutrients
from meal_planner.config import DEFAULT_MEAL_SLOTS, PORTION_STEP
from meal_planner.utils import round_to, compliance_score


class RuleBasedPlanner:
    def __init__(self, foods_df: pd.DataFrame, nutrition_df: pd.DataFrame, constraints: Dict[str, Any]):
        self.foods = foods_df.copy()
        self.nutrition = nutrition_df.set_index("food_id").copy()
        self.constraints = constraints
        self.meal_slots = constraints.get("meal_slots", DEFAULT_MEAL_SLOTS)

    def make_item(self, fid: str, grams: float):
        """Helper to create a food item entry with nutrients."""
        if fid not in self.nutrition.index:
            return {
                "food_id": fid,
                "grams": grams,
                "servings": 1.0,
                "nutrients": {},
                "reason": "custom food",
            }
        nutr = per_amount(self.nutrition.loc[fid], grams)
        serving_size = self.foods.loc[self.foods["food_id"] == fid, "serving_size_g"].values
        serving_g = serving_size[0] if len(serving_size) > 0 else 100.0
        return {
            "food_id": fid,
            "grams": grams,
            "servings": round_to((grams / serving_g), PORTION_STEP),
            "nutrients": nutr,
            "reason": "time-based meal",
        }

    def plan(self, patient: Dict[str, Any], explain: bool = False) -> Dict[str, Any]:
        """Main rule-based planner."""
        # Filter foods
        foods = self.foods[
            self.foods["available"].astype(str).isin(
                ["1", "True", "true", "TRUE", "Yes", "yes", "Y", "y"]
            )
        ]

        # Apply allow/forbid filters
        allowed = set(self.constraints.get("allowed_food_ids", []))
        forbidden = set(self.constraints.get("forbidden_food_ids", []))
        if allowed:
            foods = foods[foods["food_id"].isin(allowed)]
        if forbidden:
            foods = foods[~foods["food_id"].isin(forbidden)]

        # Allergy exclusion
        allergies = set(patient.get("allergies", []))
        foods = foods[~foods["food_name"].str.lower().isin({a.lower() for a in allergies})]

        # Categorize
        proteins = foods[foods["category"].str.contains("protein|dal|egg|paneer", case=False, na=False)]
        vegs = foods[foods["category"].str.contains("vegetable|veg|salad", case=False, na=False)]
        grains = foods[foods["category"].str.contains("grain|rice|bread|phulka|dosa|idli|upma|poha|oats", case=False, na=False)]
        fruits = foods[foods["category"].str.contains("fruit", case=False, na=False)]

        meals = []

        for slot in self.meal_slots:
            meal_name = slot["name"].lower()
            items = []

            # --------- Early Morning ----------
            if "early" in meal_name:
                items.append(self.make_item("tea_no_sugar", 150))
                items.append(self.make_item("marie_biscuit", 15))

            # --------- Breakfast ----------
            elif "breakfast" in meal_name:
                bf_options = ["veg_sevai", "veg_upma", "poha", "idli", "veg_oats"]
                choice = bf_options[hash(meal_name) % len(bf_options)]
                items.append(self.make_item(choice, 200))
                items.append(self.make_item("egg_white", 50))

            # --------- Lunch ----------
            elif "lunch" in meal_name:
                items.append(self.make_item("salad_mixed", 100))
                items.append(self.make_item("phulka", 120))
                items.append(self.make_item("veg_curry", 150))
                items.append(self.make_item("dal_lentil", 100))
                items.append(self.make_item("daliya_khichdi", 100))

            # --------- Afternoon ----------
            elif "afternoon" in meal_name:
                items.append(self.make_item("tea_no_sugar", 150))
                items.append(self.make_item("marie_biscuit", 15))
                items.append(self.make_item("roasted_makhana", 20))

            # --------- Evening ----------
            elif "evening" in meal_name:
                fruit_choice = (
                    fruits.sample(1).iloc[0]["food_id"] if not fruits.empty else "apple"
                )
                items.append(self.make_item("veg_soup", 150))
                items.append(self.make_item(fruit_choice, 50))

            # --------- Dinner ----------
            elif "dinner" in meal_name:
                items.append(self.make_item("phulka", 80))
                items.append(self.make_item("veg_curry", 150))
                items.append(self.make_item("paneer_cubes", 25))
                items.append(self.make_item("dal_lentil", 100))
                items.append(self.make_item("curd_lowfat", 75))
                items.append(self.make_item("daliya_khichdi", 100))

            # --------- Bedtime ----------
            elif "bed" in meal_name:
                items.append(self.make_item("milk_skimmed", 100))

            # ---- Calculate meal-level nutrients ----
            meal_totals = sum_nutrients(items)
            meals.append(
                {
                    "slot_name": slot["name"],
                    "time_window": slot.get("time_window", ""),
                    "items": items,
                    "meal_nutrients": meal_totals,
                }
            )

        # ---- Daily totals ----
        all_items = [i for m in meals for i in m["items"]]
        daily_totals = sum_nutrients(all_items)
        score = compliance_score(daily_totals, self.constraints)

        warnings = []
        if daily_totals.get("carbs_g", 0) > self.constraints.get("daily_carb_max_g", 9999):
            warnings.append("Daily carbs exceed limit")

        return {
            "patient_id": patient.get("patient_id"),
            "date": str(pd.Timestamp.now().date()),
            "meals": meals,
            "daily_totals": daily_totals,
            "compliance_score": score,
            "warnings": warnings,
            "clinician_notes": [],
        }
