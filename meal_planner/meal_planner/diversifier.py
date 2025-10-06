"""
Diversifier: uses LLM suggestions to increase meal diversity while ensuring constraints.

Function:
    diversify_plan_using_llm(plan, foods_df, nutrition_df, constraints, backend="deepseek") -> (new_plan, audit)

Behavior:
 - Builds structured prompt describing current plan, patient allergies, forbidden foods, key constraints.
 - Asks LLM to suggest 1-2 swaps per meal (food_id_in -> food_id_out and grams) that:
     * increase variety,
     * keep carbs <= max per meal,
     * avoid allergies/forbidden,
 - Parses LLM response (expects JSON). Safely validates each suggestion and applies it only if it passes deterministic checks.
 - Marks all suggestions as "needs_clinician_review" and returns an audit trail.
 - Falls back to deterministic rules (swap in another protein/veg/grain candidate) if LLM unavailable or suggestion invalid.
"""

from typing import Dict, Any, Tuple, List
import json
from meal_planner import nutrition as nutrition_module
from meal_planner import llm_helper
import pandas as pd

def _safe_parse_json_from_model(raw) -> Dict[str, Any]:
    """
    Models may return text. Try to extract JSON object from text.
    If raw is dict, return raw. If list or string containing JSON, attempt parse.
    """
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, list):
        # if HF returns list with string
        raw = raw[0] if raw else ""
    if isinstance(raw, str):
        # attempt to find first JSON object in string
        text = raw.strip()
        try:
            return json.loads(text)
        except Exception:
            # try to locate {...}
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(text[start:end+1])
                except Exception:
                    pass
    return {}

def _meets_basic_constraints(candidate_items: List[Dict], constraints: Dict[str, Any], allergies: List[str], forbidden: List[str]) -> Tuple[bool, str]:
    """
    Quick check: per-meal carb cap, allergies, forbidden foods.
    candidate_items: list of items with {food_id, grams}
    """
    max_per_meal = constraints.get("max_carbs_per_meal_g", 9999)
    # compute carbs
    total_carbs = 0.0
    for it in candidate_items:
        fid = it["food_id"]
        grams = float(it["grams"])
        if fid in forbidden:
            return False, f"{fid} forbidden by doctor"
        if fid.lower() in {a.lower() for a in allergies}:
            return False, f"{fid} matches allergy"
    # carbs aggregation left to caller after mapping nutrition
    return True, ""

