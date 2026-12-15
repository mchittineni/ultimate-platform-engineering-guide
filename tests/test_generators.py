"""Tests for the index and knowledge-graph generators.

The freshness tests run each generator against the real repository, so stale
committed output fails here as well as in the validate job.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from build_knowledge_graph import build_graph, concepts_in
from inject_wikilinks import END, START, apply_block


def run_script(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


class CommittedOutputTests(unittest.TestCase):
    def assert_passes(self, script: str, *args: str) -> None:
        result = run_script(script, *args)
        self.assertEqual(result.returncode, 0, msg=result.stdout + result.stderr)

    def test_content_validation(self):
        self.assert_passes("validate_content.py", "--quiet")

    def test_indexes_are_fresh(self):
        self.assert_passes("generate_indexes.py", "--check")

    def test_knowledge_graph_is_fresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            built = Path(tmp) / "index.html"
            self.assert_passes("build_knowledge_graph.py", "--output", str(built))
            committed = REPO_ROOT / "docs" / "index.html"
            # Not assertEqual: a failure would print two whole HTML pages.
            same = built.read_text(encoding="utf-8") == committed.read_text(encoding="utf-8")
            self.assertTrue(same, "docs/index.html is stale, run scripts/build_knowledge_graph.py")


class KnowledgeGraphTests(unittest.TestCase):
    def test_edges_connect_existing_distinct_questions(self):
        graph = build_graph()
        ids = {node["id"] for node in graph["nodes"]}
        for edge in graph["edges"]:
            self.assertNotEqual(edge["s"], edge["t"])
            self.assertLessEqual({edge["s"], edge["t"]}, ids)

    @unittest.expectedFailure  # issue #6: remove this line when aliases match whole words
    def test_aliases_do_not_match_inside_longer_words(self):
        self.assertEqual(concepts_in("A slow, opaque process."), set())


class RelatedBlockTests(unittest.TestCase):
    BLOCK = f"{START}\nnew\n{END}\n"
    HEADER = "---\ntitle: x\n---\n"

    def test_inserted_above_footer(self):
        out = apply_block(f"{self.HEADER}\ntext\n\n---\nfooter\n", self.BLOCK)
        self.assertEqual(out, f"{self.HEADER}\ntext\n\n{self.BLOCK}\n---\nfooter\n")

    def test_existing_block_is_replaced(self):
        old = f"{self.HEADER}\n{START}\nold\n{END}\n\n---\nfooter\n"
        out = apply_block(old, self.BLOCK)
        self.assertNotIn("old", out)
        self.assertEqual(apply_block(out, self.BLOCK), out)

    @unittest.expectedFailure  # issue #5: remove this line when code fences are respected
    def test_rule_inside_code_fence_is_not_the_footer(self):
        example = "```yaml\na: 1\n---\nb: 2\n```\n"
        self.assertIn(example, apply_block(f"{self.HEADER}\n{example}\n---\nfooter\n", self.BLOCK))


if __name__ == "__main__":
    unittest.main()
