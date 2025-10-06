"""Generate JSON and Markdown report for a plan_result"""
import json
from datetime import date
from typing import Dict, Any

DISCLAIMER = (
    "CLINICAL DISCLAIMER: This meal plan is algorithmically generated and is NOT a prescription. "
    "A licensed clinician (registered dietitian / diabetes specialist) must review and sign off before use. "
    "This tool does NOT provide medication or insulin dosing."
)

def generate_outputs(plan_result: Dict[str, Any], md_path: str):
    # JSON is already written by caller; here produce markdown
    with open(md_path, "w") as fh:
        fh.write(f"# Meal Plan for patient {plan_result.get('patient_id')} ({plan_result.get('date')})\n\n")
        fh.write("## Clinical Disclaimer\n\n")
        fh.write(DISCLAIMER + "\n\n")
        fh.write("## Summary\n\n")
        fh.write(f"- Compliance score: {plan_result.get('compliance_score')}\n")
        if plan_result.get("warnings"):
            fh.write("- Warnings:\n")
            for w in plan_result.get("warnings", []):
                fh.write(f"  - {w}\n")
        fh.write("\n## Meals\n")
        for m in plan_result.get("meals", []):
            fh.write(f"\n### {m['slot_name']} ({m.get('time_window','')})\n")
            fh.write("| food_id | grams | servings | key nutrients |\n")
            fh.write("|---|---:|---:|---|\n")
            for it in m["items"]:
                nut = it.get("nutrients", {})
                nut_summary = f"cal {nut.get('calories',0):.0f}, carb {nut.get('carbs_g',0):.1f}g, prot {nut.get('protein_g',0):.1f}g, fiber {nut.get('fiber_g',0):.1f}g"
                fh.write(f"| {it['food_id']} | {it['grams']:.0f} | {it.get('servings',0):.2f} | {nut_summary} |\n")
            fh.write("\nMeal totals:\n\n")
            mn = m.get("meal_nutrients", {})
            fh.write(f"- calories: {mn.get('calories',0):.0f} kcal\n")
            fh.write(f"- carbs: {mn.get('carbs_g',0):.1f} g\n")
            fh.write(f"- glycemic load (estimated): {mn.get('glycemic_load',0):.1f}\n")
        fh.write("\n## Daily totals\n")
        for k, v in plan_result.get("daily_totals", {}).items():
            fh.write(f"- {k}: {v}\n")
        fh.write("\n## Clinician notes/sign-off\n\n")
        fh.write("**Clinician name:** __________________   **Signature:** __________________   **Date:** ________\n")

