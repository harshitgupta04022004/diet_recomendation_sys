#!/usr/bin/env bash
set -e
python plan.py --patient sample_data/patient.json --foods sample_data/foods.csv --nutrition sample_data/nutrition.csv --mode optimizer --out_dir /tmp/meal_out
echo "Outputs written to /tmp/meal_out:"
ls -la /tmp/meal_out
echo "Preview:"
head -n 200 /tmp/meal_out/meal_plan_report.md

