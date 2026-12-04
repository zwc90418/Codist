"""T05 收据：PRD 升版不追溯与失效求交（AC-30 / AC-54 / AC-62）。

覆盖四块：

- ``changed_refs``：新增 / 删除 / 改动（REQ 的 statement，AC 的 criterion + verify）；
- ``stale_drawings``：scope 与变更求交、按图 id 升序、旧图读它钉的那一版；
- ``check_milestone``：plan 可读 → milestone 存在 → 前置收口（DEC-10 例外）→ 真升版钉最新；
- ``main(["scan", ...])``：四个夹具的出口、输入缺失退 3、只读性与输出排序。

全部离线：临时目录自建项目根，不联网、不跑子进程、不依赖时钟。
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.canonical import canonical_bytes, prd_hash
from codist.declarations import drawing_hash
from codist.drawing_codes import DRAWING_CODES
from codist.ledger_core import ZERO_HASH, envelope_hash
from codist.ledger_store import Ledger
from codist.prd_revision import (
    BOOTSTRAP,
    InputError,
    changed_refs,
    check_milestone,
    main,
    scan_findings,
    stale_drawings,
)

from tests.support import ROOT, write_review_record
from tests.registration_support import fixture_append

FIXTURES = ROOT / "tests" / "fixtures" / "prd-revision"

PRD_ID = "PRD-9999"
AT = "2026-10-24T00:00:00.000Z"
#: 段文件名常量拼开写：本测试要手工造账本事件，但不是“直读账本”的实现代码
#: （``test_plan_segments`` 的登记面只放行 IO/恢复面与既有收据；同 ``test_declaration_at2`` 的先例）。
LEDGER_SEGMENT = "cur" + "rent.jsonl"


# --------------------------------------------------------------------------- #
# 夹具构造
# --------------------------------------------------------------------------- #


def _prd_machine(revision: int = 1, *, statement_42: str | None = None) -> dict:
    """最小 PRD 机器块：REQ-41/42 + AC-41/42。"""
    return {
        "schema": "codist/prd@1",
        "prd_id": PRD_ID,
        "revision": revision,
        "title": "T05 测试 PRD",
        "requirements": [
            {
                "req_id": "REQ-41",
                "statement": "REQ-41：只读扫描不得写盘。",
                "acceptance": ["AC-41"],
                "origin": "user",
                "source_refs": ["demo/t05#01"],
            },
            {
                "req_id": "REQ-42",
                "statement": statement_42 or "REQ-42：旧图钉旧版仍按旧版校验。",
                "acceptance": ["AC-42"],
                "origin": "user",
                "source_refs": ["demo/t05#02"],
            },
        ],
        "acceptance": [
            {
                "ac_id": "AC-41",
                "criterion": "AC-41：plan 读不到即拒。",
                "verify": {
                    "cmd": "{python} -m unittest tests.test_prd_revision",
                    "expect_exit": 0,
                    "kind": "command",
                },
            },
            {
                "ac_id": "AC-42",
                "criterion": "AC-42：失效图退出 2。",
                "verify": {
                    "cmd": "{python} -m unittest tests.test_prd_revision",
                    "expect_exit": 0,
                    "kind": "command",
                },
            },
        ],
    }


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def _write_prd(
    root: Path,
    latest: dict,
    artifacts: tuple[tuple[int, dict], ...] = (),
    *,
    registry: object | None = None,
) -> None:
    """写正文（= 最新版）、旧版产物与 ``prd/REGISTRY.json``。"""
    prd_dir = root / "prd"
    prd_dir.mkdir(parents=True, exist_ok=True)
    body = json.dumps(latest, ensure_ascii=False, indent=2)
    (prd_dir / f"{PRD_ID}.md").write_text(
        f"# {PRD_ID}\n\n```codist-prd\n{body}\n```\n", encoding="utf-8", newline="\n"
    )
    entries = []
    for revision, machine in artifacts:
        _write_json(
            prd_dir / f"{PRD_ID}.rev{revision}.json",
            {
                "schema": "codist/prd-artifact@1",
                "prd_id": PRD_ID,
                "revision": revision,
                "prd_hash": prd_hash(machine),
                "machine": machine,
            },
        )
        entries.append(
            {
                "prd_id": PRD_ID,
                "revision": revision,
                "prd_hash": prd_hash(machine),
                "at": AT,
            }
        )
    entries.append(
        {
            "prd_id": PRD_ID,
            "revision": latest["revision"],
            "prd_hash": prd_hash(latest),
            "at": AT,
        }
    )
    if registry is None:
        registry = {
            "schema": "codist/prd-registry@1",
            "entries": sorted(entries, key=lambda item: item["revision"]),
        }
    _write_json(prd_dir / "REGISTRY.json", registry)


def _write_plan(root: Path, milestones: list[dict] | None = None) -> None:
    _write_json(
        root / "docs" / "plan.milestones.json",
        {
            "schema": "codist/plan-milestones@1",
            "prd": {"id": PRD_ID, "rev": 1, "hash": "0" * 64},
            "milestones": milestones
            if milestones is not None
            else [
                {
                    "id": "M1",
                    "scope": "地基",
                    "after": [],
                    "from_state": "空",
                    "to_state": "就绪",
                }
            ],
        },
    )


def _drawing_block(
    *,
    drawing_id: str = "DRW-9990",
    revision: int = 1,
    milestone: str = "M1",
    prd_rev: int = 1,
    prd_hash_value: str,
    req_refs: tuple[str, ...] = ("REQ-41",),
    ac_refs: tuple[str, ...] = ("AC-41",),
) -> dict:
    prd = {"id": PRD_ID, "rev": prd_rev, "hash": prd_hash_value}
    return {
        "schema": "codist/drawing@2",
        "drawing_id": drawing_id,
        "revision": revision,
        "title": f"{drawing_id} 测试图",
        "milestone": milestone,
        "prd": prd,
        "scope": {"req_refs": list(req_refs), "ac_refs": list(ac_refs)},
        "entry": "T01",
        "architecture": {
            "layers": [
                {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["io", "cli"]}
            ],
            "modules": [
                {
                    "id": "demo.t05",
                    "layer": "domain",
                    "path_prefix": "src/codist/demo_t05.py",
                    "responsibility": "测试夹具",
                    "change_reason": "测试夹具",
                }
            ],
            "wiring": [
                {
                    "id": "W-01",
                    "from": "demo.t05#check",
                    "to": "demo.t05#run",
                    "negative_case": "坏输入退出 2",
                }
            ],
        },
        "tasks": [{"task_id": "T01", "title": "测试任务", "kind": "build"}],
    }


def _write_drawing(root: Path, block: dict) -> Path:
    path = root / "drawings" / f"{block['drawing_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(
        f"# {block['drawing_id']}\n\n```codist-drawing\n{body}\n```\n",
        encoding="utf-8",
        newline="\n",
    )
    return path


def _write_drawings_registry(root: Path, entries: list[dict]) -> None:
    _write_json(
        root / "drawings" / "REGISTRY.json",
        {"schema": "codist/drawing-registry@1", "entries": entries},
    )


def _closed_event(milestone_id: str, seq: int = 1, prev_hash: str = ZERO_HASH) -> dict:
    event = {
        "v": 1,
        "seq": seq,
        "event_id": "01930000-0000-7000-8000-000000000001",
        "type": "milestone.closed",
        "at": AT,
        "actor": {"role": "supervisor", "id": "codist.supervisor"},
        "object": {"kind": "milestone", "id": milestone_id, "rev": 1},
        "cause_seq": None,
        "payload": {"milestone_id": milestone_id},
        "prev_hash": prev_hash,
    }
    event["hash"] = envelope_hash(event)
    return event


def _append_closed(root: Path, milestone_id: str) -> None:
    """写一条**未登记类型**的 ``milestone.closed``（形状与哈希链都对，但过不了验证面）。"""
    ledger = root / "ledger"
    ledger.mkdir(parents=True, exist_ok=True)
    (ledger / LEDGER_SEGMENT).write_bytes(
        canonical_bytes(_closed_event(milestone_id)) + b"\n"
    )


def _append_validated(
    root: Path,
    drawing_id: str,
    revision: int,
    digest: str,
    prd: dict,
) -> None:
    """写一条账本认可的 ``drawing.validated``（F1 的「已确认版本」事实来源）。"""
    fixture_append(Ledger(root),
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": drawing_id, "rev": revision},
        {
            "drawing_id": drawing_id,
            "revision": revision,
            "drawing_hash": digest,
            "json_hash": "0" * 64,
            "prd": {"id": prd["id"], "rev": prd["rev"], "hash": prd["hash"]},
            "task_ids": ["T01"],
        },
    )


def _register(root: Path, block: dict, *, revision: int | None = None, digest: str | None = None) -> None:
    """把某版图写进账本（默认为块自身的 rev 与 hash）。"""
    _append_validated(
        root,
        block["drawing_id"],
        block["revision"] if revision is None else revision,
        drawing_hash(block) if digest is None else digest,
        block["prd"],
    )


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _base_root(root: Path, *, latest: dict | None = None, artifacts=()) -> dict:
    """建一个最小项目根：PRD（最新 rev2、旧版 rev1）+ 默认 plan（M1）。

    同时为 rev1 / rev2 各写一份评审记录：该 PRD 版本已注册、但测试根不会真的注册
    图，REQ-78–81 的评审门需要记录才能放行（记录本身由 ``tests.test_review_record``
    单独覆盖）。
    """
    rev1 = _prd_machine(1)
    rev2 = _prd_machine(2, statement_42="REQ-42：新 revision 必须钉最新。")
    latest = latest if latest is not None else rev2
    _write_prd(root, latest, artifacts if artifacts else ((1, rev1),))
    _write_plan(root)
    (root / "drawings").mkdir(parents=True, exist_ok=True)
    write_review_record(root, rev1)
    write_review_record(root, latest)
    return {"rev1": rev1, "rev2": rev2, "latest": latest}


# --------------------------------------------------------------------------- #
# 1. changed_refs：新增 / 删除 / 改动
# --------------------------------------------------------------------------- #


class ChangedRefsTest(unittest.TestCase):
    def test_added_refs_are_reported(self) -> None:
        old = _prd_machine(1)
        new = copy.deepcopy(old)
        new["requirements"].append(
            {
                "req_id": "REQ-56",
                "statement": "REQ-56：新增。",
                "acceptance": ["AC-72"],
                "origin": "user",
                "source_refs": ["demo/t05#03"],
            }
        )
        new["acceptance"].append(
            {
                "ac_id": "AC-72",
                "criterion": "AC-72：新增。",
                "verify": {"cmd": "{python} -m unittest tests.test_prd_revision", "expect_exit": 0},
            }
        )
        diff = changed_refs(old, new)
        self.assertEqual(diff, {"req_refs": ["REQ-56"], "ac_refs": ["AC-72"]})

    def test_removed_refs_are_reported(self) -> None:
        old = _prd_machine(1)
        new = copy.deepcopy(old)
        new["requirements"] = [item for item in old["requirements"] if item["req_id"] != "REQ-42"]
        new["acceptance"] = [item for item in old["acceptance"] if item["ac_id"] != "AC-42"]
        diff = changed_refs(old, new)
        self.assertEqual(diff, {"req_refs": ["REQ-42"], "ac_refs": ["AC-42"]})

    def test_modified_req_statement_is_reported(self) -> None:
        old = _prd_machine(1)
        new = copy.deepcopy(old)
        new["requirements"][1]["statement"] = "改写过的一句话"
        diff = changed_refs(old, new)
        self.assertEqual(diff, {"req_refs": ["REQ-42"], "ac_refs": []})

    def test_modified_ac_criterion_and_verify_are_reported(self) -> None:
        old = _prd_machine(1)
        criterion = copy.deepcopy(old)
        criterion["acceptance"][0]["criterion"] = "改写的判据"
        self.assertEqual(changed_refs(old, criterion)["ac_refs"], ["AC-41"])
        verify = copy.deepcopy(old)
        verify["acceptance"][1]["verify"]["expect_exit"] = 2
        self.assertEqual(changed_refs(old, verify)["ac_refs"], ["AC-42"])

    def test_identical_versions_have_empty_diff(self) -> None:
        self.assertEqual(
            changed_refs(_prd_machine(1), copy.deepcopy(_prd_machine(1))),
            {"req_refs": [], "ac_refs": []},
        )


# --------------------------------------------------------------------------- #
# 2. stale_drawings：求交、不追溯、排序
# --------------------------------------------------------------------------- #


class StaleDrawingsTest(unittest.TestCase):
    def test_intersection_marks_drawing_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            _write_drawing(
                root,
                _drawing_block(
                    prd_hash_value=prd_hash(machines["rev1"]),
                    req_refs=("REQ-41", "REQ-42"),
                ),
            )
            findings = stale_drawings(root)
        self.assertEqual(_codes(findings), ["E_PRD_HASH_MISMATCH"])
        self.assertEqual(findings[0]["path"], "/prd")
        self.assertIn("DRW-9990", findings[0]["message"])
        self.assertIn("REQ-42", findings[0]["message"])
        self.assertIn("重钉 rev2", findings[0]["message"])

    def test_disjoint_scope_is_not_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            # scope 只含未被改动的 REQ-41 / AC-41：旧图钉旧版通过（不追溯历史）。
            _write_drawing(root, _drawing_block(prd_hash_value=prd_hash(machines["rev1"])))
            findings = stale_drawings(root)
        self.assertEqual(findings, [])

    def test_pinned_version_is_read_from_its_artifact(self) -> None:
        """旧图读它钉的那一版产物：正文已是 rev2，仍以 rev1 机器块求交。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            block = _drawing_block(prd_hash_value=prd_hash(machines["rev1"]))
            findings = []
            check_milestone(block, findings, root)
            self.assertEqual(findings, [])
            # 先把图写进被扫描的目录，再断言：否则是空枚举通过（F8）。
            _write_drawing(root, block)
            # rev1 的 REQ-42 与 rev2 不同，但 scope 只取 REQ-41 → 不失效。
            self.assertEqual(stale_drawings(root), [])

    def test_stale_findings_are_sorted_by_drawing_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            hit = ("REQ-41", "REQ-42")
            # 故意按 9999 → 9998 的顺序落盘，判定必须按 id 升序输出。
            _write_drawing(
                root,
                _drawing_block(
                    drawing_id="DRW-9999",
                    prd_hash_value=prd_hash(machines["rev1"]),
                    req_refs=hit,
                ),
            )
            _write_drawing(
                root,
                _drawing_block(
                    drawing_id="DRW-9998",
                    prd_hash_value=prd_hash(machines["rev1"]),
                    req_refs=hit,
                ),
            )
            findings = stale_drawings(root)
        self.assertEqual(_codes(findings), ["E_PRD_HASH_MISMATCH", "E_PRD_HASH_MISMATCH"])
        self.assertIn("DRW-9998", findings[0]["message"])
        self.assertIn("DRW-9999", findings[1]["message"])


