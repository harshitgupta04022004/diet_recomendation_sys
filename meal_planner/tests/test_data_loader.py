from meal_planner.data_loader import load_all_inputs

def test_loads(sample_dir):
    patient, foods_df, nutrition_df, doctor_constraints = load_all_inputs(str(sample_dir/"patient.json"), str(sample_dir/"foods.csv"), str(sample_dir/"nutrition.csv"))
    assert patient["patient_id"] == "P001"
    assert "rice_white" in foods_df["food_id"].values
    assert "rice_white" in nutrition_df["food_id"].values

