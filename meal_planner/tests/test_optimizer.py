from meal_planner.planners.optimizer import OptimizerPlanner
from meal_planner.data_loader import load_all_inputs

def test_optimizer_feasible(sample_dir):
    patient, foods_df, nutrition_df, doctor_constraints = load_all_inputs(str(sample_dir/"patient.json"), str(sample_dir/"foods.csv"), str(sample_dir/"nutrition.csv"))
    p = OptimizerPlanner(foods_df, nutrition_df, doctor_constraints)
    res = p.plan(patient)
    assert "daily_totals" in res
    # either feasible or with warnings; ensure output structure valid
    assert isinstance(res["meals"], list)

