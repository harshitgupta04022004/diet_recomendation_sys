# Hospital Diabetic Meal Planner

## Summary
This project produces a 4-meal/day diabetic-aware hospital meal plan for a patient using either:
- RULE-BASED planner (deterministic plate method)
- OPTIMIZER planner (PuLP ILP/MILP)

Outputs:
- `meal_plan.json` (structured)
- `meal_plan_report.md` (human-readable)
Both include per-meal nutrients, daily totals, compliance score (0-100), warnings, and a clinician sign-off placeholder.

**DISCLAIMER:** This is NOT a prescription. Clinician sign-off required. No medication/insulin dosing is provided.

## Quickstart (local)
1. Create virtualenv & install:

