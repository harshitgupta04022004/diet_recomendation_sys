from meal_planner.nutrition import per_amount, sum_nutrients
import pandas as pd

def test_per_amount(sample_dir):
    df = pd.read_csv(sample_dir/"nutrition.csv")
    row = df[df.food_id=="rice_white"].iloc[0]
    out = per_amount(row, 100)
    assert abs(out["calories"] - 130.0) < 1e-6

def test_sum_nutrients(sample_dir):
    df = pd.read_csv(sample_dir/"nutrition.csv")
    row = df[df.food_id=="rice_white"].iloc[0]
    r2 = df[df.food_id=="mixed_veg"].iloc[0]
    items = [
        {"food_id":"rice_white","grams":100,"nutrients":per_amount(row,100)},
        {"food_id":"mixed_veg","grams":100,"nutrients":per_amount(r2,100)}
    ]
    totals = sum_nutrients(items)
    assert totals["calories"] > 0

