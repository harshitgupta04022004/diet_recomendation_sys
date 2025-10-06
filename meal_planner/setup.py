from setuptools import setup, find_packages

setup(
    name="meal_planner",
    version="0.1.0",
    description="Hospital diabetic 4-meal planner",
    packages=find_packages(exclude=("tests", "out", "meal_out")),
    include_package_data=True,
    install_requires=[
        # keep minimal here; actual list in requirements.txt
    ],
)
