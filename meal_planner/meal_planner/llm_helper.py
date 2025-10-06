# meal_planner/llm_helper.py
import json
import requests


def diversify_meal_plan(plan_result, llm_url: str):
    """
    Send meal plan to local LLM API for diversity or optimization suggestions.
    Expects LLM endpoint that accepts JSON body { "prompt": "...", "input": {...} }
    """

    prompt = (
        "You are a nutrition expert. Improve this diabetic meal plan by increasing variety, "
        "maintaining nutritional balance, and keeping meals appropriate for Indian diet patterns. "
        "Return only valid JSON structure, same schema as input."
    )

    try:
        response = requests.post(
            llm_url,
            json={"prompt": prompt, "input": plan_result},
            timeout=60,
        )
        response.raise_for_status()
        result = response.json()

        # LLM returns modified plan or full new one
        if "meal_plan" in result:
            return result["meal_plan"]
        elif "output" in result:
            return result["output"]
        else:
            return result
    except Exception as e:
        raise RuntimeError(f"LLM call failed: {e}")
