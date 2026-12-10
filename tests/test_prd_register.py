"""注册：校验 → 事件 → 产物 → registry，失败不留半成品，重复幂等。"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import prd
from codist.canonical import prd_digest
from codist.ledger_codes import LedgerError
from codist.ledger_store import Ledger
from codist.ledger_core import verify_events

from tests.support import codes_of, sample_block, sample_markdown, signed_sample


class RegisterTest(unittest.TestCase):
    def _write(self, root: Path, block: dict) -> Path:
        path = root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sample_markdown(block), encoding="utf-8")
        return path

    def test_register_writes_event_artifact_and_registry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(result["ok"])

            events = Ledger(root).events()
            self.assertEqual(len(events), 1)
            self.assertEqual(verify_events(events), 1)
            event = events[0]
            self.assertEqual(event["type"], "prd.registered")
            self.assertEqual(event["actor"]["role"], "validator")
            self.assertEqual(event["payload"]["req_count"], 6)
            self.assertEqual(event["payload"]["ac_count"], 7)
            # warning 不进事件 payload（那是已注册事件的闭集 schema），从返回值交回给调用方
            self.assertIsInstance(result["warnings"], list)

            artifact = json.loads((root / result["artifact"]).read_text(encoding="utf-8"))
            self.assertEqual(artifact["schema"], "codist/prd-artifact@1")
            self.assertEqual(artifact["prd_hash"], result["prd_hash"])
            self.assertEqual(artifact["digest"], result["digest"])

            registry = json.loads((root / "prd" / "REGISTRY.json").read_text(encoding="utf-8"))
            self.assertEqual(registry["schema"], "codist/prd-registry@1")
            self.assertEqual(len(registry["entries"]), 1)
            self.assertEqual(registry["entries"][0]["at"], event["at"])

            self.assertEqual(prd.check_file(path, root=root, today=date(2026, 11, 19)), [])

    def test_register_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            first = prd.register_file(path, root=root, today=date(2026, 11, 19))
            second = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(first["ok"] and second["ok"])
            self.assertTrue(second["already"])
            self.assertEqual(first["event_seq"], second["event_seq"])
            self.assertEqual(len(Ledger(root).events()), 1)
            self.assertEqual(
                (root / first["artifact"]).read_bytes(),
                (root / second["artifact"]).read_bytes(),
            )
            registry = json.loads((root / "prd" / "REGISTRY.json").read_text(encoding="utf-8"))
            self.assertEqual(len(registry["entries"]), 1)

    def test_register_surfaces_requirement_warnings(self) -> None:
        """注册不因 warning 拒绝，但也不许静默：未知事件名要能从返回值里看见。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = signed_sample()
            block["requirements"][0]["statement"] += " 派工前写 `supervisor.improvised`。"
            block["confirmation"]["projection"] = {
                "requirements": copy.deepcopy(block["requirements"]),
                "acceptance": copy.deepcopy(block["acceptance"]),
            }
            block["confirmation"]["digest"] = prd_digest(
                block["requirements"], block["acceptance"]
            )
            path = self._write(root, block)
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(result["ok"], result)
            self.assertIn("E_REQ_REF_UNKNOWN", codes_of(result["warnings"]))

    def test_unsigned_prd_is_rejected_without_side_effects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = sample_block()
            del block["confirmation"]
            path = self._write(root, block)
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertFalse(result["ok"])
            self.assertIn("E_CONFIRMATION_MISSING", codes_of(result["findings"]))
            self.assertFalse((root / "prd" / "REGISTRY.json").exists())
            self.assertFalse((root / "ledger" / "current.jsonl").exists())
            self.assertFalse((root / "prd" / "PRD-0001.rev1.json").exists())

    def test_stale_digest_is_rejected_without_new_event(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = signed_sample()
            path = self._write(root, block)
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])

            block["acceptance"][0]["criterion"] = "确认后改了"
            path.write_text(sample_markdown(block), encoding="utf-8")
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertFalse(result["ok"])
            self.assertIn("E_CONFIRMATION_STALE", codes_of(result["findings"]))
            self.assertEqual(len(Ledger(root).events()), 1)

    def test_revision_rewrite_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = signed_sample()
            path = self._write(root, block)
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])

            block["title"] = "同名版本改了标题"
            path.write_text(sample_markdown(block), encoding="utf-8")
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertFalse(result["ok"])
            self.assertIn("E_REVISION_REWRITTEN", codes_of(result["findings"]))
            self.assertEqual(len(Ledger(root).events()), 1)

    def test_registry_loss_is_repaired(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])

            (root / "prd" / "REGISTRY.json").unlink()
            findings = prd.check_file(path, root=root, today=date(2026, 11, 19))
            self.assertIn("E_REGISTRY_MISMATCH", codes_of(findings))

            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(result["ok"])
            self.assertTrue(result["already"])
            self.assertEqual(len(Ledger(root).events()), 1)
            self.assertTrue((root / "prd" / "REGISTRY.json").exists())
            self.assertEqual(prd.check_file(path, root=root, today=date(2026, 11, 19)), [])

    def test_changed_content_after_registry_loss_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = signed_sample()
            path = self._write(root, block)
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])

            (root / "prd" / "REGISTRY.json").unlink()
            block["title"] = "registry 丢了也不能改同一版本"
            path.write_text(sample_markdown(block), encoding="utf-8")
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertFalse(result["ok"])
            self.assertIn("E_REVISION_REWRITTEN", codes_of(result["findings"]))
            self.assertEqual(len(Ledger(root).events()), 1)

    def test_missing_artifact_is_repaired(self) -> None:
        """Missing pre-event immutable snapshot fails closed (Batch 2 §2.2: never fabricate from draft)."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(result["ok"])
            (root / result["artifact"]).unlink()

            self.assertIn("E_REGISTRY_MISMATCH", codes_of(prd.check_file(path, root=root, today=date(2026, 11, 19))))
            replay = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertFalse(replay["ok"])
            self.assertIn("E_REGISTRY_MISMATCH", codes_of(replay["findings"]))
            self.assertFalse((root / result["artifact"]).exists())

    def test_missing_ledger_event_is_rebuilt(self) -> None:
        """Residual old-chain publication record fails closed, and explicit cleanup allows clean rebuild."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            first = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(first["ok"])
            chain_a_events = Ledger(root).events()
            self.assertEqual(len(chain_a_events), 1)
            chain_a_hash = chain_a_events[0]["hash"]
            pub_path = root / "prd" / ".registration-publication.json"
            reg_path = root / "prd" / "REGISTRY.json"
            self.assertTrue(pub_path.is_file())
            self.assertTrue(reg_path.is_file())
            old_pub_bytes = pub_path.read_bytes()
            old_reg_bytes = reg_path.read_bytes()
            shutil.rmtree(root / "ledger")

            self.assertIn("E_REGISTRY_MISMATCH", codes_of(prd.check_file(path, root=root, today=date(2026, 11, 19))))
            with self.assertRaises(LedgerError) as ctx:
                prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertEqual(ctx.exception.code, "E_HEAD_MISMATCH")
            self.assertIn("endpoint", ctx.exception.detail)
            self.assertIn("错链", ctx.exception.detail)
            self.assertEqual(pub_path.read_bytes(), old_pub_bytes)
            self.assertEqual(reg_path.read_bytes(), old_reg_bytes)
            chain_b_events = Ledger(root).events()
            self.assertEqual(len(chain_b_events), 1)
            self.assertNotEqual(chain_b_events[0]["hash"], chain_a_hash)
            old_pub_doc = json.loads(old_pub_bytes.decode("utf-8"))
            self.assertEqual(old_pub_doc["state"], "committed")
            self.assertEqual(old_pub_doc["chain"]["genesis_hash"], chain_a_hash)
            self.assertEqual(old_pub_doc["endpoint"], {"seq": 1, "hash": chain_a_hash})
            self.assertNotEqual(old_pub_doc["endpoint"]["hash"], chain_b_events[0]["hash"])

            shutil.rmtree(root / "ledger")
            pub_path.unlink()
            reg_path.unlink()
            rebuilt = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(rebuilt["ok"])
            self.assertFalse(rebuilt["already"])
            rebuilt_events = Ledger(root).events()
            self.assertEqual(len(rebuilt_events), 1)
            self.assertNotEqual(rebuilt_events[0]["hash"], chain_a_hash)
            self.assertNotEqual(rebuilt_events[0]["hash"], chain_b_events[0]["hash"])
            self.assertEqual(prd.check_file(path, root=root, today=date(2026, 11, 19)), [])
            new_pub_doc = json.loads(pub_path.read_text(encoding="utf-8"))
            self.assertEqual(new_pub_doc["state"], "committed")
            self.assertEqual(new_pub_doc["chain"]["genesis_hash"], rebuilt_events[0]["hash"])
            self.assertEqual(new_pub_doc["endpoint"], {"seq": 1, "hash": rebuilt_events[0]["hash"]})
            new_reg = json.loads(reg_path.read_text(encoding="utf-8"))
            self.assertEqual(len(new_reg["entries"]), 1)
            self.assertEqual(new_reg["entries"][0]["at"], rebuilt_events[0]["at"])

    def test_half_ledger_check_is_coded_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])
            self.assertTrue((root / "ledger/HEAD.json").is_file())
            (root / "ledger/current.jsonl").unlink()
            error = io.StringIO()
            with contextlib.redirect_stderr(error), contextlib.redirect_stdout(io.StringIO()):
                code = prd.main(["check", str(path), "--root", str(root)])
            self.assertEqual(code, 2)
            self.assertTrue(error.getvalue().splitlines()[0].startswith("E_SEGMENT_TAMPERED:"))
            self.assertNotIn("Traceback", error.getvalue())
            self.assertFalse((root / "ledger/current.jsonl").exists())

    def test_first_revision_must_be_one(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = signed_sample()
            block["revision"] = 5
            path = self._write(root, block)
            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertFalse(result["ok"])
            self.assertIn("E_REVISION_NOT_MONOTONIC", codes_of(result["findings"]))
            self.assertFalse((root / "ledger" / "current.jsonl").exists())

    def test_coverage_gate_blocks_undecided_discussion(self) -> None:
        """采用了 reqdiscuss 就必须先把覆盖账本走通，否则不给注册。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            discussion = root / "reqdiscuss" / "demo"
            discussion.mkdir(parents=True)
            (discussion / "sample.md").write_text("## 背景\n\n正文。\n", encoding="utf-8")

            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertFalse(result["ok"])
            self.assertEqual(codes_of(result["findings"]), ["E_SRC_COVERAGE_OPEN"])
            self.assertFalse((root / "ledger" / "current.jsonl").exists())
            self.assertFalse((root / "prd" / "REGISTRY.json").exists())

    def test_coverage_gate_passes_when_ledger_is_green(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            discussion = root / "reqdiscuss" / "demo"
            discussion.mkdir(parents=True)
            (discussion / "sample.md").write_text("## 背景\n\n正文。\n", encoding="utf-8")
            (discussion / "coverage.json").write_text(
                json.dumps(
                    {
                        "schema": "codist/source-coverage@1",
                        "anchors": {
                            "demo/sample#01": {
                                "title": "背景",
                                "verdict": "prd",
                                "target": "REQ-01",
                            }
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            # REQ-114 后半句：注册门还要核锚点单调基线，所以绿路径必须带上基线。
            (root / "docs").mkdir(parents=True, exist_ok=True)
            (root / "docs" / "anchors.baseline.json").write_text(
                json.dumps(
                    {
                        "schema": "codist/anchors-baseline@1",
                        "anchors": {
                            "demo/sample#01": {
                                "verdict": "prd",
                                "target": "REQ-01",
                            }
                        },
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            block = signed_sample()
            block["requirements"] = [
                item for item in block["requirements"] if item["req_id"] == "REQ-01"
            ]
            block["requirements"][0]["source_refs"] = ["demo/sample#01"]
            block["requirements"][0]["acceptance"] = ["AC-01"]
            block["acceptance"] = [
                item for item in block["acceptance"] if item["ac_id"] == "AC-01"
            ]
            block["confirmation"]["digest"] = prd_digest(
                block["requirements"], block["acceptance"]
            )
            block["confirmation"]["projection"] = {
                "requirements": block["requirements"],
                "acceptance": block["acceptance"],
            }
            path.write_text(sample_markdown(block), encoding="utf-8")
            self.assertEqual(prd.check_file(path, root=root, today=date(2026, 11, 19)), [])
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])

    def test_registered_revision_is_not_blocked_by_a_later_gate(self) -> None:
        """已注册的同一版重放不受账本后改影响，否则补索引就永远补不回来。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            self.assertTrue(prd.register_file(path, root=root, today=date(2026, 11, 19))["ok"])
            discussion = root / "reqdiscuss" / "demo"
            discussion.mkdir(parents=True)
            (discussion / "sample.md").write_text("## 背景\n\n正文。\n", encoding="utf-8")
            again = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(again["ok"])
            self.assertTrue(again["already"])

    def test_cli_register(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._write(root, signed_sample())
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = prd.main(["register", str(path), "--root", str(root)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out.getvalue())["prd_id"], "PRD-0001")

    def test_cli_register_rejects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = sample_block()
            del block["confirmation"]
            path = self._write(root, block)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = prd.main(["register", str(path), "--root", str(root)])
            self.assertEqual(code, 2)
            self.assertIn("E_CONFIRMATION_MISSING", codes_of(json.loads(out.getvalue())))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
