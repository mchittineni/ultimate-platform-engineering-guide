"""Tests for the index and knowledge-graph generators.

The freshness tests run each generator against the real repository, so stale
committed output fails here as well as in the validate job.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from build_knowledge_graph import _ALIAS_STEMS, CONCEPTS, build_graph, concepts_in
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

    def test_aliases_do_not_match_inside_longer_words(self):
        for word in ("slow", "slower", "slots", "slogan", "slightly", "slice", "opaque", "spanning"):
            with self.subTest(word=word):
                self.assertEqual(concepts_in(word), set())

    def test_aliases_match_whole_words_and_plural_variants(self):
        for text, concept in (
            ("SLOs", "slo and error budget"),
            ("SLIs", "slo and error budget"),
            ("Use OPA.", "policy as code"),
            ("Distributed spans", "tracing"),
            ("Two service-meshes", "network isolation"),
            ("bin-packing", "capacity and quotas"),
            ("bin-packed", "capacity and quotas"),
            ("Alerting", "alerting"),
            ("PostgreSQL", "datastores"),
            ("Caching", "caching"),
            ("Cached", "caching"),
            ("Regulatory", "compliance"),
            ("Namespaced", "namespaces"),
            ("Mandated", "adoption and mandates"),
            ("software catalogue", "service catalog"),
        ):
            with self.subTest(text=text):
                self.assertIn(concept, concepts_in(text))

    def test_explicit_stems_refer_to_declared_aliases(self):
        aliases = {alias for concept_aliases in CONCEPTS.values() for alias in concept_aliases}
        self.assertFalse(_ALIAS_STEMS - aliases)

    def test_explicit_stems_continue_to_match(self):
        for text, concept in (
            ("Reconcilers", "reconciliation"),
            ("multi-tenancy", "multi-tenancy"),
            ("multitenant", "multi-tenancy"),
            ("autoscaling", "autoscaling"),
            ("cost optimization", "finops"),
            ("deprecated", "deprecation and migration"),
            ("team topologies", "team topologies"),
        ):
            with self.subTest(text=text):
                self.assertIn(concept, concepts_in(text))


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


class GraphTouchTests(unittest.TestCase):
    def test_canvas_disables_browser_touch_gestures(self):
        from build_knowledge_graph import render

        page = render(build_graph(), "constellation")
        self.assertTrue(
            re.search(r"canvas\{[^}]*touch-action:none", page),
            msg="graph canvas rule lacks touch-action:none, so the browser takes over drags",
        )

    def test_cancelled_pointer_clears_dragged_node(self):
        from build_knowledge_graph import render

        page = render(build_graph(), "constellation")
        self.assertTrue(
            re.search(r"addEventListener\('pointercancel'[^;]*dragging = null", page),
            msg="graph has no pointercancel handler that clears dragging",
        )


if __name__ == "__main__":
    unittest.main()
