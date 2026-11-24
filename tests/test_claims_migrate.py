"""``scripts/claims_migrate.py`` 离线测试与本仓 strict / 形状回归（M9-D1）。"""

from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from codist import claims_check, claims_store, prd_parse

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "scripts" / "claims_migrate.py"


def _load_migrate_module():
    spec = importlib.util.spec_from_file_location("claims_migrate", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


claims_migrate = _load_migrate_module()


def _write_sample_project(root: Path) -> tuple[Path, list[dict]]:
    project = root / "demo"
    project.mkdir(parents=True, exist_ok=True)
    doc_path = project / "2026-11-25-sample.md"
    doc_path.write_text(
        "## 仅标题节\n\n"
        "一段不含规范词的背景说明。\n\n"
        "## 规范条款节\n\n"
        "- 第一条列表规则必须落盘。\n"
        "第二条规范句不得跳过。\n",
        encoding="utf-8",
    )
    return project, claims_store.document_claims(project)


class ClaimsMigrateTest(unittest.TestCase):
    def test_backfill_only_when_digest_matches(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project, docs = _write_sample_project(base)
            self.assertEqual(len(docs), 3)

            claims_file = project / "claims.json"
            report_file = base / "migrate-report.json"
            initial = {
                "schema": claims_store.SCHEMA_V2,
                "project": "demo",
                "claims": {
                    docs[0]["id"]: {
                        "anchor": docs[0]["anchor"],
                        "digest": docs[0]["digest"],
                        "verdict": "out_of_scope",
                        "reason": "纯背景小节",
                        "owner": "operator",
                    },
                    docs[1]["id"]: {
                        "anchor": docs[1]["anchor"],
                        "digest": docs[1]["digest"],
                        "verdict": "prd",
                        "target": "REQ-01",
                        "note": "保留备注",
                        "custom_extra": "keep-me",
                    },
                    docs[2]["id"]: {
                        "anchor": docs[2]["anchor"],
                        "digest": docs[2]["digest"],
                        "verdict": "to_prd",
                        "target": "REQ-02",
                    },
                },
            }
            claims_store.save(claims_file, initial)
            raw_before = claims_file.read_bytes()

            # 默认无 --apply：零写盘
            dry = claims_migrate.run_migration(
                project, claims_file, apply=False, report_path=report_file
            )
            self.assertEqual(dry["changed"], 3)
            self.assertEqual(dry["counts"]["backfilled"], 3)
            self.assertEqual(claims_file.read_bytes(), raw_before)
            self.assertFalse(report_file.exists())

            # --apply 落盘
            applied = claims_migrate.run_migration(
                project, claims_file, apply=True, report_path=report_file, at="2026-11-25T00:00:00Z"
            )
            self.assertEqual(applied["changed"], 3)
            self.assertEqual(
                applied["counts"],
                {"backfilled": 3, "missing_entry": 0, "digest_drift": 0, "unchanged": 0},
            )
            self.assertEqual(applied["items"], [])
            self.assertTrue(report_file.is_file())

            migrated = claims_store.load(claims_file)["claims"]
            for doc in docs:
                entry = migrated[doc["id"]]
                self.assertEqual(entry["kind"], doc["kind"])
                self.assertEqual(entry["text"], doc["text"])
                self.assertEqual(entry["digest"], doc["digest"])
                self.assertEqual(entry["full_digest"], doc["full_digest"])
                self.assertEqual(entry["section_digest"], doc["section_digest"])
                self.assertEqual(entry["anchor"], doc["anchor"])
                if "body_digest" in doc:
                    self.assertEqual(entry["body_digest"], doc["body_digest"])
                else:
                    self.assertNotIn("body_digest", entry)

            # 判定与附加键原样保留
            self.assertEqual(migrated[docs[0]["id"]]["verdict"], "out_of_scope")
            self.assertEqual(migrated[docs[0]["id"]]["reason"], "纯背景小节")
            self.assertEqual(migrated[docs[0]["id"]]["owner"], "operator")
            self.assertEqual(migrated[docs[1]["id"]]["verdict"], "prd")
            self.assertEqual(migrated[docs[1]["id"]]["target"], "REQ-01")
            self.assertEqual(migrated[docs[1]["id"]]["note"], "保留备注")
            self.assertEqual(migrated[docs[1]["id"]]["custom_extra"], "keep-me")
            self.assertEqual(migrated[docs[2]["id"]]["verdict"], "to_prd")
            self.assertEqual(migrated[docs[2]["id"]]["target"], "REQ-02")

    def test_digest_drift_is_reported_not_touched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project, docs = _write_sample_project(base)
            claims_file = project / "claims.json"
            report_file = base / "migrate-report.json"

            drifted_id = docs[1]["id"]
            drifted_entry = {
                "anchor": docs[1]["anchor"],
                "digest": "0000000000000000",
                "verdict": "prd",
                "target": "REQ-01",
                "note": "不得被修改",
            }
            drifted_json_before = json.dumps(drifted_entry, ensure_ascii=False, sort_keys=True)

            # 场景 A：只有漂移条目与缺失条目（无 backfilled）-> 整文件逐字节不变
            initial_only_drift = {
                "schema": claims_store.SCHEMA_V2,
                "claims": {
                    drifted_id: drifted_entry,
                },
            }
            claims_store.save(claims_file, initial_only_drift)
            file_bytes_before = claims_file.read_bytes()

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = claims_migrate.main([
                    "--project", str(project),
                    "--claims", str(claims_file),
                    "--report", str(report_file),
                    "--apply",
                    "--json",
                ])
            self.assertEqual(rc, 2)
            self.assertEqual(claims_file.read_bytes(), file_bytes_before)

            report = json.loads(report_file.read_text(encoding="utf-8"))
            self.assertEqual(report["counts"]["digest_drift"], 1)
            self.assertEqual(report["counts"]["missing_entry"], 2)
            self.assertEqual(report["counts"]["backfilled"], 0)
            by_id = {item["id"]: item["reason"] for item in report["items"]}
            self.assertEqual(by_id[drifted_id], "digest-drift")
            self.assertEqual(by_id[docs[0]["id"]], "missing-entry")
            self.assertEqual(by_id[docs[2]["id"]], "missing-entry")

            # 场景 B：混合可迁移条目 + 漂移条目 + 缺失条目 -> 漂移条目仍逐字节不变、缺失不创建
            mixed = {
                "schema": claims_store.SCHEMA_V2,
                "claims": {
                    docs[0]["id"]: {
                        "anchor": docs[0]["anchor"],
                        "digest": docs[0]["digest"],
                        "verdict": "out_of_scope",
                        "reason": "标题节",
                    },
                    drifted_id: dict(drifted_entry),
                },
            }
            claims_store.save(claims_file, mixed)
            report_mixed = claims_migrate.run_migration(
                project, claims_file, apply=True, report_path=report_file
            )
            self.assertEqual(report_mixed["counts"]["backfilled"], 1)
            self.assertEqual(report_mixed["counts"]["digest_drift"], 1)
            self.assertEqual(report_mixed["counts"]["missing_entry"], 1)

            after_claims = claims_store.load(claims_file)["claims"]
            self.assertEqual(
                json.dumps(after_claims[drifted_id], ensure_ascii=False, sort_keys=True),
                drifted_json_before,
            )
            self.assertNotIn(docs[2]["id"], after_claims)
            self.assertIn(drifted_id, [item["id"] for item in report_mixed["items"]])

    def test_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            project, docs = _write_sample_project(base)
            claims_file = project / "claims.json"
            report_file = base / "migrate-report.json"

            initial = {
                "schema": claims_store.SCHEMA_V2,
                "claims": {
                    doc["id"]: {
                        "anchor": doc["anchor"],
                        "digest": doc["digest"],
                        "verdict": "out_of_scope",
                        "reason": "测试样例",
                    }
                    for doc in docs
                },
            }
            claims_store.save(claims_file, initial)

            first = claims_migrate.run_migration(
                project, claims_file, apply=True, report_path=report_file
            )
            self.assertEqual(first["changed"], len(docs))
            self.assertEqual(first["counts"]["backfilled"], len(docs))
            self.assertNotEqual(first["claims_sha256_before"], first["claims_sha256_after"])
            bytes_after_first = claims_file.read_bytes()

            second = claims_migrate.run_migration(
                project, claims_file, apply=True, report_path=report_file
            )
            self.assertEqual(second["changed"], 0)
            self.assertEqual(second["counts"]["backfilled"], 0)
            self.assertEqual(second["counts"]["unchanged"], len(docs))
            self.assertEqual(second["claims_sha256_before"], second["claims_sha256_after"])
            self.assertEqual(claims_file.read_bytes(), bytes_after_first)


class RealRepoClaimsStrictTest(unittest.TestCase):
    """本仓真实文件回归：strict 零红 + 不存在缺 kind / full_digest 的骨架条目。"""

    def test_real_repo_strict_is_green(self) -> None:
        project_dir = ROOT / "reqdiscuss" / "codist"
        claims_data = claims_store.load(project_dir / "claims.json")
        documents = claims_store.document_claims(project_dir)
        block, prd_findings = prd_parse.parse_document(
            (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
        )
        self.assertEqual(prd_findings, [])
        self.assertIsNotNone(block)
        requirements = {
            item["req_id"]: [ref for ref in item.get("source_refs") or [] if isinstance(ref, str)]
            for item in block["requirements"]
        }
        findings = claims_check.check_strict(claims_data["claims"], documents, requirements)
        self.assertEqual(findings, [])

    def test_real_repo_no_skeleton_entries_missing_kind_or_full_digest(self) -> None:
        claims_data = claims_store.load(ROOT / "reqdiscuss" / "codist" / "claims.json")
        missing_kind = [
            cid for cid, entry in claims_data["claims"].items()
            if not isinstance(entry, dict) or not entry.get("kind")
        ]
        missing_full_digest = [
            cid for cid, entry in claims_data["claims"].items()
            if not isinstance(entry, dict) or not entry.get("full_digest")
        ]
        missing_section_digest = [
            cid for cid, entry in claims_data["claims"].items()
            if not isinstance(entry, dict) or not entry.get("section_digest")
        ]
        self.assertEqual(missing_kind, [], f"存在缺 kind 的骨架条目：{missing_kind[:5]}")
        self.assertEqual(
            missing_full_digest, [], f"存在缺 full_digest 的骨架条目：{missing_full_digest[:5]}"
        )
        self.assertEqual(
            missing_section_digest, [], f"存在缺 section_digest 的骨架条目：{missing_section_digest[:5]}"
        )


if __name__ == "__main__":
    unittest.main()
