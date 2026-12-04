"""M7B T1 收据：搭便车解耦（REQ-156 / REQ-157；AC-182 / AC-183）。

全部使用真实 CLI 与隔离临时根，不 mock 判定：

- ``DebtDue``（AC-182 c1..c4）：
  - c1：双锚 ``M<N>[A-Z]?@YYYY-MM-DD``（含 ``M7B``）解析、非法日历日 ``E_FIELD_OUT_OF_RANGE``、
    新增整数 ``E_DEBT_DUE_BINDS_REV``、三张 ARCH 例外表升 ARCH 版本不阻断；
  - c2：双锚三态（未收口未过期放行 / 里程碑收口阻断 / 只过日期也阻断，含 ``M7B@...``）
    在 ``arch_layers`` / ``arch_clock`` / ``arch_review`` 真实生效；
  - c3：``closure`` 经 ``plan_inputs`` 拒绝锚在本里程碑或已逾期的三表例外，且
    ``RUN-DEBT.json`` malformed / expired 拒收口，``REVIEW-DEBT.json`` 坏形状报
    ``E_REVIEW_DEBT_SHAPE``；
  - c4：四张原本硬日期的债表（``REVIEW-DEBT`` / ``P2-DEBT`` / ``RUN-DEBT`` /
    ``PORTABILITY-EXEMPTIONS``）保持 ``YYYY-MM-DD`` 口径不变。
- ``LegacyAndPlanned``（AC-183 c1..c4）：
  - c1：已注册 ``@6`` 老图 ``amend`` 升顶层 ``@7``，未改动历史任务带显式
    ``legacy_schema: "codist/drawing@6"`` 与父快照逐字节匹配放行；
  - c2：历史任务篡改报 ``E_LEGACY_TASK_MODIFIED``、未登记版本报 ``E_SCHEMA_UNSUPPORTED``、
    ``rev1`` 新图禁用报 ``E_FIELD_UNKNOWN``、未知任务键报 ``E_FIELD_UNKNOWN``、
    ``declarations`` 零 I/O；
  - c3：``arch_model.check_completeness`` 默认严格、``arch register`` 与 ``closure`` 均拒
    已落盘 ``planned`` 模块（``E_ARCH_MODULE_UNMAPPED``）；
  - c4：仅 ``codist.arch check`` CLI 对已登记 ``planned`` 且在 ``target_state`` 的落盘模块给
    ``W_ARCH_PLANNED_MATERIALIZED`` 并退 0，未登记或幽灵模块仍拒；``OTHER_CODES`` 迁入
    ``codes.py`` 后 ``KNOWN_REJECT_CODES`` 不变。
"""

from __future__ import annotations

import ast
import contextlib
import copy
import hashlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import (
    arch,
    arch_clock,
    arch_layers,
    arch_model,
    arch_register,
    arch_review,
    arch_schema,
    arch_snapshot,
    closure,
    code_registry,
    codes,
    debt_due,
    declarations,
    drawing,
    drawing_checks,
    drawing_codes,
    drawing_registry,
    drawing_schema,
    plan_inputs,
    portability,
    review_debt,
    run_debt,
)
from codist.canonical import sha256_hex
from codist.ledger_store import Ledger
from tests import change_support as amend_support
from tests.design_chain_support import write_clock_sources, write_impact
from tests.support import ROOT
from tests.test_arch_models_declared import case as arch_case
from tests.test_arch_register import arch_events, write_arch
from tests.test_arch_v4_gates import cli as arch_cli, put
from tests.test_milestone_close import build_root as build_closure_root
from tests.registration_support import fixture_append

#: M7B T1 迁移前的冻结校验摘要与计数（P2-3：删任何一个旧码必红）。
T1_NEW_CODES = frozenset({
    "E_DEBT_DUE_BINDS_REV",
    "E_LEGACY_TASK_MODIFIED",
    "W_ARCH_PLANNED_MATERIALIZED",
})
T0_M7B_CODES = frozenset({
    "E_IMPACT_CONE_MISMATCH", "E_IMPACT_CONE_UNANSWERED",
    "E_ALIGNMENT_REQUIRED", "E_ALIGN_RETIRE_REQUIRED",
})
PRE_T1_KNOWN_COUNT = 275
PRE_T1_KNOWN_DIGEST = "01c9cf96d9054814c26ff9ae55d93f265237c49f67e3bdf7c190ed5d662f5769"
PRE_T1_OTHER_COUNT = 51
PRE_T1_OTHER_DIGEST = "4eda8ca0b3ea5531602dbe26f79b79c64082456b224e45b8648cacf7f1b55294"
# 随 34af6eb 更新：正式评审报告把这 18 个阻断码登记到 OTHER_CODES。
M8_REPORT_CODES = frozenset({
    "E_REVIEW_BLAST_UNREPORTED",
    "E_REVIEW_CODE_UNKNOWN",
    "E_REVIEW_DUP_FID",
    "E_REVIEW_FILE_MISSING",
    "E_REVIEW_FINDING_OUTSIDE_PASS",
    "E_REVIEW_FORBIDDEN_HIT",
    "E_REVIEW_JSONL_FORBIDDEN",
    "E_REVIEW_LINE_NOT_JSON",
    "E_REVIEW_LOCUS_INVALID",
    "E_REVIEW_NO_END",
    "E_REVIEW_NO_START",
    "E_REVIEW_PACKAGE_MISMATCH",
    "E_REVIEW_PASS_FIELD_MISSING",
    "E_REVIEW_PASS_ORDER",
    "E_REVIEW_PASS_UNCLOSED",
    "E_REVIEW_SEQ_GAP",
    "E_REVIEW_SEVERITY_INVALID",
    "E_REVIEW_VERDICT_MISMATCH",
})
# 随 054c3b9 / 99298ed 更新：amend 丢受理与预检的四个阻断码也进入总闭集。
M8_OTHER_ADDITIONS = frozenset({
    "E_AMEND_DROPS_ACCEPTED",
    "E_PREFLIGHT_HEADER_MISSING",
    "E_PREFLIGHT_TEST_MISSING",
    "E_PREFLIGHT_WRITE_UNAUTHORIZED",
})
# M9a T01：五个督导码进本批增量集，PRE_T1_* 基线常量保持不变。
M9_SUPERVISOR_CODES = frozenset({
    "E_SUPERVISOR_ALREADY_RUNNING",
    "E_SUPERVISOR_QUEUE_INVALID",
    "E_SUPERVISOR_QUEUE_CYCLE",
    "E_SUPERVISOR_WAKE_INVALID",
    "E_SUPERVISOR_BUDGET_ACTION",
})
# 该码在 DRAWING-CODES 里早有，但 codes.OTHER_CODES 本轮才登记；
# 它不计入全仓并集新增，但要从 OTHER_CODES 的存量比对里扣除。
M9_PRE_DOCUMENTED_CODES = frozenset({"E_DEPENDS_CYCLE"})
M10_TEST_ISOLATION_CODES = frozenset({"E_TEST_ISOLATION"})
M10_CONFIG_CODES = frozenset({"E_CONFIG"})
B9_OTHER_ADDITIONS = frozenset({"E_ARCH_BLOCK_JSON", "E_REVIEW_RECORD_MISSING"})
B9_NEW_CODES = B9_OTHER_ADDITIONS | {"W_ARCH_PRE_EFFECTIVE_FIXTURE"}
REVIEW_RECORD_MISSING_ROW = {
    "group": "评审报告",
    "owner": "T04",
    "fix": "生效后不支持关闭收据门；移除 --no-placeholder，补齐本版文档评审收据后重试",
}


