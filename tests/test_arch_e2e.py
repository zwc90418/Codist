"""ARCH 收口 e2e：注册、CAS、评审、重建串一遍（DRW-0010/T04；M4.2 升 ``@3``）。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_cas, arch_register, arch_review, arch_schema, arch_truth
from codist.ledger_store import Ledger

PRD_HASH = "f" * 64
BLOCK = {
    "schema": "codist/arch@3", "arch_id": "ARCH-0002", "revision": 1, "title": "e2e",
    "components": [{"id": "core"}],
    "layers": [{"id": "domain", "role": "domain", "definition": "领域规则",
                "depends_on": [], "rejects": ["含 I/O 的模块"]},
               {"id": "cli", "role": "delivery", "definition": "交付入口",
                "depends_on": ["domain"], "rejects": ["领域规则"]}],
    "modules": [{"id": "m", "component": "core", "layer": "domain"}],
    "drivers": [{"id": "D1", "priority": 1, "scenario": "s", "budget": "b"}],
    "conflict_rule": "安全优先",
    "adrs": [{"gap": "g", "options": "o", "decision": "d", "owner": "op",
              "revisit": "当并发 > 100 时重审"}],
    "technology": [{"point": point, "na": True, "reason": "e2e 样例"}
                   for point in arch_schema.TECH_POINT_IDS],
    "build_buy": [{"need": "样例", "options": ["自造"], "chosen": "自造", "license": "n/a",
                   "maintenance": "n/a", "exit_cost": "n/a", "rejected_reason": "没有可复用项"}],
    "confirmation": {"by": "operator", "at": "2026-11-05T00:00:00+08:00"},
    "prd": {"id": "PRD-0001", "rev": 17, "hash": PRD_HASH},
    "current_state": [{"claim": "c", "evidence": [{"path": "x.py", "line": 1}]}],
}


class E2ETest(unittest.TestCase):
    def test_register_cas_review_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x.py").write_text("x\n", encoding="utf-8")
            (root / "prd").mkdir()
            (root / "prd/REGISTRY.json").write_text(json.dumps({
                "schema": "codist/prd-registry@1",
                "entries": [{"prd_id": "PRD-0001", "revision": 17, "prd_hash": PRD_HASH}],
            }), encoding="utf-8")
            path = root / "ARCH-0002.md"
            text = "```codist-arch\n" + json.dumps(BLOCK) + "\n```\n"
            path.write_text(text, encoding="utf-8")
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(result["ok"], result)
            # 快照是整份正文，事件里的 sha256 与文件字节一致（REQ-96）。
            snapshot = result["snapshot"]
            self.assertEqual(snapshot["path"], "arch/ARCH-0002.rev1.md")
            self.assertEqual((root / snapshot["path"]).read_text(encoding="utf-8"), text)
            events = Ledger(root).verified_events()
            rebuilt = arch_truth.rebuild(events, {result["arch_hash"]: BLOCK, "orphan": {}})
            self.assertIn(result["arch_hash"], rebuilt["kept"])
            self.assertEqual(rebuilt["orphans"], ["orphan"])
            with self.assertRaises(arch_cas.CasConflict):
                arch_cas.compare_head("a", "b")
            self.assertEqual(arch_review.check_adrs(BLOCK), [])
            # 只凭事件 + 快照能重建投影（REQ-96 / AC-116）。
            projection = arch_register.rebuild_file(root)
            self.assertTrue(projection["ok"], projection)
            self.assertEqual(projection["registry"]["archs"][0]["snapshot"], snapshot)


if __name__ == "__main__":
    unittest.main()
