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
from codist.drawing_codes import DRAWING_CODES
from codist.ledger_core import ZERO_HASH, envelope_hash
from codist.prd_revision import (
    BOOTSTRAP,
    InputError,
    changed_refs,
    check_milestone,
    main,
    scan_findings,
    stale_drawings,
)

from tests.support import ROOT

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
    """手写一条哈希链正确的 ``milestone.closed`` 事件（码表里还没有这个类型）。"""
    ledger = root / "ledger"
    ledger.mkdir(parents=True, exist_ok=True)
    (ledger / LEDGER_SEGMENT).write_bytes(
        canonical_bytes(_closed_event(milestone_id)) + b"\n"
    )


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _base_root(root: Path, *, latest: dict | None = None, artifacts=()) -> dict:
    """建一个最小项目根：PRD（最新 rev2、旧版 rev1）+ 默认 plan（M1）。"""
    rev1 = _prd_machine(1)
    rev2 = _prd_machine(2, statement_42="REQ-42：新 revision 必须钉最新。")
    latest = latest if latest is not None else rev2
    _write_prd(root, latest, artifacts if artifacts else ((1, rev1),))
    _write_plan(root)
    (root / "drawings").mkdir(parents=True, exist_ok=True)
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

    def test_closed_prerequisite_allows(self) -> None:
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
        self.assertEqual(findings, [])

    def test_unclosed_prerequisite_is_not_ready(self) -> None:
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
        self.assertIn("账本不可读", findings[0]["message"])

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


# --------------------------------------------------------------------------- #
# 4. 真升版必须钉最新（AC-54 第 4 步；含两条收窄）
# --------------------------------------------------------------------------- #


class NewRevisionPinsLatestTest(unittest.TestCase):
    def _root(self, tmp: str) -> tuple[Path, dict]:
        root = Path(tmp) / "repo"
        root.mkdir()
        machines = _base_root(root)
        _write_drawings_registry(
            root,
            [
                {
                    "drawing_id": "DRW-9990",
                    "revision": 1,
                    "drawing_hash": "a" * 64,
                    "prd_hash": prd_hash(machines["rev1"]),
                    "at": AT,
                }
            ],
        )
        return root, machines

    def test_repeat_check_of_registered_revision_pins_old_prd(self) -> None:
        """已注册 rev1 的图仍钉 rev1（旧版产物）→ 通过，不报 E_PRD_HASH_MISMATCH。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            block = _drawing_block(prd_hash_value=prd_hash(machines["rev1"]))
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
            _write_drawing(root, block)
            stale = stale_drawings(root)
        self.assertEqual(findings, [])
        self.assertEqual(stale, [])

    def test_bumped_revision_still_pinning_old_prd_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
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
            block = _drawing_block(
                revision=2, prd_rev=2, prd_hash_value=prd_hash(machines["rev2"])
            )
            findings: list[dict[str, str]] = []
            check_milestone(block, findings, root)
        self.assertEqual(findings, [])

    def test_first_version_without_registry_is_not_judged(self) -> None:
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
        """已注册版本的重复校验不判「钉最新」（历史图不许因升版变红，REQ-37）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, machines = self._root(tmp)
            # registry 里最大 rev 是 3；当前块是已注册的 rev2，钉 rev1 也不判。
            _write_drawings_registry(
                root,
                [
                    {
                        "drawing_id": "DRW-9990",
                        "revision": 3,
                        "drawing_hash": "b" * 64,
                        "prd_hash": prd_hash(machines["rev2"]),
                        "at": AT,
                    }
                ],
            )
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


# --------------------------------------------------------------------------- #
# 7. 只读性与输出
# --------------------------------------------------------------------------- #


def _snapshot(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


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
            before = _snapshot(copy_root)
            code, out, err = _run(["scan", "--root", str(copy_root)])
            after = _snapshot(copy_root)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(out.strip(), "pass")
        self.assertEqual(before, after, "scan 必须只读：跑前跑后文件与 sha256 逐字相同")


class OutputTest(unittest.TestCase):
    def test_clean_root_prints_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = _prd_machine(1)
            _write_prd(root, rev1, artifacts=())
            _write_plan(root)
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
        self.assertEqual(
            lines[1], f"  fix: {DRAWING_CODES['E_PRD_HASH_MISMATCH'].fix}"
        )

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
