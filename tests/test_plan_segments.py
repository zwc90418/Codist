"""T04：派生视图跨段读取与 CLI 拒绝路径的离线收据。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist.ledger_store import Ledger
from codist.ledger_core import verify_chain
from codist.plan_inputs import derive, load_events, load_prd
from codist.plan_render import render
from codist.prd_checks import check_consistency, check_semantics
from codist.prd_schema import check_ids, check_structure
from tests.test_ledger_split import seed, write_events

ROOT = Path(__file__).resolve().parents[1]
STALE_PLAN = ROOT / "tests/fixtures/stale-plan"

# 仅 IO、恢复面及逐一登记的既有测试可直接操作段；不按 test 名称通配放行。
DIRECT_ACCESS_ALLOWLIST = frozenset({
    "src/codist/ledger_store.py",
    "src/codist/_ledger_recover.py",
    # T03 的对账读账本段以定位在途 dispatch.started；只读，不写账本。
    "src/codist/supervisor_loop.py",
    # T05 信封发布端只读账本核验 note.recorded/proposal.raised 的追加，不写账本。
    "src/codist/worker.py",
    "tests/test_ledger.py",
    "tests/test_ledger_e2e.py",
    "tests/test_ledger_recover.py",
    "tests/test_ledger_split.py",
    "tests/test_ledger_read.py",
    "tests/test_ledger_capability_denied.py",
    "tests/test_gitignore_lock_rule.py",
    "tests/test_drawing_audit.py",
    "tests/test_ledger_busy_real.py",
    "tests/test_revision_rewritten_paths.py",
    "tests/test_negative_cli.py",
    "tests/test_milestones.py",
    "tests/test_plan.py",
    "tests/test_plan_segments.py",
    "tests/test_prd_register.py",
    # T02 用临时根的空 current.jsonl 证明「空转 tick 零账本写入」，不触碰仓库账本。
    "tests/test_supervisor_loop.py",
    # T04 队列用例在临时根里直读 ledger/current.jsonl 造在途/已终态事实，不触碰仓库账本。
    "tests/test_supervisor_queue.py",
    "tests/test_watermark.py",
    # DRW-0014 rev3 的 PlanTest 在临时根里布置初态（已注册 rev2 + 未注册 rev3 草稿），
    # 直接写该根的 ledger/current.jsonl；不触碰仓库账本。
    "tests/drw0014_rev3_probes.py",
})
# 存量展示文案只按完整行放行；在这两个模块新增直读代码仍会失败。
DISPLAY_REFERENCES = {
    "src/codist/ledger_codes.py": {
        '"E_LEDGER_MISSING": {"fix": "指定含 ledger/current.jsonl 的账本根；缺段交由恢复任务处理，不创建空段冒充。"},',
    },
    "src/codist/plan_render.py": {
        '"| 注册状态 | `prd/REGISTRY.json`、`drawings/REGISTRY.json` 与 `ledger/current.jsonl` |",',
    },
    # T07：空骨架回归在临时仓里造 HEAD/archive/current.jsonl 三种损坏形态，只作名字引用。
    "tests/test_ledger_view.py": {
        'for name in ("HEAD.json", "archive", "current.jsonl"):',
    },
    # 随 99298ed 更新：预检负例只声明受保护路径，不读写段。
    "tests/test_next_preflight.py": {
        'for pattern in ("ledger/current.jsonl", "ledger/**"):',
        'path = "ledger/current.jsonl"',
    },
    # 随 c8e5558 更新：评审夹具只检查临时根没有生成账本段。
    "tests/test_review_lenses.py": {
        'self.assertFalse((root / "ledger" / "current.jsonl").exists())',
    },
    # T05：只断言临时根 denylist 的键名，不读写账本段。
    "tests/test_supervisor_wake.py": {
        'self.assertIn("ledger/current.jsonl", json.loads((run_dir / "denylist-before.json").read_bytes()))',
    },
    # DRW-0026/T03：仅测试注释描述场景，不直读仓库账本段。
    "tests/test_ledger_query.py": {
        "# 3. Rotate again so current.jsonl is 0 bytes (all events in multiple archive segments) + delete HEAD.json",
        "# Case 3: Missing archived segment (current.jsonl starts at seq > 1) + no HEAD.json",
        "# Case 4: Tamper current.jsonl payload + no HEAD.json",
        "# Case 5: Partial/corrupt JSON tail appended to current.jsonl + no HEAD.json",
        "# Case 6: Restore current + HEAD.json, then truncate last complete line of current.jsonl (HEAD vs chain mismatch)",
    },
}


class PlanSegmentsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        shutil.copytree(STALE_PLAN, self.root, dirs_exist_ok=True)
        self.ledger = Ledger(self.root)

    def snapshot(self, root: Path) -> dict[str, bytes]:
        # 锁文件不算写产物：plan 与写者共用一把锁，跑完会留下空的 .lock。
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and path.name != ".lock"
        }

    def cli(self, root: Path) -> subprocess.CompletedProcess[str]:
        before = self.snapshot(root)
        environment = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "codist.plan", "--check", "--root", str(root)],
            cwd=ROOT, env=environment, capture_output=True, text=True,
            encoding="utf-8", timeout=60, check=False,
        )
        self.assertEqual(self.snapshot(root), before, "plan --check 不得修复账本或写文件")
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_derive_is_byte_identical_before_and_after_rotation(self) -> None:
        before = derive(self.root)
        self.assertTrue(before["prd_registered"])
        rendered_before = render(before).encode("utf-8")
        self.assertTrue(self.ledger.rotate())
        after = derive(self.root)
        self.assertEqual(
            after, before,
            "切段后进度模型读不到归档里的 prd.registered 事件",
        )
        self.assertEqual(render(after).encode("utf-8"), rendered_before)

    def test_load_events_keeps_archived_and_current_events_in_sequence(self) -> None:
        archived = self.ledger.events()
        self.assertTrue(self.ledger.rotate())
        current = self.ledger.append(
            "loop.started", {"role": "supervisor", "id": "test"},
            {"kind": "system", "id": "loop"}, {"degraded": False},
        )
        self.assertEqual(
            load_events(self.root), archived + [current],
            "旧读取面只读 current，漏掉归档事件",
        )

    def test_cli_clean_root_then_missing_current_has_coded_refusal(self) -> None:
        progress = self.root / "docs/PROGRESS.md"
        progress.write_text(render(derive(self.root)), encoding="utf-8", newline="\n")
        self.assertTrue(self.ledger.rotate())
        self.assertTrue((self.root / "ledger/HEAD.json").is_file())
        clean = self.cli(self.root)
        self.assertEqual(clean.returncode, 0, clean.stderr)
        self.assertEqual(clean.stderr, "")
        current = self.root / "ledger/current.jsonl"
        current.unlink()
        refused = self.cli(self.root)
        self.assertEqual(refused.returncode, 2, refused.stderr)
        first = refused.stderr.splitlines()[0]
        self.assertTrue(first.startswith("E_SEGMENT_TAMPERED: "), first)
        self.assertIn("current.jsonl", first)
        self.assertFalse(current.exists(), "只读派生不得重建 current")

    def test_cli_no_ledger_fixture_is_missing_input(self) -> None:
        result = self.cli(ROOT / "tests/fixtures/no-ledger")
        self.assertEqual(result.returncode, 3, result.stderr)

    def test_cli_valid_inputs_without_ledger_are_missing_input(self) -> None:
        shutil.rmtree(self.root / "ledger")
        result = self.cli(self.root)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("账本没有事件", result.stderr)
        self.assertEqual(load_events(self.root), [])

    def test_cli_empty_ledger_is_missing_input(self) -> None:
        (self.root / "ledger/current.jsonl").write_bytes(b"")
        result = self.cli(self.root)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("账本没有事件", result.stderr)
        self.assertEqual(load_events(self.root), [])

    def test_cli_stale_fixture_reaches_staleness_instead_of_missing_input(self) -> None:
        result = self.cli(STALE_PLAN)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("E_PROGRESS_STALE", result.stderr.splitlines()[0])

    def test_stale_fixture_has_valid_prd_and_one_registered_event(self) -> None:
        block = load_prd(STALE_PLAN)
        findings = []
        check_structure(block, "full", findings)
        check_ids(block, findings)
        check_semantics(block, "full", findings)
        check_consistency(block, findings)
        # AC-01 的 ``plan --check`` 会取账本写锁（``Ledger.locked`` 用
        # ``os.open(..., O_CREAT)`` 创建 ledger/.lock，见 ledger_store.py:435），
        # 因此不能按“只读命令”放行；这仍是 AC-141/c4 的 policy block。
        # 本测试只钉 PRD 结构与注册事件，把这一条单独断言，不吞掉其他 finding。
        policy = [item for item in findings if item["code"] == "E_AC_UNVERIFIABLE"]
        self.assertEqual([item["path"] for item in policy],
                         ["/acceptance/0/verify/cmd"])
        self.assertEqual([item for item in findings
                          if item["code"] != "E_AC_UNVERIFIABLE"], [])
        events = load_events(STALE_PLAN)
        self.assertEqual(len(events), 1)
        self.assertEqual(verify_chain(events), 1)
        self.assertEqual(events[0]["type"], "prd.registered")
        self.assertEqual(events[0]["payload"]["prd_id"], block["prd_id"])
        self.assertTrue(derive(STALE_PLAN)["prd_registered"])

    def test_cli_structural_damage_is_coded_and_read_only(self) -> None:
        def missing_archive(root: Path, records: list[dict]) -> None:
            (root / "ledger/archive/segment-000001.jsonl").unlink()

        def duplicate_segment(root: Path, records: list[dict]) -> None:
            write_events(root / "ledger/archive/segment-0000001.jsonl", records[:2])

        def sequence_hole(root: Path, records: list[dict]) -> None:
            records[-1]["seq"] = 4
            write_events(root / "ledger/current.jsonl", records[-1:])

        for mutate in (missing_archive, duplicate_segment, sequence_hole):
            with self.subTest(damage=mutate.__name__), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                shutil.copytree(STALE_PLAN, root, dirs_exist_ok=True)
                records = seed(root, split=True)
                mutate(root, records)
                result = self.cli(root)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertTrue(
                    result.stderr.splitlines()[0].startswith("E_SEGMENT_TAMPERED: "),
                    result.stderr,
                )

    def test_event_reading_does_not_validate_hash_chain(self) -> None:
        event = self.ledger.events()[0]
        event["hash"] = "f" * 64
        write_events(self.root / "ledger/current.jsonl", [event])
        self.assertEqual(load_events(self.root), [event])
        progress = self.root / "docs/PROGRESS.md"
        progress.write_text(render(derive(self.root)), encoding="utf-8", newline="\n")
        result = self.cli(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_current_segment_references_have_explicit_repository_allowlist(self) -> None:
        unexpected = []
        for directory in (ROOT / "src", ROOT / "tests"):
            for path in sorted(directory.rglob("*.py")):
                relative = path.relative_to(ROOT).as_posix()
                if relative in DIRECT_ACCESS_ALLOWLIST:
                    continue
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if "current.jsonl" in line and line.strip() not in DISPLAY_REFERENCES.get(relative, set()):
                        unexpected.append(f"{relative}:{number}: {line.strip()}")
        self.assertEqual(unexpected, [], "未登记的 current.jsonl 代码引用")


if __name__ == "__main__":
    unittest.main()
