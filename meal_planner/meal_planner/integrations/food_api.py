"""
Stubs and example connectors for external nutrition sources (USDA, Nutritionix, Edamam).
APIs require keys in environment variables. Implemented as examples only.
"""
import os
import requests

USDA_KEY = os.getenv("USDA_API_KEY", "")

def lookup_usda_by_name(name: str):
    if not USDA_KEY:
        raise RuntimeError("USDA API key not configured")
    # example call (not executed by default). Placeholder - show how to do it.
    url = "https://api.nal.usda.gov/fdc/v1/foods/search"
    params = {"api_key": USDA_KEY, "query": name, "pageSize": 1}
    r = requests.get(url, params=params, timeout=10)
    if r.status_code != 200:
        return None
    data = r.json()
    if "foods" in data and data["foods"]:
        return data["foods"][0]
    return None

