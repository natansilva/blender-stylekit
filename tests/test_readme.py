import os
import re
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_readme_example_runs():
    """The "Minimal example" snippet must keep working."""
    text = Path(ROOT, "README.md").read_text(encoding="utf-8")
    section = text.split("## Minimal example", 1)[1]
    code = re.search(r"```python\n(.*?)```", section, re.DOTALL).group(1)
    scope = {}
    exec(code, scope)  # noqa: S102 - running the documented example is the point of this test
    assert [o.name for o in scope["objects"]] == ["crate", "crate_outline"]
