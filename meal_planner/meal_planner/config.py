# DEFAULT_MEAL_SLOTS = [
#     {"name": "Breakfast", "time_window": "07:00-08:00"},
#     {"name": "Mid-Morning", "time_window": "10:00-11:00"},
#     {"name": "Lunch", "time_window": "13:00-14:00"},
#     {"name": "Evening", "time_window": "18:30-19:30"},
# ]
DEFAULT_MEAL_SLOTS = [
    {"name": "Early Morning", "time_window": "06:30-07:00"},
    {"name": "Breakfast", "time_window": "08:00-09:00"},
    {"name": "Lunch", "time_window": "12:30-13:30"},
    {"name": "Afternoon", "time_window": "16:00-16:30"},
    {"name": "Evening", "time_window": "18:30-19:30"},
    {"name": "Dinner", "time_window": "20:00-21:00"},
    {"name": "Bedtime", "time_window": "22:00-22:30"},
]

# portion granularity: servings expressed in 0.1 increments (i.e., 10g steps if serving_size exists)
PORTION_STEP = 0.1

