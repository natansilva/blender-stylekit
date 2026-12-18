import os
import re
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_readme_example_runs():
    """The "Uso mínimo" snippet must keep working."""
    text = Path(ROOT, "README.md").read_text(encoding="utf-8")
    section = text.split("## Uso mínimo", 1)[1]
    code = re.search(r"```python\n(.*?)```", section, re.DOTALL).group(1)
    scope = {}
    exec(code, scope)  # noqa: S102 - running the documented example is the point of this test
    assert [o.name for o in scope["objects"]] == ["caixote", "caixote_outline"]
