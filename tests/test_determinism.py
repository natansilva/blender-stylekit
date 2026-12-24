import json
import os
import subprocess
import sys
import time

import pytest

FIGURE = os.path.join(os.path.dirname(__file__), "figure.py")
RIGGED_FIGURE = os.path.join(os.path.dirname(__file__), "rigged_figure.py")


@pytest.mark.parametrize("style_name", ["atlas", "toon"])
def test_builds_repeat_across_processes(style_name, tmp_path):
    """Hash randomisation and bevel's element order differ between processes; the output must not."""
    results = []
    for i in range(3):
        out = tmp_path / f"{i}.json"
        subprocess.run([sys.executable, FIGURE, style_name, str(out)], check=True, capture_output=True)
        results.append(json.loads(out.read_text()))
    assert results[0] == results[1] == results[2]


def test_rigged_builds_repeat_across_processes(tmp_path):
    """The starts are seconds apart, which would show anything seeded by the clock."""
    results = []
    for i in range(3):
        out = tmp_path / f"{i}.glb"
        run = subprocess.run([sys.executable, RIGGED_FIGURE, str(out)], check=True, capture_output=True, text=True)
        prints = [line for line in run.stdout.splitlines() if line.startswith("FINGERPRINT")]
        results.append((prints, out.read_bytes()))
        time.sleep(1.1)
    assert results[0][0] and results[0] == results[1] == results[2]
