#!/usr/bin/env python3
"""Check that acceptance criteria and tests refer to each other."""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
AC = re.compile(r"\bAC-\d{3}-\d{2}-\d+\b")
DEFINITION = re.compile(r"^\s*[-*]\s+(AC-\d{3}-\d{2}-\d+)\b(.*)$", re.M)
SKIP = re.compile(r"\((manual|withdrawn)\)", re.I)
STATUS = re.compile(r"^Status:\s*(\w+)", re.M)

defined, must_have_test, errors = {}, set(), []

for spec in sorted(ROOT.glob("docs/specs/*/spec.md")):
    text = spec.read_text(encoding="utf-8")
    status = STATUS.search(text)
    if not status:
        errors.append(f"{spec}: no 'Status:' line")
    for ac, rest in DEFINITION.findall(text):
        if ac in defined:
            errors.append(f"{ac}: defined twice ({defined[ac]} and {spec})")
        defined[ac] = spec
        if status and status[1] == "Implemented" and not SKIP.search(rest):
            must_have_test.add(ac)

cited = {}
for path in sorted((ROOT / "tests").rglob("*")):
    if path.is_file():
        for ac in AC.findall(path.read_text(encoding="utf-8", errors="ignore")):
            cited.setdefault(ac, path)

errors += [f"{ac}: cited in {cited[ac]} but not in any spec" for ac in sorted(cited.keys() - defined.keys())]
errors += [f"{ac}: in {defined[ac]} but has no test" for ac in sorted(must_have_test - cited.keys())]

print("\n".join(errors) or f"Traceability OK: {len(defined)} criteria, {len(cited)} cited in tests")
sys.exit(bool(errors))
