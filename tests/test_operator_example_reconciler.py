"""Guard the Go reconciler example in the Kubernetes operator page.

The reconciler must add its finalizer before it creates any child object,
because it removes the finalizer on delete. Without an added finalizer the API
server deletes the object at once and cleanupExternal never runs.

Child objects must also be applied on every reconcile rather than created once,
so spec changes and manual drift are corrected.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "kubernetes-platform" / "when-should-you-write-a-kubernetes-operator.md"
GO_BLOCK = re.compile(r"```go\n(.*?)\n```", re.DOTALL)


def reconciler_source() -> str:
    text = PAGE.read_text(encoding="utf-8")
    for block in GO_BLOCK.findall(text):
        if "func (r *ServiceReconciler) Reconcile" in block:
            return block
    raise AssertionError("no Go Reconcile example found in the operator page")


class OperatorReconcilerExampleTest(unittest.TestCase):
    def test_finalizer_added_before_children_and_children_applied(self) -> None:
        code = reconciler_source()
        finalizer_at = code.find("controllerutil.AddFinalizer(")
        loop_at = code.find("for _, obj := range r.desiredObjects(")
        self.assertTrue(
            finalizer_at != -1 and loop_at != -1 and finalizer_at < loop_at,
            "expected AddFinalizer before the desired-objects loop, "
            f"got AddFinalizer at {finalizer_at} and loop at {loop_at}",
        )
        loop_body = code[loop_at:]
        self.assertNotIn(
            "CreateOrUpdate",
            loop_body,
            "expected no CreateOrUpdate in the desired-objects loop",
        )
        patch_at = loop_body.find("r.Patch(")
        self.assertNotEqual(patch_at, -1, "expected r.Patch inside the desired-objects loop")
        patch_call = loop_body[patch_at : loop_body.find("\n", patch_at)]
        self.assertIn(
            "client.Apply",
            patch_call,
            "expected server-side apply (client.Apply) in the desired-objects loop",
        )
        self.assertIn(
            "client.ForceOwnership",
            patch_call,
            "expected client.ForceOwnership so manual drift is reverted",
        )
        self.assertNotEqual(
            loop_body.find("SetGroupVersionKind("),
            -1,
            "expected apiVersion/kind set on each object before applying",
        )
        self.assertLess(
            loop_body.find("SetGroupVersionKind("),
            patch_at,
            "expected apiVersion/kind set before the apply call",
        )


if __name__ == "__main__":
    unittest.main()
