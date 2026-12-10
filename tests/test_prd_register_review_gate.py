"""在临时根启用 PRD 评审门，验证 @2 与 legacy 注册路径（REQ-100/131，AC-156）。"""

from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime
from io import StringIO
from pathlib import Path
from unittest import mock

from codist import clock, prd, review_checks, review_placeholder, review_schema
from codist.canonical import prd_hash
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests.support import codes_of, sample_markdown, signed_sample

PRD_ID = "PRD-0001"
REVISION = 1


def _requirements(block: dict) -> list[str]:
    return [
        item["req_id"] for item in block.get("requirements") or []
        if isinstance(item, dict) and isinstance(item.get("req_id"), str)
    ]


def _acceptance(block: dict) -> list[str]:
    return [
        item["ac_id"] for item in block.get("acceptance") or []
        if isinstance(item, dict) and isinstance(item.get("ac_id"), str)
    ]


def review_report(
    path: Path,
    block: dict,
    *,
    conclusion: str = "pass",
    findings: list[dict] | None = None,
    sha256: str | None = None,
) -> dict:
    """一份形状合法的 ``codist/review@2`` 报告，绑定 ``path`` 当前字节。"""
    raw = path.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    return {
        "schema": review_schema.SCHEMA,
        "type": "prd",
        "mode": "delta",
        "stage": "已出图未开工",
        "input": {
            "artifact": {
                "kind": "prd",
                "id": block["prd_id"],
                "rev": block["revision"],
                "label": f"{block['prd_id']} rev{block['revision']}",
                "sha256": sha256 or actual,
                "bytes_len": len(raw),
                "path": f"prd/{block['prd_id']}.md",
            },
            "pins": [],
            "rubric": review_schema.RUBRIC,
            "materials": {f"prd/{block['prd_id']}.md": actual},
        },
        "coverage": {
            "anchors": [],
            "req_refs": _requirements(block),
            "ac_refs": _acceptance(block),
            "tasks": [],
        },
        "findings": list(findings or []),
        "exits": [],
        "conclusion": conclusion,
        "reviewer": {
            "by": "codex",
            "role": "independent-reviewer",
            "independence_declared": True,
        },
        "at": "2026-11-16T08:00:00+08:00",
        "brief": "夹具：@2 报告绑定本版 PRD 的字节与 REQ/AC 范围。",
    }