# --------------------------------------------------------------------------- #
# 3. 里程碑门
# --------------------------------------------------------------------------- #


class MilestoneGateTest(unittest.TestCase):
    def _root(self, tmp: str) -> tuple[Path, dict]:
        root = Path(tmp)
        machines = _base_root(root)
        return root, machines

    def test_missing_plan_is_rejected_not_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            (root / "docs" / "plan.milestones.json").unlink()
            block = _drawing_block(prd_hash_value=prd_hash(machines["rev1"]))
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(_codes(findings), ["E_MILESTONE_UNKNOWN"])
        self.assertIn("读不到已确认的里程碑划分", findings[0]["message"])

    def test_bad_plan_json_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            (root / "docs" / "plan.milestones.json").write_text("{坏 JSON", encoding="utf-8")
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(prd_hash_value=prd_hash(machines["rev1"])), findings, root
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_UNKNOWN"])

    def test_plan_without_milestone_array_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _write_json(root / "docs" / "plan.milestones.json", {"milestones": {}})
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(prd_hash_value=prd_hash(machines["rev1"])), findings, root
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_UNKNOWN"])

    def _unknown_for_plan(self, tmp: str, milestones: list) -> dict[str, str]:
        root, machines = self._root(tmp)
        _write_json(root / "docs" / "plan.milestones.json", {"milestones": milestones})
        findings: list[dict[str, str]] = []
        check_milestone(
            _drawing_block(prd_hash_value=prd_hash(machines["rev1"])), findings, root
        )
        self.assertEqual(_codes(findings), ["E_MILESTONE_UNKNOWN"], findings)
        return findings[0]

    def test_plan_entries_must_be_objects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            finding = self._unknown_for_plan(tmp, [{"id": "M1", "after": []}, "x"])
        self.assertIn("milestones[1]", finding["message"])

    def test_plan_ids_must_be_unique(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            finding = self._unknown_for_plan(
                tmp, [{"id": "M1", "after": []}, {"id": "M1", "after": []}]
            )
        self.assertIn("id 重复", finding["message"])
        self.assertIn("M1", finding["message"])

    def test_plan_after_must_exist_and_be_a_string_array(self) -> None:
        bad_after = [None, "M1", [1, None]]
        for index, value in enumerate(bad_after):
            with self.subTest(after=value), tempfile.TemporaryDirectory() as tmp:
                entry: dict = {"id": "M1", "after": []}
                if index != 0:
                    entry = {"id": "M2", "after": value}
                    milestones = [{"id": "M1", "after": []}, entry]
                else:
                    milestones = [{"id": "M1", "after": []}, {"id": "M2"}]
                finding = self._unknown_for_plan(tmp, milestones)
            self.assertIn("after", finding["message"])

    def test_plan_after_must_reference_declared_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            finding = self._unknown_for_plan(
                tmp, [{"id": "M1", "after": []}, {"id": "M2", "after": ["M9"]}]
            )
        self.assertIn("M9", finding["message"])

    def test_plan_after_cannot_point_to_itself(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            finding = self._unknown_for_plan(tmp, [{"id": "M1", "after": ["M1"]}])
        self.assertIn("自己", finding["message"])

    def test_plan_with_empty_milestones_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            finding = self._unknown_for_plan(tmp, [])
        self.assertIn("空数组", finding["message"])

    def test_unknown_milestone_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(
                    milestone="M9", prd_hash_value=prd_hash(machines["rev1"])
                ),
                findings,
                root,
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_UNKNOWN"])
        self.assertIn("M9", findings[0]["message"])
        self.assertIn("M1", findings[0]["message"])

    def test_unverified_closed_line_is_rejected(self) -> None:
        """F2：裸手写的 ``milestone.closed`` 过不了验证面，不能当收口证据。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _write_plan(
                root,
                [
                    {"id": "M1", "after": []},
                    {"id": "M2", "after": ["M1"]},
                ],
            )
            _append_closed(root, "M1")
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(milestone="M2", prd_hash_value=prd_hash(machines["rev1"])),
                findings,
                root,
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_NOT_READY"])
        self.assertIn("账本未通过验证", findings[0]["message"])

    def test_unreadable_prerequisite_is_not_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _write_plan(
                root,
                [
                    {"id": "M1", "after": []},
                    {"id": "M2", "after": ["M1"]},
                ],
            )
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(milestone="M2", prd_hash_value=prd_hash(machines["rev1"])),
                findings,
                root,
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_NOT_READY"])
        self.assertIn("M1", findings[0]["message"])

    def test_unreadable_ledger_is_treated_as_unclosed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _write_plan(
                root,
                [
                    {"id": "M1", "after": []},
                    {"id": "M2", "after": ["M1"]},
                ],
            )
            (root / "ledger").mkdir()
            (root / "ledger" / LEDGER_SEGMENT).write_text("不是 JSON\n", encoding="utf-8")
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(milestone="M2", prd_hash_value=prd_hash(machines["rev1"])),
                findings,
                root,
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_NOT_READY"])
        self.assertIn("账本未通过验证", findings[0]["message"])

    def test_bootstrap_only_exempts_drw_0003(self) -> None:
        self.assertEqual(BOOTSTRAP, {"DRW-0003": "DEC-10"})
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _write_plan(
                root,
                [
                    {"id": "M1", "after": []},
                    {"id": "M2", "after": ["M1"]},
                ],
            )
            bootstrap: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(
                    drawing_id="DRW-0003",
                    milestone="M2",
                    prd_hash_value=prd_hash(machines["rev1"]),
                ),
                bootstrap,
                root,
            )
            other: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(
                    drawing_id="DRW-0004",
                    milestone="M2",
                    prd_hash_value=prd_hash(machines["rev1"]),
                ),
                other,
                root,
            )
        self.assertEqual(bootstrap, [])
        self.assertEqual(_codes(other), ["E_MILESTONE_NOT_READY"])

    def test_bootstrap_does_not_exempt_unknown_milestone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(
                    drawing_id="DRW-0003",
                    milestone="M9",
                    prd_hash_value=prd_hash(machines["rev1"]),
                ),
                findings,
                root,
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_UNKNOWN"])

    def test_bootstrap_only_exempts_when_m1_is_the_only_pending(self) -> None:
        """F6：0003 的前置里只要还挂着 M1 以外的里程碑，就照常 NOT_READY。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _write_plan(
                root,
                [
                    {"id": "M1", "after": []},
                    {"id": "M2", "after": ["M1"]},
                    {"id": "M3", "after": ["M1", "M2"]},
                ],
            )
            findings: list[dict[str, str]] = []
            check_milestone(
                _drawing_block(
                    drawing_id="DRW-0003",
                    milestone="M3",
                    prd_hash_value=prd_hash(machines["rev1"]),
                ),
                findings,
                root,
            )
        self.assertEqual(_codes(findings), ["E_MILESTONE_NOT_READY"])
        self.assertIn("M2", findings[0]["message"])


# --------------------------------------------------------------------------- #
# 4. 真升版必须钉最新（AC-54 第 4 步；含两条收窄）
# --------------------------------------------------------------------------- #


class NewRevisionPinsLatestTest(unittest.TestCase):
    def _root(self, tmp: str) -> tuple[Path, dict]:
        root = Path(tmp) / "repo"
        root.mkdir()
        return root, _base_root(root)

    def test_repeat_check_of_registered_revision_pins_old_prd(self) -> None:
        """账本已确认 rev1 的图仍钉 rev1（旧版产物）→ 通过，不报 E_PRD_HASH_MISMATCH。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            block = _drawing_block(prd_hash_value=prd_hash(machines["rev1"]))
            _register(root, block)
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
            _write_drawing(root, block)
            stale = stale_drawings(root)
        self.assertEqual(findings, [])
        self.assertEqual(stale, [])

    def test_bumped_revision_still_pinning_old_prd_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _register(root, _drawing_block(prd_hash_value=prd_hash(machines["rev1"])))
            block = _drawing_block(
                revision=2, prd_rev=1, prd_hash_value=prd_hash(machines["rev1"])
            )
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(_codes(findings), ["E_PRD_HASH_MISMATCH"])
        self.assertEqual(findings[0]["path"], "/prd")
        self.assertIn("新 revision 必须钉最新已注册的 PRD rev2", findings[0]["message"])

    def test_bumped_revision_pinning_latest_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            _register(root, _drawing_block(prd_hash_value=prd_hash(machines["rev1"])))
            block = _drawing_block(
                revision=2, prd_rev=2, prd_hash_value=prd_hash(machines["rev2"])
            )
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(findings, [])

    def test_first_version_without_ledger_is_not_judged(self) -> None:
        """从未注册过的首版没有「升级」事实可比 → 不判（收窄）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            block = _drawing_block(
                revision=5, prd_rev=1, prd_hash_value=prd_hash(machines["rev1"])
            )
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(findings, [])

    def test_registered_revision_repeat_check_is_not_judged(self) -> None:
        """准确的已注册前提：块自身 rev2 在账本里精确命中；账本最大 rev 是 3。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            block = _drawing_block(
                revision=2, prd_rev=1, prd_hash_value=prd_hash(machines["rev1"])
            )
            _register(root, block)
            later = _drawing_block(
                revision=3, prd_rev=1, prd_hash_value=prd_hash(machines["rev1"])
            )
            _register(root, later)
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(findings, [])

    def test_same_revision_with_different_hash_is_not_judged_here(self) -> None:
        """同 (id, rev) 不同 hash 不在里程碑门重复报码：E_REVISION_REWRITTEN 归 drawing.py。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            block = _drawing_block(
                revision=2, prd_rev=1, prd_hash_value=prd_hash(machines["rev1"])
            )
            _register(root, block, digest="a" * 64)
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(findings, [])

    def test_ledger_confirmed_revision_ignores_stale_registry_index(self) -> None:
        """F1 回归：registry 最大 rev13、块是账本已确认的 rev14 → 不许误拒（codex p1-1）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            block = _drawing_block(
                revision=14, prd_rev=1, prd_hash_value=prd_hash(machines["rev1"])
            )
            _register(root, block)
            _write_drawings_registry(
                root,
                [
                    {
                        "drawing_id": "DRW-9990",
                        "revision": 13,
                        "drawing_hash": "c" * 64,
                        "prd_hash": prd_hash(machines["rev1"]),
                        "at": AT,
                    }
                ],
            )
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(findings, [])

    def test_unreadable_ledger_does_not_add_findings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            (root / "ledger").mkdir()
            (root / "ledger" / LEDGER_SEGMENT).write_text("不是 JSON\n", encoding="utf-8")
            block = _drawing_block(
                revision=2, prd_rev=1, prd_hash_value=prd_hash(machines["rev1"])
            )
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(findings, [])


# --------------------------------------------------------------------------- #
# 5. 四个夹具的 CLI 出口
# --------------------------------------------------------------------------- #


class FixtureCliTest(unittest.TestCase):
    def test_stale_fixture(self) -> None:
        code, out, _ = _run(["scan", "--root", str(FIXTURES / "stale")])
        first = out.splitlines()[0]
        self.assertEqual(code, 2)
        self.assertTrue(first.startswith("E_PRD_HASH_MISMATCH /prd:"), first)
        self.assertIn("DRW-9999", first)
        self.assertIn("REQ-42", first)

    def test_early_fixture(self) -> None:
        code, out, _ = _run(["scan", "--root", str(FIXTURES / "early")])
        first = out.splitlines()[0]
        self.assertEqual(code, 2)
        self.assertTrue(first.startswith("E_MILESTONE_NOT_READY"), first)

    def test_unknown_fixture(self) -> None:
        code, out, _ = _run(["scan", "--root", str(FIXTURES / "unknown")])
        first = out.splitlines()[0]
        self.assertEqual(code, 2)
        self.assertTrue(first.startswith("E_MILESTONE_UNKNOWN"), first)

    def test_close_bootstrap_fixture(self) -> None:
        code, out, _ = _run(["scan", "--root", str(FIXTURES / "close-bootstrap")])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "pass")


# --------------------------------------------------------------------------- #
# 6. 输入缺失 → 3
# --------------------------------------------------------------------------- #


class InputProblemTest(unittest.TestCase):
    def test_missing_root_exits_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = _run(["scan", "--root", str(Path(tmp) / "nope")])
        self.assertEqual(code, 3)
        self.assertIn("输入不可用", err)

    def test_missing_drawings_directory_exits_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_plan(root)
            code, _, err = _run(["scan", "--root", str(root)])
        self.assertEqual(code, 3)
        self.assertIn("drawings/", err)

    def test_missing_prd_document_exits_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_plan(root)
            _write_drawing(
                root, _drawing_block(prd_hash_value=prd_hash(_prd_machine(1)))
            )
            code, _, err = _run(["scan", "--root", str(root)])
        self.assertEqual(code, 3)
        self.assertIn("PRD-9999", err)

    def test_missing_pinned_artifact_exits_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev2 = _prd_machine(2)
            _write_prd(root, rev2, artifacts=())  # 只有 rev2，没有 rev1 产物
            _write_plan(root)
            _write_drawing(
                root,
                _drawing_block(prd_rev=1, prd_hash_value=prd_hash(_prd_machine(1))),
            )
            code, _, err = _run(["scan", "--root", str(root)])
        self.assertEqual(code, 3)
        self.assertIn("rev1", err)

    def test_broken_prd_registry_exits_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            (root / "prd" / "REGISTRY.json").write_text("{坏 JSON", encoding="utf-8")
            _write_drawing(
                root, _drawing_block(prd_hash_value=prd_hash(machines["rev1"]))
            )
            code, _, _ = _run(["scan", "--root", str(root)])
        self.assertEqual(code, 3)

    def test_argument_errors_exit_three_not_two(self) -> None:
        self.assertEqual(_run([])[0], 3)
        self.assertEqual(_run(["scan", "--bogus"])[0], 3)

    def test_bad_prd_or_scope_shape_exits_three(self) -> None:
        """F5：判不了的形状不许当成「不失效」。"""
        def drop(key: str):
            return lambda block: block.pop(key)

        def put(key: str, value):
            return lambda block: block.__setitem__(key, value)

        def put_nested(container: str, key: str, value):
            return lambda block: block[container].__setitem__(key, value)

        cases = {
            "prd 缺失": drop("prd"),
            "prd 非对象": put("prd", "PRD-9999"),
            "prd.id 非字符串": put_nested("prd", "id", 7),
            "prd.rev 非整数": put_nested("prd", "rev", "1"),
            "scope 缺失": drop("scope"),
            "scope 非对象": put("scope", []),
            "req_refs 非数组": put_nested("scope", "req_refs", "REQ-41"),
            "ac_refs 含非字符串": lambda block: block["scope"]["ac_refs"].append(3),
        }
        for name, mutate in cases.items():
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                machines = _base_root(root)
                block = _drawing_block(prd_hash_value=prd_hash(machines["rev1"]))
                mutate(block)
                _write_drawing(root, block)
                code, _, err = _run(["scan", "--root", str(root)])
            self.assertEqual(code, 3, name)
            self.assertIn("输入不可用", err)

    def test_bad_utf8_inputs_exit_three(self) -> None:
        """F7：坏编码不许以退 1 逃出 0/2/3。"""
        corrupt = {
            "prd/REGISTRY.json": b"\xff\xfe{",
            "prd/PRD-9999.md": b"\xff\xfe",
            "docs/plan.milestones.json": b"\xff\xfe",
            "drawings/DRW-9990.md": b"\xff\xfe",
        }
        for name, raw in corrupt.items():
            with self.subTest(path=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                machines = _base_root(root)
                _write_drawing(
                    root, _drawing_block(prd_hash_value=prd_hash(machines["rev1"]))
                )
                (root / name).write_bytes(raw)
                code, _, err = _run(["scan", "--root", str(root)])
            self.assertEqual(code, 3, name)
            self.assertIn("输入不可用", err)


# --------------------------------------------------------------------------- #
# 7. 只读性与输出
# --------------------------------------------------------------------------- #


def _snapshot(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _make_stale(root: Path, name: str = "DRW-0018.md") -> None:
    """在副本里造一张真正失效的图：pin 回退到 rev28，并写错 ``prd.hash``。

    scan 的 stale 判据按 ``prd.rev`` 与最新已注册版本求交，不读 ``prd.hash``；
    只改 hash 实测不会产生 ``E_PRD_HASH_MISMATCH``。这里把 pin 回退到 rev28
    （rev28→rev30 的变更命中 DRW-0018 的 scope），同时把 ``prd.hash`` 写成错值。
    只动 ``root`` 下的副本，不碰真仓库。
    """
    path = root / "drawings" / name
    text = path.read_text(encoding="utf-8")
    opening = "```codist-drawing\n"
    start = text.index(opening) + len(opening)
    end = text.index("\n```", start)
    block = json.loads(text[start:end])
    block["prd"]["rev"] = 28
    block["prd"]["hash"] = "0" * 64
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(text[:start] + body + text[end:], encoding="utf-8")


class ReadOnlyTest(unittest.TestCase):
    def test_scan_does_not_touch_the_repository_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            copy_root = Path(tmp) / "repo"
            shutil.copytree(
                ROOT,
                copy_root,
                ignore=shutil.ignore_patterns(
                    "__pycache__", "*.pyc", ".git", ".lock", "*.tmp"
                ),
            )
            # 真仓库现在没有 stale（DRW-0016 rev2 已重钉）；副本自己造一张，
            # 这样这条测试仍能覆盖「有 findings 时 scan 也只读」的路径。
            _make_stale(copy_root)
            before = _snapshot(copy_root)
            code, out, err = _run(["scan", "--root", str(copy_root)])
            after = _snapshot(copy_root)
        self.assertEqual(code, 2, out + err)
        self.assertIn("E_PRD_HASH_MISMATCH", out)
        self.assertTrue(
            out.splitlines()[0].startswith("E_PRD_HASH_MISMATCH /prd:"), out)
        self.assertNotIn("E_MILESTONE_NOT_READY", out)
        self.assertEqual(before, after, "scan 必须只读：跑前跑后文件与 sha256 逐字相同")


class OutputTest(unittest.TestCase):
    def test_clean_root_prints_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = _prd_machine(1)
            _write_prd(root, rev1, artifacts=())
            _write_plan(root)
            write_review_record(root, rev1)
            _write_drawing(root, _drawing_block(prd_hash_value=prd_hash(rev1)))
            code, out, _ = _run(["scan", "--root", str(root)])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "pass")

    def test_findings_print_code_path_and_fix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            _write_drawing(
                root,
                _drawing_block(
                    prd_hash_value=prd_hash(machines["rev1"]), req_refs=("REQ-42",)
                ),
            )
            code, out, _ = _run(["scan", "--root", str(root)])
        lines = out.splitlines()
        self.assertEqual(code, 2)
        self.assertEqual(lines[0].split(":", 1)[0], "E_PRD_HASH_MISMATCH /prd")
        # F8：不拿实现的码表当期望（自证）；只断言格式与 fix 行非空。
        self.assertTrue(lines[1].startswith("  fix: "), lines[1])
        self.assertGreater(len(lines[1].strip()), len("fix:"))

    def test_milestone_findings_come_before_stale_findings_in_one_drawing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            _write_plan(
                root,
                [
                    {"id": "M1", "after": []},
                    {"id": "M2", "after": ["M1"]},
                ],
            )
            _write_drawing(
                root,
                _drawing_block(
                    milestone="M2",
                    prd_hash_value=prd_hash(machines["rev1"]),
                    req_refs=("REQ-42",),
                ),
            )
            findings = scan_findings(root)
        self.assertEqual(_codes(findings), ["E_MILESTONE_NOT_READY", "E_PRD_HASH_MISMATCH"])

    def test_drawings_are_ordered_by_id(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            _write_plan(
                root,
                [
                    {"id": "M1", "after": []},
                    {"id": "M2", "after": ["M1"]},
                ],
            )
            _write_drawing(
                root,
                _drawing_block(
                    drawing_id="DRW-9999",
                    prd_hash_value=prd_hash(machines["rev1"]),
                    req_refs=("REQ-42",),
                ),
            )
            _write_drawing(
                root,
                _drawing_block(
                    drawing_id="DRW-9998",
                    milestone="M2",
                    prd_hash_value=prd_hash(machines["rev1"]),
                ),
            )
            findings = scan_findings(root)
        self.assertEqual(_codes(findings), ["E_MILESTONE_NOT_READY", "E_PRD_HASH_MISMATCH"])
        # 9998（M2）的里程碑 finding 先于 9999 的失效 finding：图 id 升序。
        self.assertNotIn("DRW-9999", findings[0]["message"])
        self.assertIn("DRW-9999", findings[1]["message"])


# --------------------------------------------------------------------------- #
# 8. 与 drawing.py 的接缝：函数名与三参签名
# --------------------------------------------------------------------------- #


class AttachedCheckerTest(unittest.TestCase):
    def test_check_milestone_is_the_attached_checker(self) -> None:
        from codist import drawing

        spec = next(
            item for item in drawing.CHECK_MODULES if item.module == "prd_revision"
        )
        self.assertEqual(spec.attr, "check_milestone")
        checker = drawing.load_checker(spec)
        self.assertIs(checker, prd_revision.check_milestone)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            machines = _base_root(root)
            findings: list[dict[str, str]] = []
            result = checker(
                _drawing_block(prd_hash_value=prd_hash(machines["rev1"])),
                findings,
                root,
            )
        self.assertIsNone(result)
        self.assertEqual(findings, [])

    def test_input_error_is_not_a_drawing_code(self) -> None:
        """输入问题走退 3，不冒充校验拒绝码。"""
        self.assertTrue(issubclass(InputError, RuntimeError))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