def _codes(rows: list[dict[str, str]]) -> set[str]:
    return {row["code"] for row in rows}


def _gap_codes(data: dict) -> set[str]:
    return {row.get("code", "") for row in data.get("gaps") or []}


def _run_closure(root: Path, *args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = closure.main([*args, "--root", str(root)])
    return code, out.getvalue(), err.getvalue()


def _run_drawing(root: Path, *args: str) -> tuple[int, list[dict[str, str]], str]:
    """真实 ``codist.drawing`` CLI 接缝（P2-2），返回 ``(exit_code, findings, stderr)``。"""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = drawing.main([*args, "--root", str(root), "--json"])
    raw = out.getvalue().strip()
    findings = json.loads(raw) if raw else []
    return code, findings, err.getvalue()


def _register_arch_snapshot(root: Path, block: dict) -> Path:
    """在临时根写入规范 ARCH 快照并追加 ``arch.registered`` 事件。"""
    text = "# ARCH\n\n```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n"
    arch_id, revision = block["arch_id"], block["revision"]
    snapshot = arch_snapshot.write_snapshot(root, arch_id, revision, text)
    payload = {
        "schema": arch_schema.SNAPSHOT_EVENT_SCHEMA,
        "arch_id": arch_id,
        "revision": revision,
        "arch_hash": arch_schema.content_digest(block),
        "prd": block.get("prd"),
        "component_count": len(block.get("components") or []),
        "module_count": len(block.get("modules") or []),
        "snapshot": snapshot,
    }
    if (confirmation := arch_schema.confirmation_of(block)) is not None:
        payload["confirmation"] = confirmation
    fixture_append(Ledger(root),
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": arch_id, "rev": revision},
        payload,
    )
    return arch_snapshot.snapshot_path(root, arch_id, revision)


def _append_milestone_closed(root: Path, milestone_id: str) -> None:
    Ledger(root).append(
        "milestone.closed",
        {"role": "validator", "id": "codist.closure"},
        {"kind": "milestone", "id": milestone_id},
        {"milestone_id": milestone_id, "evidence_digest": "0" * 64},
    )


def _valid_run_debt(due: str = "2026-12-31") -> dict:
    return {
        "schema": "codist/run-debt@1",
        "owner": "supervisor",
        "due": due,
        "items": [
            {
                "drawing": "DRW-9001",
                "rev": 1,
                "task": "T01",
                "run": "C-01",
                "expected": "X-01",
                "cmd": "{python} -m codist.doctor",
                "reason": "fixture",
                "target_milestone": "M8",
            }
        ],
    }


def _seed_legacy_drawing(
    root: Path,
    *,
    schema: str = "codist/drawing@6",
    drawing_id: str = "DRW-9002",
    archive: bool = True,
    strip_v3_trace: bool = False,
) -> dict:
    """在临时根注册一张历史 rev1 图（可选归档 ``drawings/archive/<id>.rev1.md``）。"""
    prd = amend_support.seed_project(root)
    block = amend_support.base_block(prd, drawing_id=drawing_id, revision=1)
    block["schema"] = schema
    t01 = block["tasks"][0]
    if schema != "codist/drawing@7":
        # 剥离 @7 专属字段，构造真实历史任务。
        for step in t01["steps"]:
            step.pop("do", None)
            step.pop("intent", None)
            step.pop("expect", None)
        for deliverable in t01["deliverables"]:
            deliverable.pop("produces", None)
            deliverable.pop("infrastructure", None)
            if strip_v3_trace:
                deliverable.pop("req_refs", None)
        t01["touches"] = ["demo_module"]
    block = amend_support.resign(block)
    amend_support.write_block(root, block)
    if archive:
        amend_support.write_block(root, block, name=f"archive/{drawing_id}.rev1.md")
    drawing_registry.write_artifact(root, block)
    artifact = drawing_registry.artifact_bytes(block)
    event = fixture_append(Ledger(root),
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": 1},
        {
            "drawing_id": block["drawing_id"],
            "revision": 1,
            "drawing_hash": declarations.drawing_hash(block),
            "json_hash": sha256_hex(artifact),
            "prd": block["prd"],
            "task_ids": ["T01"],
            "milestone": block["milestone"],
        },
    )
    drawing_registry.append_registry(
        root,
        {
            "drawing_id": block["drawing_id"],
            "revision": 1,
            "drawing_hash": declarations.drawing_hash(block),
            "prd_hash": block["prd"]["hash"],
            "at": event["at"],
        },
    )
    return block


class DebtDue(unittest.TestCase):
    """AC-182：双锚债务与收口门。"""

    def test_c1(self) -> None:
        # 1) parse_due 接受 M<N>[A-Z]?@YYYY-MM-DD（含 M7B）
        for raw, expected_ms, expected_day in (
            ("M8@2026-12-31", "M8", date(2026, 12, 31)),
            ("M7B@2026-12-31", "M7B", date(2026, 12, 31)),
            ("M12A@2027-01-15", "M12A", date(2027, 1, 15)),
        ):
            due, err = debt_due.parse_due(raw)
            self.assertIsNone(err, raw)
            assert due is not None
            self.assertEqual((due.milestone, due.deadline, due.is_legacy), (expected_ms, expected_day, False))

        # 2) 非法日历日期或超范围格式 → E_FIELD_OUT_OF_RANGE（W-01）
        for bad in ("M8@2026-02-30", "M4", "2026-12-31", "M7AB@2026-12-31", True, None):
            due, err = debt_due.parse_due(bad)
            self.assertIsNone(due, repr(bad))
            assert err is not None
            self.assertEqual(err["code"], "E_FIELD_OUT_OF_RANGE", repr(bad))

        # 3) 新增整数版本号一律 E_DEBT_DUE_BINDS_REV（不再按版本数字猜存量，P1-4）
        for int_due in (0, -1, 1, 20, 25, 26):
            due, err = debt_due.parse_due(int_due)
            self.assertIsNone(due)
            assert err is not None
            self.assertEqual(err["code"], "E_DEBT_DUE_BINDS_REV")

        # 只有显式命中冻结存量身份（表 + 条目键 + 原值）才只读兼容；换路径或换值仍拒
        frozen_id = ("layers", "arch_schema->sibling", 20)
        legacy, err = debt_due.parse_due(20, identity=frozen_id, legacy_identities={frozen_id})
        self.assertIsNone(err)
        assert legacy is not None and legacy.legacy_rev == 20
        _, err_other_val = debt_due.parse_due(25, identity=("layers", "arch_schema->sibling", 25), legacy_identities={frozen_id})
        assert err_other_val is not None and err_other_val["code"] == "E_DEBT_DUE_BINDS_REV"

        # 4) 三张 ARCH 侧例外表：双锚升 ARCH 版本（25→26→27→99）不阻断
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = arch_case(root)
            next(row for row in block["modules"] if row["id"] == "sibling")["layer"] = "cli"
            put(root, "src/codist/arch_schema.py", "from . import sibling\n")
            put(root, "src/codist/sibling.py", "from datetime import date\nnow = date.today()\n")
            put(root, "arch/layers-allowlist.json", json.dumps([
                {"from": "arch_schema", "to": "sibling", "owner": "supervisor",
                 "due": "M8@2026-12-31", "reason": "dual anchor"}
            ]))
            put(root, "arch/clock-allowlist.json", json.dumps([
                {"path": "src/codist/sibling.py", "line": 2, "owner": "supervisor",
                 "due": "M7B@2026-12-31", "reason": "dual anchor"}
            ]))
            today = date(2026, 11, 22)
            for rev in (25, 26, 27, 99):
                b = copy.deepcopy(block)
                b["revision"] = rev
                self.assertEqual(arch_layers.check_imports(b, root, closed_milestones=(), today=today), [])
                self.assertEqual(arch_clock.check_allowlist(root, rev, closed_milestones=(), today=today), [])
                ratchet_entries = [{"path": "src/codist/sibling.py", "lines": 410, "owner": "supervisor", "due": "M7B@2026-12-31"}]
                self.assertEqual(arch_review.check_ratchet(ratchet_entries, {"src/codist/sibling.py": 405}, rev, closed_milestones=(), today=today), [])

            # P1-4 反例：ARCH rev25 下新增 due: 25，三表与 closure 全部报 E_DEBT_DUE_BINDS_REV
            put(root, "arch/layers-allowlist.json", json.dumps([
                {"from": "arch_schema", "to": "sibling", "owner": "supervisor", "due": 25, "reason": "int"}
            ]))
            put(root, "arch/clock-allowlist.json", json.dumps([
                {"path": "src/codist/sibling.py", "line": 2, "owner": "supervisor", "due": 25, "reason": "int"}
            ]))
            put(root, "arch/ratchet.json", json.dumps({
                "src/codist/sibling.py": {"lines": 410, "owner": "supervisor", "due": 25}
            }))
            for rev in (25, 26):
                b_rev = copy.deepcopy(block)
                b_rev["revision"] = rev
                self.assertIn("E_DEBT_DUE_BINDS_REV", _codes(arch_layers.check_imports(b_rev, root, today=today)))
                self.assertIn("E_DEBT_DUE_BINDS_REV", _codes(arch_clock.check_allowlist(root, rev, today=today)))
                self.assertIn("E_DEBT_DUE_BINDS_REV", _codes(arch_review.check_ratchet(
                    [{"path": "src/codist/sibling.py", "lines": 410, "owner": "supervisor", "due": 25}],
                    {"src/codist/sibling.py": 405}, rev, today=today,
                )))
            # closure 与三表共用同一判据（显式 legacy identity 未命中 → 报 E_DEBT_DUE_BINDS_REV）
            closure_gaps = closure.check_debt_tables(root, "M8", events=(), today=today)
            self.assertEqual(
                {g["subject"]: g["code"] for g in closure_gaps if g["code"] == "E_DEBT_DUE_BINDS_REV"},
                {
                    "arch/layers-allowlist.json#0": "E_DEBT_DUE_BINDS_REV",
                    "arch/clock-allowlist.json#0": "E_DEBT_DUE_BINDS_REV",
                    "arch/ratchet.json#src/codist/sibling.py": "E_DEBT_DUE_BINDS_REV",
                },
            )
            # 显式冻结存量身份在三表与 closure 具有一致语义
            identities = {
                ("layers", "arch_schema->sibling", 25),
                ("clock", "src/codist/sibling.py:2", 25),
                ("ratchet", "src/codist/sibling.py", 25),
            }
            b25 = copy.deepcopy(block)
            b25["revision"] = 25
            self.assertEqual(arch_layers.check_imports(b25, root, today=today, legacy_identities=identities), [])
            self.assertEqual(arch_clock.check_allowlist(root, 25, today=today, legacy_identities=identities), [])
            self.assertEqual(arch_review.check_ratchet(
                [{"path": "src/codist/sibling.py", "lines": 410, "owner": "supervisor", "due": 25}],
                {"src/codist/sibling.py": 405}, 25, today=today, legacy_identities=identities,
            ), [])
            # 仅去掉 src/codist 验证 closure 对三表显式 legacy identity 的一致放行
            closure_only = Path(tmp) / "closure_only"
            for rel in ("arch/layers-allowlist.json", "arch/clock-allowlist.json", "arch/ratchet.json"):
                put(closure_only, rel, (root / rel).read_text(encoding="utf-8"))
            self.assertEqual(
                closure.check_debt_tables(closure_only, "M8", events=(), today=today, legacy_identities=identities),
                [],
            )

    def test_c2(self) -> None:
        # 双锚三态（含 M7B@2026-12-31）：
        # (a) 未收口 + 未过日期 + 升 ARCH rev → 不逾期
        # (b) 里程碑收口（即便未过日期） → 逾期
        # (c) 里程碑未收口 + 只过日期 → 逾期
        due, err = debt_due.parse_due("M7B@2026-12-31")
        self.assertIsNone(err)
        assert due is not None
        self.assertFalse(debt_due.is_overdue(due, (), date(2026, 12, 31), current_rev=99))
        self.assertTrue(debt_due.is_overdue(due, {"M7B"}, date(2026, 11, 22), current_rev=26))
        self.assertTrue(debt_due.is_overdue(due, (), date(2027, 1, 1), current_rev=26))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = arch_case(root)
            block["revision"] = 26
            next(row for row in block["modules"] if row["id"] == "sibling")["layer"] = "cli"
            put(root, "src/codist/arch_schema.py", "from . import sibling\n")
            put(root, "src/codist/sibling.py", "from datetime import date\nnow = date.today()\n")
            put(root, "arch/layers-allowlist.json", json.dumps([
                {"from": "arch_schema", "to": "sibling", "owner": "supervisor",
                 "due": "M7B@2026-12-31", "reason": "m7b dual"}
            ]))
            put(root, "arch/clock-allowlist.json", json.dumps([
                {"path": "src/codist/sibling.py", "line": 2, "owner": "supervisor",
                 "due": "M7B@2026-12-31", "reason": "m7b dual"}
            ]))
            ratchet_entries = [{"path": "src/codist/sibling.py", "lines": 410, "owner": "supervisor", "due": "M7B@2026-12-31"}]

            # 状态 1：未收口未过期 → 三表全过
            self.assertEqual(arch_layers.check_imports(block, root, closed_milestones=(), today=date(2026, 12, 31)), [])
            self.assertEqual(arch_clock.check_allowlist(root, 26, closed_milestones=(), today=date(2026, 12, 31)), [])
            self.assertEqual(arch_review.check_ratchet(ratchet_entries, {"src/codist/sibling.py": 405}, 26, closed_milestones=(), today=date(2026, 12, 31)), [])

            # 状态 2：里程碑 M7B 已收口（日期未过）→ 三表精确拒绝码（W-04 / W-28 / W-05）
            self.assertEqual(_codes(arch_layers.check_imports(block, root, closed_milestones={"M7B"}, today=date(2026, 11, 22))),
                             {"E_ARCH_LAYER_IMPORT_OVERDUE"})
            self.assertEqual(_codes(arch_clock.check_allowlist(root, 26, closed_milestones={"M7B"}, today=date(2026, 11, 22))),
                             {"E_ARCH_CLOCK_READ"})
            self.assertEqual(_codes(arch_review.check_ratchet(ratchet_entries, {"src/codist/sibling.py": 405}, 26, closed_milestones={"M7B"}, today=date(2026, 11, 22))),
                             {"E_ARCH_RATCHET"})

            # 状态 3：里程碑未收口但日期已过（2027-01-01）→ 三表同样拒绝
            self.assertEqual(_codes(arch_layers.check_imports(block, root, closed_milestones=(), today=date(2027, 1, 1))),
                             {"E_ARCH_LAYER_IMPORT_OVERDUE"})
            self.assertEqual(_codes(arch_clock.check_allowlist(root, 26, closed_milestones=(), today=date(2027, 1, 1))),
                             {"E_ARCH_CLOCK_READ"})
            self.assertEqual(_codes(arch_review.check_ratchet(ratchet_entries, {"src/codist/sibling.py": 405}, 26, closed_milestones=(), today=date(2027, 1, 1))),
                             {"E_ARCH_RATCHET"})

            # 通过真实 arch check CLI 验证账本 milestone.closed(M7B) 驱动双锚逾期
            path = write_arch(root, block)
            put(root, "src/codist/arch_schema.py", "from . import sibling\n")
            put(root, "src/codist/sibling.py", "from datetime import date\nnow = date.today()\n")
            _append_milestone_closed(root, "M7B")
            status, raw = arch_cli(path, root)
            self.assertEqual(status, 2, raw)
            cli_codes = _codes(json.loads(raw)["findings"])
            self.assertIn("E_ARCH_LAYER_IMPORT_OVERDUE", cli_codes)
            self.assertIn("E_ARCH_CLOCK_READ", cli_codes)

    def test_c3(self) -> None:
        # 真实 closure CLI：收口拒绝锚在本里程碑或已逾期的三表例外，且 RUN-DEBT malformed/expired 挡收口
        with tempfile.TemporaryDirectory() as tmp:
            root = build_closure_root(tmp)
            now = "2026-11-22T12:00:00+08:00"

            # 未来里程碑 + 未过期 RUN-DEBT → 放行
            put(root, "arch/layers-allowlist.json", json.dumps([
                {"from": "a", "to": "b", "owner": "supervisor", "due": "M8@2026-12-31", "reason": "future"}
            ]))
            put(root, "arch/clock-allowlist.json", json.dumps([
                {"path": "src/codist/a.py", "line": 1, "owner": "supervisor", "due": "M7B@2026-12-31", "reason": "future"}
            ]))
            put(root, "arch/ratchet.json", json.dumps({
                "src/codist/a.py": {"lines": 410, "owner": "supervisor", "due": "M8@2026-12-31"}
            }))
            put(root, "drawings/RUN-DEBT.json", json.dumps(_valid_run_debt("2026-12-31")))
            code, out, err = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code, 0, out + err)

            # 锚在本里程碑 M1（即使未收口且未过期）→ 逐表拒收口
            put(root, "arch/layers-allowlist.json", json.dumps([
                {"from": "a", "to": "b", "owner": "supervisor", "due": "M1@2026-12-31", "reason": "anchored on M1"}
            ]))
            code, out, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code, 2, out)
            self.assertIn("E_ARCH_LAYER_IMPORT_OVERDUE", _gap_codes(json.loads(out)))

            put(root, "arch/layers-allowlist.json", "[]")
            put(root, "arch/clock-allowlist.json", json.dumps([
                {"path": "src/codist/a.py", "line": 1, "owner": "supervisor", "due": "M1@2026-12-31", "reason": "anchored on M1"}
            ]))
            code, out, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code, 2, out)
            self.assertIn("E_ARCH_CLOCK_READ", _gap_codes(json.loads(out)))

            put(root, "arch/clock-allowlist.json", "[]")
            put(root, "arch/ratchet.json", json.dumps({
                "src/codist/a.py": {"lines": 410, "owner": "supervisor", "due": "M1@2026-12-31"}
            }))
            code, out, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code, 2, out)
            self.assertIn("E_ARCH_RATCHET", _gap_codes(json.loads(out)))

            # 已过硬日期（锚在未来里程碑 M8，但日期已过）→ 拒收口
            put(root, "arch/ratchet.json", json.dumps({
                "src/codist/a.py": {"lines": 410, "owner": "supervisor", "due": "M8@2026-11-21"}
            }))
            code, out, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code, 2, out)
            self.assertIn("E_ARCH_RATCHET", _gap_codes(json.loads(out)))

            # RUN-DEBT malformed → E_RUN_DEBT_MALFORMED（W-03）
            put(root, "arch/ratchet.json", "{}")
            put(root, "drawings/RUN-DEBT.json", '{"schema": "codist/run-debt@1", "owner": ""}')
            code, out, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code, 2, out)
            self.assertIn("E_RUN_DEBT_MALFORMED", _gap_codes(json.loads(out)))

            # RUN-DEBT expired → E_RUN_DEBT_EXPIRED（W-02）
            put(root, "drawings/RUN-DEBT.json", json.dumps(_valid_run_debt("2026-11-21")))
            code, out, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code, 2, out)
            self.assertIn("E_RUN_DEBT_EXPIRED", _gap_codes(json.loads(out)))

            # REVIEW-DEBT 坏形状 → E_REVIEW_DEBT_SHAPE（W-26）
            put(root, "reviews/REVIEW-DEBT.json", '{"schema": "codist/review-debt@1", "items": [{"artifact": {}}]}')
            rv_findings = review_debt.check(root)
            self.assertIn("E_REVIEW_DEBT_SHAPE", _codes(rv_findings))

        # P2-1 反例 1 & 2：畸形 ratchet 行（行内 path 为列表覆盖表键 / 显式 due: null）
        # arch check CLI 与 closure check CLI 均稳定返回 E_ARCH_RATCHET，绝不抛 TypeError
        with tempfile.TemporaryDirectory() as tmp:
            root = build_closure_root(tmp)
            now = "2026-11-22T12:00:00+08:00"
            arch_root = Path(tmp) / "arch_cli_root"
            arch_root.mkdir()
            block = arch_case(arch_root)
            block["revision"] = 26
            arch_path = write_arch(arch_root, block)

            malformed_cases = (
                ("inline-list-path", {"src/codist/sibling.py": {"path": ["bad"], "lines": 410, "owner": "supervisor", "due": "M8@2026-12-31"}}),
                ("explicit-null-due", {"src/codist/sibling.py": {"lines": 410, "owner": "supervisor", "due": None}}),
            )
            for label, payload in malformed_cases:
                with self.subTest(malformed=label):
                    raw_json = json.dumps(payload)
                    put(root, "arch/ratchet.json", raw_json)
                    code, out, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
                    self.assertEqual(code, 2, out)
                    self.assertIn("E_ARCH_RATCHET", _gap_codes(json.loads(out)))

                    put(arch_root, "arch/ratchet.json", raw_json)
                    status, raw_arch = arch_cli(arch_path, arch_root)
                    self.assertEqual(status, 2, raw_arch)
                    self.assertIn("E_ARCH_RATCHET", _codes(json.loads(raw_arch)["findings"]))

    def test_c4(self) -> None:
        # 四张硬日期债表口径不变：继续只认 YYYY-MM-DD，不接受双锚字符串
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1) RUN-DEBT.json
            put(root, "drawings/RUN-DEBT.json", json.dumps(_valid_run_debt("2026-12-31")))
            self.assertEqual(run_debt.load(root).malformed, ())
            put(root, "drawings/RUN-DEBT.json", json.dumps(_valid_run_debt("M8@2026-12-31")))
            self.assertTrue(run_debt.load(root).malformed)

            # 2) PORTABILITY-EXEMPTIONS.json
            port_file = {
                "schema": portability.SCHEMA,
                "entries": [{"path": "docs/x.md", "reason": "fixture", "owner": "supervisor", "due": "2026-12-31"}],
            }
            put(root, "docs/PORTABILITY-EXEMPTIONS.json", json.dumps(port_file))
            active, expired = portability.load_exemptions(root, today=date(2026, 11, 22))
            self.assertEqual((len(active), len(expired)), (1, 0))
            port_file["entries"][0]["due"] = "M8@2026-12-31"
            put(root, "docs/PORTABILITY-EXEMPTIONS.json", json.dumps(port_file))
            with self.assertRaises(portability.InputError):
                portability.load_exemptions(root, today=date(2026, 11, 22))

            # 3) REVIEW-DEBT.json & 4) P2-DEBT.json
            self.assertTrue(review_debt._parse_date("2026-12-31"))
            self.assertFalse(review_debt._parse_date("M8@2026-12-31"))


