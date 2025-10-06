from meal_planner.planners.rule_based import RuleBasedPlanner
from meal_planner.data_loader import load_all_inputs

def test_rule_plan(sample_dir):
    patient, foods_df, nutrition_df, doctor_constraints = load_all_inputs(str(sample_dir/"patient.json"), str(sample_dir/"foods.csv"), str(sample_dir/"nutrition.csv"))
    p = RuleBasedPlanner(foods_df, nutrition_df, doctor_constraints)
    res = p.plan(patient)
    assert "meals" in res
    assert len(res["meals"]) == 4

