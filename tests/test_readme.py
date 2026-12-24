import os
import re
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_example(heading):
    """Run the first snippet after a heading of the README, which must keep working."""
    text = Path(ROOT, "README.md").read_text(encoding="utf-8")
    code = re.search(r"```python\n(.*?)```", text.split(heading, 1)[1], re.DOTALL).group(1)
    scope = {}
    exec(code, scope)  # noqa: S102 - running the documented example is the point of these tests
    return scope


def test_minimal_example_runs():
    scope = run_example("## Minimal example")
    assert [o.name for o in scope["objects"]] == ["crate", "crate_outline"]


def test_character_example_runs(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    run_example("## Characters")
    assert Path("arm.glb").stat().st_size > 0
