"""Guard against CEL examples that read a label without checking it exists.

In CEL, indexing a missing map key is an error. A ValidatingAdmissionPolicy
with failurePolicy: Fail refuses the request when its expression errors, so
an example that reads an environment label without checking for it blocks
every resource that has no such label.

Each label lookup in these pages must be inside a CEL expression that also
contains, before the lookup, both a has() check on the same labels map and a
key-membership test for the same literal key. The guard must be in the same
expression as the lookup, not merely nearby in the page.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = [
    "control-planes-and-abstractions/how-do-you-handle-resource-deletion-safely-in-a-control-plane.md",
    "control-planes-and-abstractions/how-do-you-provide-self-service-infrastructure-without-handing-out-cloud-credentials.md",
]
# Any indexed label lookup, e.g. X.metadata.labels['k'] or X.metadata.labels[key].
LABEL_LOOKUP = re.compile(r"(\w+)\.metadata\.labels\[([^\]\n]*)\]")
LITERAL_KEY = re.compile(r"""^\s*(['"])([^'"]+)\1\s*$""")
EXPRESSION_START = "expression:"


def expression_text_before(text: str, pos: int) -> str | None:
    """Return the text of the CEL expression that contains position pos.

    The expression starts at the last 'expression:' key before pos. Returns
    None when there is no such key before pos.
    """
    start = text.rfind(EXPRESSION_START, 0, pos)
    if start == -1:
        return None
    return text[start:pos]


class UnguardedLabelLookupTests(unittest.TestCase):
    def test_every_label_lookup_is_guarded(self):
        offenders = []
        for page in PAGES:
            text = (ROOT / page).read_text(encoding="utf-8")
            for match in LABEL_LOOKUP.finditer(text):
                obj, raw_key = match.group(1), match.group(2)
                line = text.count("\n", 0, match.start()) + 1
                where = f"{page}:{line}: {match.group(0)}"
                key_match = LITERAL_KEY.match(raw_key)
                if key_match is None:
                    offenders.append(f"{where} (label key is not a quoted literal)")
                    continue
                key = key_match.group(2)
                scope = expression_text_before(text, match.start())
                if scope is None:
                    offenders.append(f"{where} (not inside a CEL expression)")
                    continue
                has_guard = re.search(
                    rf"has\(\s*{re.escape(obj)}\.metadata\.labels\s*\)", scope
                )
                in_guard = re.search(
                    rf"""(['"]){re.escape(key)}\1\s+in\s+{re.escape(obj)}\.metadata\.labels""",
                    scope,
                )
                if not (has_guard and in_guard):
                    offenders.append(f"{where} (no has() and key check in the same expression)")
        self.assertEqual(
            offenders,
            [],
            "unguarded label lookup (a missing label is an evaluation error): "
            + "; ".join(offenders),
        )


if __name__ == "__main__":
    unittest.main()