class LegacyAndPlanned(unittest.TestCase):
    """AC-183：旧图 legacy_schema 与在建模块放行。"""

    def test_c1(self) -> None:
        # 1) 已注册 @6 老图通过真实 drawing amend CLI 升顶层 @7（P2-2）
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = _seed_legacy_drawing(root, schema="codist/drawing@6", drawing_id="DRW-9002", archive=True)
            candidate = amend_support.repair_candidate(rev1)
            candidate["schema"] = "codist/drawing@7"
            candidate["tasks"][0] = dict(copy.deepcopy(rev1["tasks"][0]), legacy_schema="codist/drawing@6")
            candidate["tasks"][1]["touches"] = []
            candidate["architecture"]["wiring"][0]["negative"]["error_code"] = "E_BLOCK_MISSING"
            candidate["architecture"]["wiring"][1]["negative"]["error_code"] = "E_FIELD_MISSING"
            candidate = amend_support.resign(candidate)
            path = amend_support.write_candidate(root, candidate)

            # domain 纯函数直接验证
            direct_findings: list[dict[str, str]] = []
            eff = declarations.effective_task_schema(
                candidate["tasks"][0], rev1, revision=2, findings=direct_findings
            )
            self.assertEqual(eff, 6)
            self.assertEqual(direct_findings, [])

            # 真实 drawing amend CLI 端到端通过并落盘 rev2
            rc, findings, err = _run_drawing(root, "amend", str(path), "--reason", "repair", "--of", "1")
            self.assertEqual(rc, 0, f"findings={findings} err={err}")
            self.assertEqual([f for f in findings if f.get("severity") == "block"], [], findings)
            self.assertTrue((root / "drawings" / "DRW-9002.rev2.json").is_file())

        # 2) P1-2：@2 历史任务（交付物无 req_refs/infrastructure）与新增 @7 任务同图
        # 旧任务按父版 @2 规则验（不判 E_DELIVERABLE_NO_REQ），新增 @7 任务必须判 E_DELIVERABLE_NO_REQ
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = _seed_legacy_drawing(
                root, schema="codist/drawing@2", drawing_id="DRW-9003", archive=True, strip_v3_trace=True
            )
            self.assertNotIn("req_refs", rev1["tasks"][0]["deliverables"][0])
            self.assertNotIn("infrastructure", rev1["tasks"][0]["deliverables"][0])

            # 2a) 新增 @7 任务 T02 的交付物缺 req_refs/infrastructure → CLI 退 2，只对 T02 报 E_DELIVERABLE_NO_REQ
            bad_new = amend_support.repair_candidate(rev1)
            bad_new["schema"] = "codist/drawing@7"
            bad_new["tasks"][0] = dict(copy.deepcopy(rev1["tasks"][0]), legacy_schema="codist/drawing@2")
            bad_new["tasks"][1]["touches"] = []
            bad_new["tasks"][1]["deliverables"][0].pop("req_refs", None)
            bad_new["tasks"][1]["deliverables"][0].pop("infrastructure", None)
            bad_new["architecture"]["wiring"][0]["negative"]["error_code"] = "E_BLOCK_MISSING"
            bad_new["architecture"]["wiring"][1]["negative"]["error_code"] = "E_FIELD_MISSING"
            bad_new = amend_support.resign(bad_new)
            bad_path = amend_support.write_candidate(root, bad_new)
            rc_bad, findings_bad, err_bad = _run_drawing(root, "amend", str(bad_path), "--reason", "repair", "--of", "1")
            self.assertEqual(rc_bad, 2, f"findings={findings_bad} err={err_bad}")
            no_req_paths = [f["path"] for f in findings_bad if f["code"] == "E_DELIVERABLE_NO_REQ"]
            self.assertTrue(no_req_paths, findings_bad)
            self.assertTrue(all(p.startswith("/tasks/1/") for p in no_req_paths), no_req_paths)
            self.assertFalse(any(p.startswith("/tasks/0/") for p in no_req_paths), no_req_paths)
            self.assertFalse((root / "drawings" / "DRW-9003.rev2.json").exists())

            # 2b) 新增 @7 任务 T02 补齐 req_refs → @2 历史任务放行，CLI 退 0 并落盘 rev2
            good_new = amend_support.repair_candidate(rev1)
            good_new["schema"] = "codist/drawing@7"
            good_new["tasks"][0] = dict(copy.deepcopy(rev1["tasks"][0]), legacy_schema="codist/drawing@2")
            good_new["tasks"][1]["touches"] = []
            good_new["tasks"][1]["deliverables"][0]["req_refs"] = ["REQ-01"]
            good_new["architecture"]["wiring"][0]["negative"]["error_code"] = "E_BLOCK_MISSING"
            good_new["architecture"]["wiring"][1]["negative"]["error_code"] = "E_FIELD_MISSING"
            good_new = amend_support.resign(good_new)
            good_path = amend_support.write_candidate(root, good_new)
            rc_ok, findings_ok, err_ok = _run_drawing(root, "amend", str(good_path), "--reason", "repair", "--of", "1")
            self.assertEqual(rc_ok, 0, f"findings={findings_ok} err={err_ok}")
            self.assertTrue((root / "drawings" / "DRW-9003.rev2.json").is_file())

    def test_c2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = _seed_legacy_drawing(root, schema="codist/drawing@6", drawing_id="DRW-9002", archive=True)

            # 1) 篡改带 legacy_schema 的历史任务 → 真实 drawing amend CLI 退 2，报 E_LEGACY_TASK_MODIFIED，不落 rev2
            tampered = amend_support.repair_candidate(rev1)
            tampered["schema"] = "codist/drawing@7"
            tampered["tasks"][0] = dict(copy.deepcopy(rev1["tasks"][0]), legacy_schema="codist/drawing@6")
            tampered["tasks"][0]["title"] = "悄悄改了老任务标题"
            tampered["tasks"][1]["touches"] = []
            tampered["architecture"]["wiring"][0]["negative"]["error_code"] = "E_BLOCK_MISSING"
            tampered["architecture"]["wiring"][1]["negative"]["error_code"] = "E_FIELD_MISSING"
            tampered = amend_support.resign(tampered)
            path = amend_support.write_candidate(root, tampered)
            rc, findings, _ = _run_drawing(root, "amend", str(path), "--reason", "repair", "--of", "1")
            self.assertEqual(rc, 2, findings)
            self.assertIn("E_LEGACY_TASK_MODIFIED", _codes(findings))
            self.assertFalse((root / "drawings" / "DRW-9002.rev2.json").exists())

            # 1b) P1-1 反例：父任务字节相同、但父 schema 与声明不符（父 @6，子冒报 @2）→ CLI 拒，不落 rev2
            spoofed = amend_support.repair_candidate(rev1)
            spoofed["schema"] = "codist/drawing@7"
            spoofed["tasks"][0] = dict(copy.deepcopy(rev1["tasks"][0]), legacy_schema="codist/drawing@2")
            spoofed["tasks"][1]["touches"] = []
            spoofed["architecture"]["wiring"][0]["negative"]["error_code"] = "E_BLOCK_MISSING"
            spoofed["architecture"]["wiring"][1]["negative"]["error_code"] = "E_FIELD_MISSING"
            spoofed = amend_support.resign(spoofed)
            spoof_path = amend_support.write_candidate(root, spoofed)
            rc_sp, findings_sp, _ = _run_drawing(root, "amend", str(spoof_path), "--reason", "repair", "--of", "1")
            self.assertEqual(rc_sp, 2, findings_sp)
            self.assertIn("E_LEGACY_TASK_MODIFIED", _codes(findings_sp))
            self.assertFalse((root / "drawings" / "DRW-9002.rev2.json").exists())

            # 1c) P1-1 反例：父任务字节相同、但父 schema 缺失（无归档正文可核对父版本）→ CLI 拒，不落 rev2
            (root / "drawings" / "archive" / "DRW-9002.rev1.md").unlink()
            valid_claim = amend_support.repair_candidate(rev1)
            valid_claim["schema"] = "codist/drawing@7"
            valid_claim["tasks"][0] = dict(copy.deepcopy(rev1["tasks"][0]), legacy_schema="codist/drawing@6")
            valid_claim["tasks"][1]["touches"] = []
            valid_claim["architecture"]["wiring"][0]["negative"]["error_code"] = "E_BLOCK_MISSING"
            valid_claim["architecture"]["wiring"][1]["negative"]["error_code"] = "E_FIELD_MISSING"
            valid_claim = amend_support.resign(valid_claim)
            no_schema_path = amend_support.write_candidate(root, valid_claim)
            rc_ns, findings_ns, _ = _run_drawing(root, "amend", str(no_schema_path), "--reason", "repair", "--of", "1")
            self.assertEqual(rc_ns, 2, findings_ns)
            self.assertIn("E_LEGACY_TASK_MODIFIED", _codes(findings_ns))
            self.assertFalse((root / "drawings" / "DRW-9002.rev2.json").exists())

            # 1d) P1-1 只读探针：父任务字节相同、父 schema 缺失、子声称 @1 → 必须返回 7 + E_LEGACY_TASK_MODIFIED（绝不返回 1）
            f_probe: list[dict[str, str]] = []
            probe_ver = declarations.effective_task_schema(
                dict(rev1["tasks"][0], legacy_schema="codist/drawing@1"),
                {"tasks": rev1["tasks"]},
                revision=2,
                findings=f_probe,
            )
            self.assertEqual(probe_ver, 7)
            self.assertEqual(_codes(f_probe), {"E_LEGACY_TASK_MODIFIED"})

            # 2) 未登记 legacy_schema 版本号 → E_SCHEMA_UNSUPPORTED（W-06）
            bad_ver = dict(rev1["tasks"][0], legacy_schema="codist/drawing@99")
            f_ver: list[dict[str, str]] = []
            self.assertEqual(declarations.effective_task_schema(bad_ver, rev1, revision=2, findings=f_ver), 7)
            self.assertEqual(_codes(f_ver), {"E_SCHEMA_UNSUPPORTED"})

            # 3) 缺父快照 → fail-closed E_LEGACY_TASK_MODIFIED
            f_missing: list[dict[str, str]] = []
            declarations.effective_task_schema(dict(rev1["tasks"][0], legacy_schema="codist/drawing@6"), None, revision=2, findings=f_missing)
            self.assertEqual(_codes(f_missing), {"E_LEGACY_TASK_MODIFIED"})

            # 4) P2-2：rev1 新图带 legacy_schema 走真实 drawing check CLI → 退 2，报 E_FIELD_UNKNOWN，不落 rev1.json
            with tempfile.TemporaryDirectory() as tmp_r1:
                root_r1 = Path(tmp_r1)
                prd_r1 = amend_support.seed_project(root_r1)
                rev1_with_legacy = amend_support.base_block(prd_r1, drawing_id="DRW-9009", revision=1)
                rev1_with_legacy["tasks"][0]["legacy_schema"] = "codist/drawing@6"
                rev1_with_legacy = amend_support.resign(rev1_with_legacy)
                r1_path = amend_support.write_candidate(root_r1, rev1_with_legacy)
                rc_r1, f_rev1, _ = _run_drawing(
                    root_r1, "check", str(r1_path), "--stage", "full", "--now", "2026-11-22T12:00:00+08:00"
                )
                self.assertEqual(rc_r1, 2, f_rev1)
                self.assertIn("E_FIELD_UNKNOWN", _codes(f_rev1))
                self.assertTrue(
                    any(item["code"] == "E_FIELD_UNKNOWN" and item["path"] == "/tasks/0/legacy_schema" for item in f_rev1),
                    f_rev1,
                )
                self.assertFalse((root_r1 / "drawings" / "DRW-9009.rev1.json").exists())

            # 5) 未知任务键不在 TASK_KEYS 闭集 → E_FIELD_UNKNOWN（W-08）
            bad_key_block = copy.deepcopy(rev1)
            bad_key_block["tasks"][0]["bogus_task_key"] = 1
            f_struct: list[dict[str, str]] = []
            drawing_schema.check_structure(bad_key_block, "list", f_struct)
            self.assertIn("E_FIELD_UNKNOWN", _codes(f_struct))

        # 6) domain 纯度：declarations.py 不做磁盘 I/O
        tree = ast.parse((ROOT / "src/codist/declarations.py").read_text(encoding="utf-8"))
        imported = {
            node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module
        } | {
            alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names
        }
        self.assertFalse(imported & {"pathlib", "os", "io", "shutil", "codist.drawing_registry"})
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open" for n in ast.walk(tree)))

    def test_c3(self) -> None:
        # arch_model 默认严格 + arch register 显式严格 + closure 从已验证账本读取 ARCH 快照（P1-3）
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = arch_case(root)
            path = write_arch(root, block)
            # future 已在 block["modules"] 标 planned 且在 target_state 内，现在让它落盘
            put(root, "src/codist/future.py", "VALUE = 1\n")

            # 1) arch_model.check_completeness 默认严格 → E_ARCH_MODULE_UNMAPPED（W-10）
            rows = arch_model.check_completeness(block, root)
            self.assertEqual(_codes(rows), {"E_ARCH_MODULE_UNMAPPED"})

            # 2) arch register 显式 allow_planned_on_disk=False → 拒注册、不写事件（W-27）
            reg = arch_register.register_file(path, root, require_review_record=False)
            self.assertFalse(reg["ok"])
            self.assertIn("E_ARCH_MODULE_UNMAPPED", _codes(reg["findings"]))
            self.assertEqual(arch_events(root), [])

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = arch.main(["register", str(path), "--root", str(root), "--no-placeholder", "--json"])
            self.assertEqual(rc, 2, out.getvalue())
            self.assertIn("E_ARCH_MODULE_UNMAPPED", _codes(json.loads(out.getvalue())["findings"]))
            self.assertEqual(arch_events(root), [])

        # 3) P1-3：closure 只认账本最新已注册 ARCH 快照，绝不把未注册草稿当权威
        now = "2026-11-22T12:00:00+08:00"
        with tempfile.TemporaryDirectory() as tmp:
            root = build_closure_root(tmp)
            arch_tpl = Path(tmp) / "arch_tpl"
            arch_tpl.mkdir()
            rev25 = arch_case(arch_tpl)
            prd_block = plan_inputs.load_prd(root)
            from codist.canonical import prd_digest, prd_hash
            p_hash = prd_hash(prd_block)
            p_digest = prd_digest(prd_block["requirements"], prd_block["acceptance"])
            fixture_append(Ledger(root),
                "prd.registered",
                {"role": "validator", "id": "codist.prd"},
                {"kind": "prd", "id": prd_block["prd_id"], "rev": prd_block["revision"]},
                {
                    "prd_id": prd_block["prd_id"],
                    "revision": prd_block["revision"],
                    "prd_hash": p_hash,
                    "digest": p_digest,
                    "title": prd_block["title"],
                    "req_count": len(prd_block["requirements"]),
                    "ac_count": len(prd_block["acceptance"]),
                    "confirmed_by": "operator",
                    "confirmed_at": "2026-11-05T00:00:00.000Z",
                },
            )
            rev25["revision"] = 25
            rev25["prd"] = {"id": prd_block["prd_id"], "rev": prd_block["revision"], "hash": p_hash}
            write_clock_sources(root)
            put(root, "src/codist/arch_schema.py", "value = 1\n")
            put(root, "src/codist/sibling.py", "value = 1\n")
            put(root, "src/codist/future.py", "value = 1\n")

            # 3a) 未注册任何 ARCH（只有草稿 arch/ARCH-0001.md）→ 收口阻断，不得静默跳过完备性
            draft26 = copy.deepcopy(rev25)
            draft26["revision"] = 26
            next(m for m in draft26["modules"] if m["id"] == "future")["status"] = "existing"
            put(root, "arch/ARCH-0001.md", "# ARCH draft\n\n```codist-arch\n" + json.dumps(draft26, ensure_ascii=False) + "\n```\n")
            self.assertIsNone(plan_inputs.load_arch(root))
            code_unreg, out_unreg, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code_unreg, 2, out_unreg)
            self.assertIn("E_ARCH_SNAPSHOT_MISSING", _gap_codes(json.loads(out_unreg)))

            # 3b) 账本最新为 rev25（future=planned），草稿 rev26（future=existing）不能洗白收口
            snap25 = _register_arch_snapshot(root, rev25)
            write_impact(root, level="none", prd_rev=1, arch_rev=25)
            snap25_bytes = snap25.read_bytes()
            loaded = plan_inputs.load_arch(root)
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded["revision"], 25)
            code_plan, out_plan, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code_plan, 2, out_plan)
            self.assertIn("E_ARCH_MODULE_UNMAPPED", _gap_codes(json.loads(out_plan)))

            # 3c) 已注册快照 rev25 哈希被篡改 → load_arch 返回 None，收口阻断 E_ARCH_SNAPSHOT_HASH
            snap25.write_bytes(snap25_bytes + b"\n<!-- tampered -->\n")
            self.assertIsNone(plan_inputs.load_arch(root))
            code_hash, out_hash, _ = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code_hash, 2, out_hash)
            self.assertIn("E_ARCH_SNAPSHOT_HASH", _gap_codes(json.loads(out_hash)))

            # 3d) 恢复 rev25 快照且盘上移除未转正的 future.py（盘上与已注册快照一致）→ 收口通过（仍无视草稿 rev26）
            snap25.write_bytes(snap25_bytes)
            (root / "src/codist/future.py").unlink()
            code_ok, out_ok, err_ok = _run_closure(root, "check", "--milestone", "M1", "--now", now, "--json")
            self.assertEqual(code_ok, 0, out_ok + err_ok)

    def test_c4(self) -> None:
        # 1) 仅 codist.arch check CLI 对已登记 planned 且在 target_state 的落盘模块给 W_ARCH_PLANNED_MATERIALIZED 并退 0
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = arch_case(root)
            path = write_arch(root, block)
            put(root, "src/codist/future.py", "VALUE = 1\n")

            status, raw = arch_cli(path, root)
            self.assertEqual(status, 0, raw)
            payload = json.loads(raw)
            self.assertEqual(payload["findings"], [])
            self.assertIn("W_ARCH_PLANNED_MATERIALIZED", _codes(payload["warnings"]))

            # 2) 未登记在 modules 里的落盘源码 → arch check CLI 仍退 2 并报 E_ARCH_MODULE_UNMAPPED（W-09）
            put(root, "src/codist/unregistered.py", "X = 1\n")
            status2, raw2 = arch_cli(path, root)
            self.assertEqual(status2, 2, raw2)
            self.assertIn("E_ARCH_MODULE_UNMAPPED", _codes(json.loads(raw2)["findings"]))
            (root / "src/codist/unregistered.py").unlink()

            # 3) planned 但不在 target_state（幽灵）落盘 → 仍拒 E_ARCH_MODULE_GHOST + E_ARCH_MODULE_UNMAPPED
            ghost = copy.deepcopy(block)
            ghost["target_state"][0]["modules"].remove("future")
            ghost_path = write_arch(root, ghost)
            put(root, "src/codist/future.py", "VALUE = 1\n")
            status3, raw3 = arch_cli(ghost_path, root)
            self.assertEqual(status3, 2, raw3)
            self.assertTrue({"E_ARCH_MODULE_GHOST", "E_ARCH_MODULE_UNMAPPED"} <= _codes(json.loads(raw3)["findings"]))

        # 4) P2-3：固定迁移前集合排序摘要；仅扣除逐条登记的增量，删任何旧码必红（W-11 / W-31）。
        self.assertIs(drawing_codes.OTHER_CODES, codes.OTHER_CODES)
        added_codes = (T1_NEW_CODES | T0_M7B_CODES | M8_REPORT_CODES | M8_OTHER_ADDITIONS
                       | M9_SUPERVISOR_CODES | M10_TEST_ISOLATION_CODES | M10_CONFIG_CODES | B9_NEW_CODES)
        self.assertTrue(added_codes <= code_registry.KNOWN_REJECT_CODES)
        self.assertTrue(M8_REPORT_CODES <= codes.OTHER_CODES.keys())
        other_sorted = sorted(codes.OTHER_CODES.keys() - M8_REPORT_CODES - M9_SUPERVISOR_CODES
                              - M9_PRE_DOCUMENTED_CODES - M10_TEST_ISOLATION_CODES - M10_CONFIG_CODES
                              - B9_OTHER_ADDITIONS)
        self.assertEqual(len(other_sorted), PRE_T1_OTHER_COUNT)
        self.assertEqual(
            hashlib.sha256(json.dumps(other_sorted).encode("utf-8")).hexdigest(),
            PRE_T1_OTHER_DIGEST,
        )
        known_without_new = sorted(code_registry.KNOWN_REJECT_CODES - added_codes)
        self.assertEqual(len(known_without_new), PRE_T1_KNOWN_COUNT)
        self.assertEqual(len(code_registry.KNOWN_REJECT_CODES), PRE_T1_KNOWN_COUNT + len(added_codes))
        self.assertEqual(
            hashlib.sha256(json.dumps(known_without_new).encode("utf-8")).hexdigest(),
            PRE_T1_KNOWN_DIGEST,
        )
        self.assertTrue(set(codes.OTHER_CODES) <= code_registry.KNOWN_REJECT_CODES)
        self.assertTrue(set(drawing_codes.DRAWING_CODES) <= code_registry.KNOWN_REJECT_CODES)
        self.assertEqual(drawing_codes.terminal_rows()["E_REVIEW_RECORD_MISSING"], {
            "group": "评审报告",
            "owner": "T04",
            "fix": "生效后不支持关闭收据门；移除 --no-placeholder，补齐本版文档评审收据后重试",
        })
        probe_block = {
            "schema": "codist/drawing@7",
            "architecture": {
                "wiring": [{
                    "id": "W-01", "from": "entrypoint:EP-01", "to": "demo#run",
                    "negative_case": "bad",
                    "negative": {"cmd": "{python} -m codist.demo", "expect_exit": 2, "error_code": "E_NONEXISTENT_M7B"},
                }]
            },
        }
        neg_findings: list[dict[str, str]] = []
        drawing_checks.check_wiring_negative_codes(
            probe_block, neg_findings, known_codes=code_registry.KNOWN_REJECT_CODES, version=7
        )
        self.assertEqual(_codes(neg_findings), {"E_WIRING_NEGATIVE_CODE_UNKNOWN"})

    def test_closure_explicit_now_offset_and_arch_completeness_seam(self) -> None:
        # Explicit --now offset deterministically sets closure's verdict day across host timezones,
        # and registered ARCH completeness (allow_planned_on_disk=False) still feeds closure findings.
        with tempfile.TemporaryDirectory() as tmp:
            root = build_closure_root(tmp)
            put(root, "arch/ratchet.json", json.dumps({
                "src/codist/a.py": {"lines": 410, "owner": "supervisor", "due": "M8@2026-11-21"}
            }))
            code, out, err = _run_closure(root, "check", "--milestone", "M1", "--now", "2026-11-22T01:00:00+08:00", "--json")
            self.assertEqual(code, 2, out + err)
            self.assertIn("E_ARCH_RATCHET", _gap_codes(json.loads(out)))
            put(root, "arch/ratchet.json", "{}")
            arch_tpl = Path(tmp) / "arch_tpl"
            arch_tpl.mkdir()
            rev25 = arch_case(arch_tpl)
            prd_block = plan_inputs.load_prd(root)
            from codist.canonical import prd_digest, prd_hash
            p_hash = prd_hash(prd_block)
            fixture_append(Ledger(root),
                "prd.registered",
                {"role": "validator", "id": "codist.prd"},
                {"kind": "prd", "id": prd_block["prd_id"], "rev": prd_block["revision"]},
                {
                    "prd_id": prd_block["prd_id"], "revision": prd_block["revision"], "prd_hash": p_hash,
                    "digest": prd_digest(prd_block["requirements"], prd_block["acceptance"]),
                    "title": prd_block["title"], "req_count": len(prd_block["requirements"]),
                    "ac_count": len(prd_block["acceptance"]), "confirmed_by": "operator",
                    "confirmed_at": "2026-11-05T00:00:00.000Z",
                },
            )
            rev25["revision"] = 25
            rev25["prd"] = {"id": prd_block["prd_id"], "rev": prd_block["revision"], "hash": p_hash}
            write_clock_sources(root)
            put(root, "src/codist/arch_schema.py", "value = 1\n")
            put(root, "src/codist/sibling.py", "value = 1\n")
            put(root, "src/codist/future.py", "value = 1\n")
            _register_arch_snapshot(root, rev25)
            write_impact(root, level="none", prd_rev=1, arch_rev=25)
            code_arch, out_arch, err_arch = _run_closure(root, "check", "--milestone", "M1", "--now", "2026-11-22T12:00:00+08:00", "--json")
            self.assertEqual(code_arch, 2, out_arch + err_arch)
            self.assertIn("E_ARCH_MODULE_UNMAPPED", _gap_codes(json.loads(out_arch)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