class ReviewGateRoot:
    def __init__(self, root: Path) -> None:
        self.root = root

    def adopt(self) -> None:
        with mock.patch.object(clock, "utc_now", return_value=datetime.fromisoformat("2026-11-16T08:00:00+00:00")):
            support.append_arch(self.root, support.arch_block())

    def write_prd(self, block: dict) -> Path:
        path = self.root / "prd" / f"{block['prd_id']}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        return path

    def write_report(self, path: Path, block: dict, **overrides: object) -> Path:
        report = review_report(path, block, **overrides)  # type: ignore[arg-type]
        target = review_placeholder.review_path(
            self.root, block["prd_id"], block["revision"]
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
        return target

    def write_placeholder(self, block: dict) -> Path:
        data = review_placeholder.make_placeholder(
            "prd", block["prd_id"], block["revision"], prd_hash(block),
            reason="夹具：尚未评审",
            target_milestone="M1",
            created_by="supervisor",
            at="2026-11-16T08:00:00+08:00",
        )
        return review_placeholder.write_placeholder(self.root, data)

    def write_legacy_record(self, block: dict) -> Path:
        """``codist/prd-review@1``：只读兼容的历史记录，仍是可放行的 legacy 记录。"""
        record = {
            "schema": "codist/prd-review@1",
            "artifact": {
                "kind": "prd", "id": block["prd_id"],
                "rev": block["revision"], "hash": prd_hash(block),
            },
            "conclusion": "pass",
            "reviewer": {
                "by": "codex",
                "role": "independent-reviewer",
                "independence_declared": True,
            },
            "at": "2026-11-16T08:00:00+08:00",
            "scope": {
                "requirements": _requirements(block),
                "acceptance": _acceptance(block),
            },
        }
        target = review_placeholder.review_path(
            self.root, block["prd_id"], block["revision"]
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )
        return target

    def register(self, path: Path) -> dict:
        return prd.register_file(path, root=self.root, today=date(2026, 11, 19))

    def registered_events(self) -> list[dict]:
        ledger = Ledger(self.root)
        if not ledger.path.is_file():
            return []
        return [
            event for event in ledger.events()
            if event.get("type") == "prd.registered"
        ]


class PrdRegisterReviewGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.repo = ReviewGateRoot(self.root)
        self.repo.adopt()
        self.block = signed_sample()
        self.path = self.repo.write_prd(self.block)

    def test_t1_review2_pass_registers_and_adds_one_event(self) -> None:
        report = self.repo.write_report(self.path, self.block)
        self.assertTrue(report.is_file())
        before = Ledger(self.root).events()

        result = self.repo.register(self.path)

        self.assertTrue(result["ok"], result.get("findings"))
        after = Ledger(self.root).events()
        self.assertEqual(len(after), len(before) + 1)
        registered = self.repo.registered_events()
        self.assertEqual(len(registered), 1)
        self.assertEqual(registered[0]["payload"]["prd_id"], PRD_ID)
        self.assertEqual(registered[0]["payload"]["revision"], REVISION)
        registry = json.loads(
            (self.root / "prd" / "REGISTRY.json").read_text(encoding="utf-8")
        )
        self.assertEqual(len(registry["entries"]), 1)

    def test_t2_review2_open_p1_is_refused_by_the_gate(self) -> None:
        self.repo.write_report(
            self.path, self.block,
            findings=[{
                "severity": "P1", "code": "E_FIELD_MISSING",
                "path": "/requirements/0", "message": "夹具：P1 未闭环",
            }],
        )

        result = self.repo.register(self.path)

        self.assertFalse(result["ok"])
        codes = codes_of(result["findings"])
        self.assertIn("E_MILESTONE_NOT_READY", codes)
        self.assertNotIn("E_REVIEW_RECORD_INCOMPLETE", codes)
        self.assertEqual(self.repo.registered_events(), [])
        self.assertFalse((self.root / "prd" / "REGISTRY.json").exists())

    def test_waiver_expires_at_registration_time(self) -> None:
        day = "2026-11-18"
        instant = datetime.fromisoformat(f"{day}T16:30:00Z")
        for signed, expires, at, expected in (
            ("15:59", "16:00", "16:30", 2),
            ("16:01", "16:15", None, 2),
            ("15:59", "16:00", "15:30", 2),
        ):
            block = signed_sample(at=f"{day}T{signed}:00Z")
            path = self.repo.write_prd(block)
            self.repo.write_report(path, block, findings=[{
                "severity": "P1", "code": "E_FIELD_MISSING", "path": "/requirements/0",
                "message": "夹具：有期限的豁免", "status": "waived",
                "waiver": {"authorization": "operator", "expires_at": f"{day}T{expires}:00Z"},
            }])
            argv = ["register", str(path), "--root", str(self.root)]
            if at is not None:
                argv.extend(["--now", f"{day}T{at}:00Z"])
            out = StringIO()
            with (self.subTest(at=at), redirect_stdout(out),
                  mock.patch.object(prd.registration_transaction, "clock", utc_now=mock.Mock(return_value=instant)) as decision_clock):
                self.assertEqual(prd.main(argv), expected)
                self.assertEqual(decision_clock.utc_now.call_count, 1)
                self.assertEqual(len(self.repo.registered_events()), int(expected == 0))
                self.assertEqual("E_MILESTONE_NOT_READY" in out.getvalue(), expected == 2)

    def test_t3_review2_stale_sha256_is_refused(self) -> None:
        self.repo.write_report(self.path, self.block, sha256="0" * 64)
        result = self.repo.register(self.path)

        self.assertFalse(result["ok"])
        codes = codes_of(result["findings"])
        self.assertIn("E_REVIEW_RECORD_STALE", codes)
        self.assertNotIn("E_REVIEW_RECORD_INCOMPLETE", codes)
        self.assertEqual(self.repo.registered_events(), [])
        self.assertFalse((self.root / "prd" / "REGISTRY.json").exists())

    def test_t4_placeholder_only_still_uses_the_legacy_path(self) -> None:
        self.assertTrue(self.repo.write_placeholder(self.block).is_file())
        self.assertFalse(review_placeholder.review_path(self.root, PRD_ID, REVISION).exists())

        with mock.patch.object(
            review_checks, "gates",
            side_effect=AssertionError("占位不是 @2 报告，不得走 gates"),
        ):
            result = self.repo.register(self.path)

        self.assertTrue(result["ok"], result.get("findings"))
        self.assertEqual(len(self.repo.registered_events()), 1)
        # legacy 路径的判定面仍是 require_record 的“空 findings 即放行”。
        self.assertEqual(
            review_placeholder.require_record(
                self.root, kind="prd", artifact_id=PRD_ID,
                revision=REVISION, digest=prd_hash(self.block),
            ),
            [],
        )

    def test_t5_legacy_prd_review_record_behaves_like_t4(self) -> None:
        record = self.repo.write_legacy_record(self.block)
        self.assertFalse(review_placeholder.placeholder_path(self.root, PRD_ID, REVISION).exists())
        self.assertEqual(
            review_placeholder.validate_review_record(
                json.loads(record.read_text(encoding="utf-8")),
                expect={
                    "kind": "prd", "id": PRD_ID, "rev": REVISION,
                    "hash": prd_hash(self.block),
                },
            ),
            [],
        )

        with mock.patch.object(
            review_checks, "gates",
            side_effect=AssertionError("legacy 记录不得走 gates"),
        ):
            result = self.repo.register(self.path)

        self.assertTrue(result["ok"], result.get("findings"))
        self.assertEqual(len(self.repo.registered_events()), 1)

    def test_t6_review_bytes_are_the_registered_snapshot(self) -> None:
        """t6（自评审 P2）：首次读入后文件被换成 B，不能拿 B 的报告放行 A。"""
        replacement = copy.deepcopy(self.block)
        replacement["requirements"][0]["statement"] += "（评审后替换的正文）"
        real_read_source = prd.read_source

        def swap(path: Path):
            # 注册的首次读取拿到 A；返回前把盘上换成 B，并让 @2 报告绑定 B。
            result = real_read_source(path)
            self.path.write_text(
                sample_markdown(replacement), encoding="utf-8", newline="\n"
            )
            self.repo.write_report(self.path, replacement)
            return result

        with mock.patch.object(prd, "read_source", side_effect=swap):
            result = self.repo.register(self.path)

        self.assertFalse(result["ok"], result)
        self.assertIn("E_REVIEW_RECORD_STALE", codes_of(result["findings"]))
        self.assertEqual(self.repo.registered_events(), [])
        self.assertFalse((self.root / "prd" / "REGISTRY.json").exists())

    def test_t7_outside_root_target_is_refused_not_basename_fallback(self) -> None:
        """t7（自评审 P2）：根外目标不许回退成仓库内同名文件去核。"""
        outside_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(outside_tmp.cleanup)
        outside = Path(outside_tmp.name) / f"{PRD_ID}.md"
        text = sample_markdown(self.block)
        outside.write_text(text, encoding="utf-8", newline="\n")
        # 仓库里放一份同名、同字节的文件：若回退 basename，门会核到它并放行。
        (self.root / f"{PRD_ID}.md").write_text(
            text, encoding="utf-8", newline="\n"
        )
        self.repo.write_report(outside, self.block)

        result = self.repo.register(outside)

        self.assertFalse(result["ok"], result)
        self.assertIn("E_FIELD_MISSING", codes_of(result["findings"]))
        self.assertEqual(self.repo.registered_events(), [])
        self.assertFalse((self.root / "prd" / "REGISTRY.json").exists())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