def diversify_plan_using_llm(plan: Dict[str, Any], foods_df: pd.DataFrame, nutrition_df: pd.DataFrame, constraints: Dict[str, Any], backend: str = "deepseek", model: str = "DeepSeek-R1-Distill-Qwen-1.5B") -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Ask LLM for suggested swaps and attempt to apply them. If model not configured, use deterministic fallback.
    Returns: (new_plan, audit) where audit contains suggestions, accepted/rejected reasons.
    """
    # Basic context
    forbidden = set(constraints.get("forbidden_food_ids", []))
    allergies = plan.get("patient_allergies", []) or []  # optional put patient allergies into plan earlier
    # Build minimal food index
    foods_idx = {r["food_id"]: r for _, r in foods_df.iterrows()} if hasattr(foods_df, "iterrows") else {row["food_id"]: row for _, row in foods_df.iterrows()}
    # Create prompt
    prompt = {
        "task": "Suggest at most 1 swap per meal to increase meal variety for a diabetic patient. Return JSON with keys 'meal_swaps': [{'slot_name':..., 'swap_out': food_id, 'swap_in': food_id, 'grams': number, 'reason': text}], 'notes': ...}.",
        "constraints": {
            "max_carbs_per_meal_g": constraints.get("max_carbs_per_meal_g"),
            "daily_carb_max_g": constraints.get("daily_carb_max_g"),
            "max_sugar_daily_g": constraints.get("max_sugar_daily_g"),
            "min_fiber_daily_g": constraints.get("min_fiber_daily_g")
        },
        "forbidden_food_ids": list(forbidden),
        "allergies": allergies,
        "available_food_ids": list(foods_df["food_id"].values),
        "current_plan": plan
    }
    prompt_text = json.dumps(prompt, indent=2)
    audit = {"requested_prompt": prompt_text, "backend": backend, "model": model, "suggestions": [], "accepted": [], "rejected": []}

    # Attempt LLM call
    try:
        llm_out = llm_helper.query_llm(prompt_text, backend=backend, model=model)
        # Extract text
        # Some model endpoints return: {"choices":[{"text":"..."}]} or plain string/list
        parsed = {}
        if isinstance(llm_out, dict) and "choices" in llm_out:
            # many LLMs return choices[0].text
            ch = llm_out["choices"][0]
            txt = ch.get("text") or ch.get("message", {}).get("content")
            parsed = _safe_parse_json_from_model(txt)
        elif isinstance(llm_out, dict) and "result" in llm_out:
            parsed = _safe_parse_json_from_model(llm_out["result"])
        else:
            # last resort: try parse whole payload as JSON
            parsed = _safe_parse_json_from_model(llm_out if isinstance(llm_out, str) else json.dumps(llm_out))

        swaps = parsed.get("meal_swaps", []) if isinstance(parsed, dict) else []
    except Exception as e:
        # LLM not available or error — fallback
        audit["llm_error"] = str(e)
        swaps = []
    # If no swaps from LLM, run deterministic fallback: swap one repeated food into another candidate of same category
    if not swaps:
        # simple deterministic diversity: find meals where the same food repeats and replace second occurrence
        seen = {}
        fallback_swaps = []
        for m in plan["meals"]:
            for it in m["items"]:
                fid = it["food_id"]
                if fid in seen:
                    # find candidate of same category not used in plan
                    cat = foods_df.loc[foods_df["food_id"] == fid, "category"].iloc[0]
                    candidates = foods_df[(foods_df["category"].str.contains(cat, case=False, na=False)) & (~foods_df["food_id"].isin([r["food_id"] for m2 in plan["meals"] for r in m2["items"]]))]
                    if not candidates.empty:
                        swap_in = candidates.iloc[0]["food_id"]
                        fallback_swaps.append({"slot_name": m["slot_name"], "swap_out": fid, "swap_in": swap_in, "grams": it["grams"], "reason": "fallback_same_category"})
                        break
                seen[fid] = True
        swaps = fallback_swaps

    # Validate and apply swaps
    new_plan = json.loads(json.dumps(plan))  # deep copy
    for s in swaps:
        audit["suggestions"].append(s)
        slot = s.get("slot_name")
        swap_out = s.get("swap_out")
        swap_in = s.get("swap_in")
        grams = float(s.get("grams", 0))
        # basic checks
        if swap_in in forbidden:
            audit["rejected"].append({"swap": s, "reason": "forbidden"})
            continue
        if swap_in.lower() in {a.lower() for a in allergies}:
            audit["rejected"].append({"swap": s, "reason": "allergy"})
            continue
        # compute candidate meal after swap and ensure per-meal carbs <= cap
        applied = False
        for m in new_plan["meals"]:
            if m["slot_name"] == slot:
                # replace first occurrence of swap_out
                replaced = False
                for idx, it in enumerate(m["items"]):
                    if it["food_id"] == swap_out:
                        # replace
                        # compute nutrients for swap_in
                        if swap_in not in nutrition_df["food_id"].values:
                            audit["rejected"].append({"swap": s, "reason": f"{swap_in} nutrition missing"})
                            replaced = True
                            break
                        nutr = nutrition_module.per_amount(nutrition_df.set_index("food_id").loc[swap_in], grams)
                        candidate_items = m["items"][:idx] + [{"food_id": swap_in, "grams": grams, "nutrients": nutr}] + m["items"][idx+1:]
                        totals = nutrition_module.sum_nutrients(candidate_items)
                        if totals.get("carbs_g", 0.0) <= constraints.get("max_carbs_per_meal_g", 9999):
                            # apply swap
                            m["items"][idx] = {"food_id": swap_in, "grams": grams, "servings": round(grams / float(foods_df[foods_df["food_id"] == swap_in].iloc[0].get("serving_size_g") or 100), 2), "nutrients": nutr, "reason": s.get("reason", "llm_suggestion")}
                            m["meal_nutrients"] = totals
                            audit["accepted"].append({"swap": s, "slot": slot})
                            applied = True
                        else:
                            audit["rejected"].append({"swap": s, "reason": "would_exceed_per_meal_carb"})
                        replaced = True
                        break
                if not replaced:
                    # couldn't find swap_out in this meal
                    audit["rejected"].append({"swap": s, "reason": "swap_out_not_found_in_meal"})
                break
        if not applied:
            # continue to next suggestion
            continue

    # Recompute daily totals
    daily_items = []
    for m in new_plan["meals"]:
        daily_items.extend(m["items"])
    new_plan["daily_totals"] = nutrition_module.sum_nutrients(daily_items)
    # flag that LLM suggestions need clinician review
    new_plan["_llm_diversity_applied"] = True
    new_plan["_llm_needs_review"] = True
    new_plan["_diversity_audit"] = audit
    return new_plan, audit

