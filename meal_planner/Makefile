.PHONY: run test lint docker

run:
	python plan.py --patient sample_data/patient.json --foods sample_data/foods.csv --nutrition sample_data/nutrition.csv --mode rule

test:
	pytest -q

docker:
	docker build -t meal_planner:latest .
	docker run --rm -it -v $(pwd)/sample_data:/app/sample_data meal_planner:latest python plan.py --patient sample_data/patient.json --foods sample_data/foods.csv --nutrition sample_data/nutrition.csv --mode optimizer

