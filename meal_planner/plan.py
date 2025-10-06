#!/usr/bin/env python3
"""
CLI to produce diabetic meal plan with automatic LLM diversity.
Outputs:
 - out/meal_plan.json
 - out/meal_plan_report.md
"""

import argparse
import json
import os
from pathlib import Path

from meal_planner.data_loader import load_all_inputs
from meal_planner.planners.rule_based import RuleBasedPlanner
from meal_planner.planners.optimizer import OptimizerPlanner
from meal_planner.report_generator import generate_outputs

# Optional LLM helper (auto-called if available)
try:
    from meal_planner.llm_helper import diversify_meal_plan
except ImportError:
    diversify_meal_plan = None


def main():
    parser = argparse.ArgumentParser(description="Hospital Diabetic 4-Meal Planner")
    parser.add_argument("--patient", required=True)
    parser.add_argument("--foods", required=True)
    parser.add_argument("--nutrition", required=True)
    parser.add_argument("--mode", choices=["rule", "optimizer", "heuristic"], default="rule")
    parser.add_argument("--out_dir", default=".")
    parser.add_argument("--explain", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Load inputs
    patient, foods_df, nutrition_df, doctor_constraints = load_all_inputs(
        args.patient, args.foods, args.nutrition
    )

    # Select planner
    if args.mode == "rule":
        planner = RuleBasedPlanner(foods_df, nutrition_df, doctor_constraints)
    elif args.mode == "optimizer":
        planner = OptimizerPlanner(foods_df, nutrition_df, doctor_constraints)
    else:
        from meal_planner.planners.heuristic import HeuristicPlanner
        planner = HeuristicPlanner(foods_df, nutrition_df, doctor_constraints)

    # Generate base plan
    plan_result = planner.plan(patient, explain=args.explain)

    # 🔥 Automatically enhance with LLM if available
    local_llm_url = os.getenv("LOCAL_LLM_URL", "").strip()
    if diversify_meal_plan and local_llm_url:
        print(f"Using LLM at {local_llm_url} to enhance plan diversity...")
        try:
            plan_result = diversify_meal_plan(plan_result, llm_url=local_llm_url)
            print("✅ LLM diversity enhancement applied successfully.")
        except Exception as e:
            audit_path = out_dir / "diversity_audit.json"
            with open(audit_path, "w") as fh:
                json.dump({"llm_error": str(e)}, fh, indent=2)
            print(f"⚠️ LLM enhancement failed, fallback written to {audit_path}")
    else:
        print("LLM unavailable; proceeding without diversity enhancement.")

    # Write JSON
    json_path = out_dir / "meal_plan.json"
    with open(json_path, "w") as fh:
        json.dump(plan_result, fh, indent=2)

    # Generate report
    report_path = out_dir / "meal_plan_report.md"
    generate_outputs(plan_result, report_path)

    print(f"Wrote {json_path} and {report_path}")


if __name__ == "__main__":
    main()
