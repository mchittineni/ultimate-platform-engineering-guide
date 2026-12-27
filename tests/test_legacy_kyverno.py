"""Guard against examples that use Kyverno's legacy policy types.

Kyverno 1.20 stopped running kyverno.io/v1 policies, so an example that
applies one fails with the CLI. Examples must use the policies.kyverno.io
CEL types instead.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEGACY = re.compile(r"^\s*apiVersion:\s*kyverno\.io/v1\s*$", re.MULTILINE)


class LegacyKyvernoExampleTests(unittest.TestCase):
    def test_no_example_uses_legacy_kyverno_policy_types(self):
        offenders = []
        for path in sorted(ROOT.rglob("*.md")):
            if "node_modules" in path.parts or ".git" in path.parts:
                continue
            if LEGACY.search(path.read_text(encoding="utf-8")):
                offenders.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(
            offenders,
            [],
            "examples still use legacy kyverno.io/v1 policy types (Kyverno 1.20 does not run them): "
            + ", ".join(offenders),
        )


if __name__ == "__main__":
    unittest.main()
