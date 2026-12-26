"""Regression test for the GCP organisation policy example in the folders answer.

`in:eu-west1-locations` is not a value group in the restrict-locations
constraint. The Belgium group is `in:europe-west1-locations`.
"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PAGE = (
    REPO_ROOT
    / "gcp-platform-engineering"
    / "how-do-you-structure-a-gcp-platform-with-folders-projects-and-organisation-policies.md"
)


class GcpLocationGroupTests(unittest.TestCase):
    def test_belgium_location_group_is_europe_west1(self):
        text = PAGE.read_text(encoding="utf-8")
        self.assertNotIn("in:eu-west1-locations", text)
        self.assertIn("in:europe-west1-locations", text)


if __name__ == "__main__":
    unittest.main()
