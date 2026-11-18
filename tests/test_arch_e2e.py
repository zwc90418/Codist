"""ARCH 收口 e2e：注册、CAS、评审、重建串一遍（DRW-0010/T04；M4.2 升 ``@3``）。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_cas, arch_register, arch_review, arch_schema, arch_truth
from codist.ledger_store import Ledger

from tests.test_arch_register import PRD_HASH, write_prd_registry
from tests.design_chain_support import arch_block, clock_modules, write_clock_sources

BLOCK = arch_block(**{
    "schema": arch_schema.SCHEMA, "arch_id": "ARCH-0002", "revision": 1, "title": "e2e",
    "components": [{"id": "core", "req_refs": ["REQ-01"], "rejects": ["领域内直接读盘"]}],
    "layers": [{"id": "domain", "role": "domain", "definition": "领域规则",
                "depends_on": [], "rejects": ["含 I/O 的模块"]},
               {"id": "cli", "role": "delivery", "definition": "交付入口",
                "depends_on": ["domain"], "rejects": ["领域规则"]}],
    "modules": [{"id": "m", "component": "core", "layer": "domain", "status": "planned"}]
               + clock_modules("core"),
    "target_state": [{"id": "T1", "statement": "规划模块", "modules": ["m"], "req_refs": ["REQ-01"]}],
    "drivers": [{"id": "D1", "priority": 1, "scenario": "s", "budget": "b", "calibrated": True}],
    "conflict_rule": "安全优先",
    "adrs": [{"gap": "g", "options": "o", "decision": "d", "owner": "op",
              "revisit": "当并发 > 100 时重审"}],
    "technology": [{"point": point, "na": True, "reason": "e2e 样例"}
                   for point in arch_schema.TECH_POINT_IDS],
    "build_buy": [{"need": "样例", "options": ["自造"], "chosen": "自造", "license": "n/a",
                   "maintenance": "n/a", "exit_cost": "n/a", "rejected_reason": "没有可复用项"}],
    "confirmation": {"by": "operator", "at": "2026-11-05T00:00:00+08:00"},
    "prd": {"id": "PRD-0001", "rev": 17, "hash": PRD_HASH},
    "current_state": [{"claim": "c", "evidence": [
        {"path": "src/codist/declarations.py", "line": 1, "kind": "code"},
    ]}],
})


class E2ETest(unittest.TestCase):
    def test_register_cas_review_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_clock_sources(root)
            write_prd_registry(root)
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
