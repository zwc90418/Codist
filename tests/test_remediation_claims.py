"""DRW-0065/T01 的普通 claims 归一化、拒绝和 CLI 接缝。"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import claims_check, claims_store

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = {"id": "demo/doc#01.1", "anchor": "demo/doc#01", "digest": "original"}
SHAPE = "E_CLAIM_SHAPE"
UNKNOWN = "E_CLAIM_TARGET_UNKNOWN"
UNCLAIMED = "E_REQ_NO_CLAIM"
STRICT_FIX = "claims.json 必须是 {schema, claims:{条款 id: 判定对象}}；按 codist.claims init 的形状修"
UNKNOWN_FIX = "target 必须是 PRD 里真实存在的 REQ；merged 必须指向另一条已判定的条款"
ABSENT = object()


class ClaimsTargetNormalization(unittest.TestCase):
    def _ordinary_result(self, verdict, target):
        entry = {"verdict": verdict, "digest": DOCUMENT["digest"]}
        if target is not ABSENT:
            entry["target"] = target
        try:
            return claims_check.check({DOCUMENT["id"]: entry}, [DOCUMENT], {"REQ-1": []})
        except TypeError as exc:
            return f"TypeError: {exc}"

    def _check_branches(self, verdict, expected_codes):
        mismatches = []
        for target in (" \tREQ-1\n ", [" \tREQ-1\n "]):
            result = self._ordinary_result(verdict, target)
            codes = [item["code"] for item in result] if isinstance(result, list) else result
            if codes != expected_codes:
                mismatches.append(f"{verdict} target={target!r}: {codes!r} != {expected_codes!r}")
        self.assertEqual(mismatches, [])

    def test_prd_string_trim_and_single_element_list(self):
        self._check_branches("prd", [])

    def test_to_prd_single_element_list_not_claimed(self):
        self._check_branches("to_prd", [UNCLAIMED])

    def _invalid_shape_mismatches(self):
        malformed = (ABSENT, "", " \t\n ", [], ["REQ-1", "REQ-2"], [1], [None],
                     [""], [" \t "], [["REQ-1"]], None, 1, 1.5, True, {})
        mismatches = []
        for verdict in ("prd", "to_prd"):
            for target in malformed:
                result = self._ordinary_result(verdict, target)
                if isinstance(result, list) and [item["code"] for item in result] == [SHAPE, UNCLAIMED]:
                    finding = result[0]
                    if (finding["path"] == DOCUMENT["id"] and "target" in finding["message"]
                            and "target" in finding["fix"] and "单元素" in finding["fix"]
                            and '"REQ-1"' in finding["fix"] and "改为" in finding["fix"]
                            and finding["fix"] != STRICT_FIX):
                        continue
                label = "<缺字段>" if target is ABSENT else repr(target)
                mismatches.append(f"{verdict} target={label}: {result!r}")
        return mismatches

    def _run_cli(self, cwd, *args):
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "codist.claims", "check", *args],
            cwd=cwd, env=env, capture_output=True, encoding="utf-8", timeout=30, check=False,
        )

    def _cli_mismatches(self, target, expected_code):
        mismatches = []
        launcher = "py -X utf8" if shutil.which("py") else "python -X utf8"
        with tempfile.TemporaryDirectory(prefix="codist-claims-") as temp:
            root = Path(temp)
            project_name = "claim project"
            project = root / project_name
            project.mkdir()
            (project / "doc.md").write_text("# Demo\n\n## Clause\n\n- 必须记录每个判定。\n", encoding="utf-8")
            doc = claims_store.document_claims(project)[0]
            prd = {"schema": "codist/prd@2", "requirements": [{"req_id": "REQ-1"}], "acceptance": []}
            prd_name = "check prd.md"
            (root / prd_name).write_text("```codist-prd\n" + json.dumps(prd) + "\n```\n", encoding="utf-8")
            claims_name = "claim input.json"
            entry = {"verdict": "prd", "target": target, "digest": doc["digest"]}
            claims_store.save(root / claims_name, {"schema": claims_store.SCHEMA, "claims": {doc["id"]: entry}})
            broken_name = "broken claims.json"
            broken_text = "{"
            (root / broken_name).write_text(broken_text, encoding="utf-8")
            try:
                json.loads(broken_text)
            except json.JSONDecodeError as exc:
                broken_detail = f"claims.json 不可用：{exc}"
            for json_flag in ((), ("--json",)):
                def run(filename):
                    return self._run_cli(root, "--prd", prd_name, "--project", project_name,
                                         "--claims", filename, *json_flag)

                mode = "json" if json_flag else "text"
                result = run(claims_name)
                if not self._target_cli_matches(result, bool(json_flag), doc["id"], expected_code):
                    mismatches.append(f"target/{mode}: {result!r}")

                missing_name = "missing claims.json"
                missing = run(missing_name)
                missing_detail = f"{missing_name} 不存在"
                init = f"{launcher} -m codist.claims init --project '{project_name}' --claims '{missing_name}' --write"
                if not self._file_cli_matches(missing, missing_detail, (init,), "；先跑 codist.claims init --write"):
                    mismatches.append(f"missing/{mode}: {missing!r}")

                broken = run(broken_name)
                diagnose = f"{launcher} -m json.tool '{broken_name}'"
                check = (f"{launcher} -m codist.claims check --claims '{broken_name}'"
                         f" --project '{project_name}' --prd '{prd_name}'")
                if not self._file_cli_matches(broken, broken_detail, ("有效备份", diagnose, "修复", check)):
                    mismatches.append(f"unparseable/{mode}: {broken!r}")
        return mismatches

    def _target_cli_matches(self, result, json_mode, claim_id, code):
        if result.returncode != 2 or not result.stdout or not result.stderr:
            return False
        first = result.stderr.splitlines()[0]
        if json_mode:
            try:
                findings = json.loads(result.stdout)
                target, unclaimed = findings
                if (set(target) != {"code", "path", "severity", "message", "fix"}
                        or (target["code"], target["path"], target["severity"]) != (code, claim_id, "block")
                        or (unclaimed["code"], unclaimed["path"]) != (UNCLAIMED, "REQ-1")):
                    return False
                message, fix = target["message"], target["fix"]
            except (ValueError, TypeError, KeyError):
                return False
        else:
            lines = result.stdout.splitlines()
            prefix = f"{code} {claim_id}: "
            if (len(lines) != 4 or not lines[0].startswith(prefix)
                    or not lines[1].startswith("  fix: ")
                    or not lines[2].startswith(f"{UNCLAIMED} REQ-1: ")
                    or not lines[3].startswith("  fix: ")):
                return False
            message, fix = lines[0][len(prefix):], lines[1].removeprefix("  fix: ")
        if not first.startswith(f"{code}: ") or message not in first or f"fix: {fix}" not in first:
            return False
        if code == UNKNOWN:
            return message == "target 'REQ-999' 不在 PRD 里" and fix == UNKNOWN_FIX
        return ("target" in message and "target" in fix and "单元素" in fix
                and '"REQ-1"' in fix and "改为" in fix and fix != STRICT_FIX)

    def _file_cli_matches(self, result, detail, fix_parts, stdout_suffix=""):
        prefix = f"{SHAPE}: {detail}"
        first = result.stderr.partition("\n")[0]
        return (result.returncode == 2 and result.stdout == prefix + stdout_suffix + "\n"
                and first.startswith(prefix) and "fix: " in first
                and all(part in first.partition("fix: ")[2] for part in fix_parts))

    def _merged_mismatches(self):
        source = DOCUMENT
        terminal = {**DOCUMENT, "id": "demo/doc#01.2"}
        claims = {source["id"]: {"verdict": "merged", "target": terminal["id"], "digest": source["digest"]},
                  terminal["id"]: {"verdict": "prd", "target": "REQ-1", "digest": terminal["digest"]}}
        docs = [source, terminal]
        requirements = {"REQ-1": []}
        mismatches = []
        result = claims_check.check(claims, docs, requirements)
        if result:
            mismatches.append(f"merged 合法链: {result!r}")
        for malformed in ([terminal["id"]], f" {terminal['id']} ", source["id"]):
            claims[source["id"]]["target"] = malformed
            result = claims_check.check(claims, docs, requirements)
            if [item["code"] for item in result] != [UNKNOWN]:
                mismatches.append(f"merged target={malformed!r}: {result!r}")
        return mismatches

    def test_invalid_shapes_report_claim_shape(self):
        mismatches = self._invalid_shape_mismatches()
        mismatches.extend(self._cli_mismatches(" \t ", SHAPE))
        mismatches.extend(self._merged_mismatches())
        self.assertEqual(mismatches, [])

    def test_invalid_shapes_permanent_negative(self):
        self.assertEqual(self._invalid_shape_mismatches(), [])

    def test_claims_cli_stderr_permanent_negative(self):
        self.assertEqual(self._cli_mismatches(" \t ", SHAPE), [])

    def test_invalid_shapes_red_probe(self):
        self.test_invalid_shapes_permanent_negative()

    def test_claims_cli_stderr_red_probe(self):
        self.test_claims_cli_stderr_permanent_negative()

    def test_unknown_target_after_normalization(self):
        mismatches = []
        for verdict in ("prd", "to_prd"):
            for target in (" REQ-999 ", [" REQ-999 "]):
                result = self._ordinary_result(verdict, target)
                if (not isinstance(result, list) or [item["code"] for item in result] != [UNKNOWN, UNCLAIMED]
                        or result[0]["message"] != "target 'REQ-999' 不在 PRD 里"):
                    mismatches.append(f"{verdict} target={target!r}: {result!r}")
        mismatches.extend(self._cli_mismatches(" REQ-999 ", UNKNOWN))
        self.assertEqual(mismatches, [])

    def test_strict_and_merged_regression(self):
        raw = (ROOT / "tests" / "test_claims_strict.py").read_bytes()
        self.assertEqual(len(raw), 26227)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "d2c57a1a64d551c71c701e8e4b77fc7ae0760680d993a4330513ec800cf9eba5")
        self.assertEqual(claims_check.CLAIM_FIX[SHAPE], STRICT_FIX)
        strict = claims_check.check_strict({DOCUMENT["id"]: "invalid entry"}, [DOCUMENT], {})
        self.assertEqual([(item["code"], item["fix"]) for item in strict], [(SHAPE, STRICT_FIX)])
        self.assertEqual(self._merged_mismatches(), [])
