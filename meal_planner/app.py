"""
Streamlit preview UI for doctors.
Run: streamlit run app.py
"""
import streamlit as st
from meal_planner.data_loader import load_all_inputs
from meal_planner.planners.rule_based import RuleBasedPlanner
from meal_planner.planners.optimizer import OptimizerPlanner
import json

st.title("Hospital Diabetic 4-Meal Planner (Preview)")
st.sidebar.header("Inputs")
foods_file = st.sidebar.file_uploader("foods.csv", type=["csv"])
nutrition_file = st.sidebar.file_uploader("nutrition.csv", type=["csv"])
patient_file = st.sidebar.file_uploader("patient.json", type=["json"])
mode = st.sidebar.selectbox("Planner mode", ["rule","optimizer"])

if st.button("Generate Plan"):
    if not foods_file or not nutrition_file or not patient_file:
        st.error("Please upload foods.csv, nutrition.csv, and patient.json")
    else:
        patient = json.load(patient_file)
        # Save temporarily
        import tempfile, pandas as pd
        foods_df = pd.read_csv(foods_file)
        nutrition_df = pd.read_csv(nutrition_file)
        # default doctor constraints for UI demo
        doctor_constraints = {
            "daily_calories_target": 1600,
            "daily_protein_min_g": 60,
            "daily_carb_max_g": 160,
            "max_carbs_per_meal_g": 45,
            "max_sugar_daily_g": 25,
            "max_sodium_daily_mg": 2000,
            "min_fiber_daily_g": 25,
            "meal_slots": [
                {"name": "Breakfast", "time_window": "07:00-08:00"},
                {"name": "Mid-Morning", "time_window": "10:00-11:00"},
                {"name": "Lunch", "time_window": "13:00-14:00"},
                {"name": "Evening", "time_window": "18:30-19:30"}
            ]
        }
        if mode == "rule":
            planner = RuleBasedPlanner(foods_df, nutrition_df, doctor_constraints)
        else:
            planner = OptimizerPlanner(foods_df, nutrition_df, doctor_constraints)
        plan = planner.plan(patient)
        st.subheader("Plan JSON")
        st.json(plan)
        st.subheader("Human report")
        import tempfile, os
        from meal_planner.report_generator import generate_outputs
        tmp_md = tempfile.NamedTemporaryFile(delete=False, suffix=".md")
        generate_outputs(plan, tmp_md.name)
        md = open(tmp_md.name).read()
        st.markdown(md)

