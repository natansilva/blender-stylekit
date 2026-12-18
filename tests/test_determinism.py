import json
import os
import subprocess
import sys

import pytest

FIGURE = os.path.join(os.path.dirname(__file__), "figure.py")


@pytest.mark.parametrize("style_name", ["atlas", "toon"])
def test_builds_repeat_across_processes(style_name, tmp_path):
    """Hash randomisation and bevel's element order differ between processes; the output must not."""
    results = []
    for i in range(3):
        out = tmp_path / f"{i}.json"
        subprocess.run([sys.executable, FIGURE, style_name, str(out)], check=True, capture_output=True)
        results.append(json.loads(out.read_text()))
    assert results[0] == results[1] == results[2]
