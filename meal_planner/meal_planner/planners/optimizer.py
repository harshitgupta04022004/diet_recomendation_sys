"""
Optimizer planner using PuLP (LP/MILP).
Variables: servings of food_i in meal_slot_s (continuous in 0.1 increments).
Objective: minimize weighted deviations vs targets + glycemic load penalty + small cost penalty.
"""
from typing import Dict, Any, List
import pulp
import pandas as pd
from meal_planner.nutrition import per_amount, sum_nutrients
from meal_planner.utils import round_to, compliance_score
from meal_planner.config import PORTION_STEP
import math

class OptimizerPlanner:
    def __init__(self, foods_df: pd.DataFrame, nutrition_df: pd.DataFrame, constraints: Dict[str, Any]):
        self.foods = foods_df.copy().set_index("food_id")
        self.nutrition = nutrition_df.set_index("food_id").copy()
        self.constraints = constraints
        self.meal_slots = constraints.get("meal_slots")

    def plan(self, patient: Dict[str, Any], explain: bool=False) -> Dict[str, Any]:
        foods = self.foods.copy()
        # Filter availability/forbidden/allergies
        allowed = set(self.constraints.get("allowed_food_ids", []))
        forbidden = set(self.constraints.get("forbidden_food_ids", []))
        if allowed:
            foods = foods.loc[foods.index.intersection(allowed)]
        if forbidden:
            foods = foods.loc[~foods.index.isin(forbidden)]
        allergies = set([a.lower() for a in patient.get("allergies", [])])
        foods = foods[~foods["food_name"].str.lower().isin(allergies)]

        food_ids = list(foods.index)
        slots = [s["name"] for s in self.meal_slots]
        # Create problem
        prob = pulp.LpProblem("meal_plan", pulp.LpMinimize)
        # variables x_{f,s} = servings (continuous)
        x = pulp.LpVariable.dicts("x", (food_ids, slots), lowBound=0, cat="Continuous")

        # Discretize by forcing multiples of PORTION_STEP via rounding after solve (we keep continuous to speed solving)
        # Nutrient coefficients per serving: need to convert per 100g to per serving grams (if serving_size_g exists)
        # We'll compute per gram contributions and multiply by grams = servings * serving_size_g
        per_gram = {}
        serving_g_map = {}
        for fid in food_ids:
            row = self.foods.loc[fid]
            serving_g = float(row.get("serving_size_g") or 100.0)
            serving_g_map[fid] = serving_g
            nr = self.nutrition.loc[fid] if fid in self.nutrition.index else pd.Series()
            per_gram[fid] = {}
            for col, val in nr.items():
                if str(col).startswith("per_100g_"):
                    name = col.replace("per_100g_","")
                    per_gram[fid][name] = float(val)/100.0

            # glycemic index
            if "glycemic_index" in nr:
                per_gram[fid]["glycemic_index"] = float(nr["glycemic_index"]) if not pd.isna(nr["glycemic_index"]) else None

        # Constraints
        # 1) per-meal carbs cap
        max_carb_per_meal = self.constraints.get("max_carbs_per_meal_g", 9999)
        for s in slots:
            prob += pulp.lpSum([ x[f][s] * serving_g_map[f] * per_gram[f].get("carbs_g",0.0) for f in food_ids ]) <= max_carb_per_meal

        # 2) daily carbs/protein/sugar/fiber/sodium constraints
        # daily carbs max
        daily_carb_max = self.constraints.get("daily_carb_max_g", 99999)
        prob += pulp.lpSum([ x[f][s] * serving_g_map[f] * per_gram[f].get("carbs_g",0.0) for f in food_ids for s in slots ]) <= daily_carb_max

        # daily protein min
        protein_min = self.constraints.get("daily_protein_min_g", 0)
        prob += pulp.lpSum([ x[f][s] * serving_g_map[f] * per_gram[f].get("protein_g",0.0) for f in food_ids for s in slots ]) >= protein_min

        # sugar max
        sugar_max = self.constraints.get("max_sugar_daily_g", 99999)
        prob += pulp.lpSum([ x[f][s] * serving_g_map[f] * per_gram[f].get("sugar_g",0.0) for f in food_ids for s in slots ]) <= sugar_max

        # sodium max
        sodium_max = self.constraints.get("max_sodium_daily_mg", 9999999)
        prob += pulp.lpSum([ x[f][s] * serving_g_map[f] * per_gram[f].get("sodium_mg",0.0) for f in food_ids for s in slots ]) <= sodium_max

        # daily calories target - try to match target with two-sided penalties via auxiliary variables
        cal_target = self.constraints.get("daily_calories_target", None)
        if cal_target is not None:
            diff_pos = pulp.LpVariable("cal_diff_pos", lowBound=0)
            diff_neg = pulp.LpVariable("cal_diff_neg", lowBound=0)
            total_cal = pulp.lpSum([ x[f][s] * serving_g_map[f] * per_gram[f].get("calories",0.0) for f in food_ids for s in slots ])
            prob += total_cal - cal_target == diff_pos - diff_neg
        else:
            diff_pos = diff_neg = None
            total_cal = None

        # Objective: weighted sum of cal deviation + GL penalty + meal monotony penalty + small cost (if available)
        w_cal = 1.0
        w_gl = 0.5
        w_cost = 0.01
        w_monotony = 0.1

        obj_terms = []
        if diff_pos is not None:
            obj_terms.append(w_cal * diff_pos)
            obj_terms.append(w_cal * diff_neg)

        # GL approx: sum over foods: carbs * GI / 100
        gl_expr = pulp.lpSum([
            (x[f][s] * serving_g_map[f] * per_gram[f].get("carbs_g",0.0)) * (per_gram[f].get("glycemic_index") or 50.0)/100.0
            for f in food_ids for s in slots
        ])
        obj_terms.append(w_gl * gl_expr)

        # monotony penalty: penalize too many unique foods? encourage variety by penalizing heavily repeated foods
        # Simple proxy: sum of squares of total servings per food (convex) -> approximate by linearizing with extra vars not implemented; instead penalize sum of totals to prefer fewer heavy items but small weight
        total_servings_per_food = {f: pulp.lpSum([x[f][s] for s in slots]) for f in food_ids}
        obj_terms.append(w_monotony * pulp.lpSum([total_servings_per_food[f] for f in food_ids]))

        # cost if available
        for f in food_ids:
            try:
                cost = float(self.foods.loc[f].get("cost_per_100g") or 0)
            except Exception:
                cost = 0.0
            if cost:
                obj_terms.append(w_cost * pulp.lpSum([ x[f][s] * serving_g_map[f] * cost / 100.0 for s in slots ]))

        prob += pulp.lpSum(obj_terms)

        # Solve
        prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=30))

        status = pulp.LpStatus[prob.status]
        meals = []
        for s in slots:
            items = []
            for f in food_ids:
                val = x[f][s].value() or 0.0
                # convert to servings to multiples of PORTION_STEP
                val_rounded = round(val / PORTION_STEP) * PORTION_STEP
                grams = val_rounded * serving_g_map[f]
                if grams >= 1.0:
                    nutr = {}
                    if f in self.nutrition.index:
                        nutr = per_amount(self.nutrition.loc[f], grams)
                    items.append({"food_id": f, "grams": grams, "servings": val_rounded, "nutrients": nutr})
            meal_totals = sum_nutrients(items)
            meals.append({"slot_name": s, "time_window": next((ms["time_window"] for ms in self.constraints.get("meal_slots",[]) if ms["name"]==s), ""), "items": items, "meal_nutrients": meal_totals})

        # daily totals
        daily_items = []
        for m in meals:
            daily_items.extend(m["items"])
        daily_tot = sum_nutrients(daily_items)
        score = compliance_score(daily_tot, self.constraints)
        warnings = []
        if status != "Optimal":
            warnings.append(f"Optimizer status: {status}. Solution may be approximate or infeasible. Returning best found solution and flagged deviations.")
        if daily_tot.get("carbs_g",0) > self.constraints.get("daily_carb_max_g", 9999):
            warnings.append("Daily carbs exceed doctor's max")

        return {
            "patient_id": patient.get("patient_id"),
            "date": str(pd.Timestamp.now().date()),
            "meals": meals,
            "daily_totals": daily_tot,
            "compliance_score": score,
            "warnings": warnings,
            "clinician_notes": []
        }

