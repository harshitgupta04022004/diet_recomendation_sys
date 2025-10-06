import pytest
import json
from pathlib import Path
import pandas as pd

@pytest.fixture
def sample_dir(tmp_path):
    # copy sample_data into tmp_path if needed
    base = Path(__file__).parents[1] / "sample_data"
    return base

