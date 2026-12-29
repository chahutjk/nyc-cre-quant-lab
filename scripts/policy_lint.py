#!/usr/bin/env python3
"""Public Portfolio Policy Linter.

Blocks public commits if any tracked text file contains:
1. GPA references or numeric GPA disclosures.
2. Resume/profile awards or honors sections.
3. Fraternity / Greek-letter organization references.
4. Internal Bursar / financial-aid hold amounts or private Notion/Drive secret strings.
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".pytest_cache", "__pycache__", ".venv", "venv"}
SKIP_FILES = {"policy_lint.py"}

BANNED_PATTERNS = [
    (r"\bgpa\b", "GPA reference prohibited in public material"),
    (r"\b2\.194\b|\b2\.25\b", "Academic grade metric prohibited in public material"),
    (r"\bhonors?\s+and\s+awards?\b|\bawards?\s+&\s+honors?\b|\bdean'?s\s+list\b", "Awards/Honors section prohibited in public material"),
    (r"\bfraternit(y|ies)\b|\balpha\s+kappa\s+psi\b|\bdelta\s+sigma\s+pi\b|\bsigma\s+alpha\b", "Fraternity affiliation prohibited in public material"),
    (r"\bbursar\b|\bcunyfirst\b|\b2,930\.83\b", "Private university ops/hold detail prohibited in public repo"),
    (r"ntn_[A-Za-z0-9]{20,}|secret_[A-Za-z0-9]{20,}|PRIVATE KEY-----", "Hardcoded secret or private key detected"),
]


def main() -> int:
    violations: list[str] = []
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.name in SKIP_FILES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        for pattern, reason in BANNED_PATTERNS:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                line_no = text[: match.start()].count("\n") + 1
                rel = path.relative_to(ROOT)
                violations.append(f"{rel}:{line_no}: {reason} (matched '{match.group(0)}')")

    if violations:
        print("PUBLIC PORTFOLIO POLICY LINT FAILED:", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        return 1

    print("Public portfolio policy lint passed (0 violations).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
