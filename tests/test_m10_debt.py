from __future__ import annotations

import hashlib, io, json, subprocess, tempfile, unittest
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import date
from pathlib import Path
from unittest.mock import patch

from codist import closure, closure_debt as debt, drawing_schema, ledger_core, ledger_store, prd_registry
from codist.canonical import prd_digest, prd_hash
from tests.registration_support import fixture_append
from tests.support import SAMPLE_MANUAL_POLICY, sample_block, sample_markdown

REPO_ROOT, CLOSE, BEFORE = Path(__file__).resolve().parents[1], date(2026, 12, 2), date(2026, 11, 30)
STAMP, CHECK_AT = "2025-01-01T00:00:00-05:00", "2026-12-01T12:00:00-05:00"
URGENT, PRD_PATH, RUN_COMMAND = ("AC-40", "AC-43", "AC-46", "AC-47"), "docs/prd-contract-baseline.json", "{python} -m codist.example --help"
ORDINARY = {
    "prd": (PRD_PATH + '#["AC-07","manual_fields"]', "prd:manual_fields"),
    "layers": ('arch/layers-allowlist.json#["alpha","beta"]', "layers"),
    "clock": ('arch/clock-allowlist.json#["src/codist/example.py",11]', "clock"),
    "ratchet": ('arch/ratchet.json#["src/codist/other.py"]', "ratchet"),
    "capability": ('docs/capability-baseline.json#["cli:codist.example"]', "capability:cli:codist.example"),
    "run_debt": ('drawings/RUN-DEBT.json#["DRW-0005",5,"T05","C-03","{python} -m codist.example --help"]', RUN_COMMAND),
    "manual": ('dispatch/M1/manual.jsonl#["AC-02"]', "manual:AC-02"),
    "review": ('reviews/REVIEW-DEBT.json#["drawing","DRW-0047",1]', "review"),
}

def digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

def sample_drawing_doc(drawing_id: str, rev: int, task_id: str, run_id: str, cmd: str, expect_exit: int = 0) -> tuple[dict, str]:
    block = {"schema": "codist/drawing@7", "drawing_id": drawing_id, "revision": rev,
             "title": f"离线夹具 {drawing_id}", "milestone": "M10A", "entry": task_id,
             "prd": {"id": "PRD-0001", "rev": 1, "hash": "1" * 64},
             "tasks": [{"task_id": task_id, "title": "测试任务", "kind": "fix", "depends_on": [],
                        "steps": [{"n": 1, "intent": "green", "do": "执行检查", "expect": f"exit {expect_exit}",
                                   "run": {"id": run_id, "cmd": cmd, "expect_exit": expect_exit}}]}]}
    return block, f"# {drawing_id}\n\n```codist-drawing\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"


class DebtClearance(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.block = sample_block()
        template = next(ac for ac in self.block["acceptance"] if ac["ac_id"] == "AC-07")
        template["verify"].pop("why")
        self.block["requirements"][0]["acceptance"].extend(URGENT)
        self.block["acceptance"].extend(dict(deepcopy(template), ac_id=ac_id) for ac_id in URGENT)
        baseline = [{"ac_id": ac_id, "rule": "manual_fields", "due": "2026-12-01" if ac_id == "AC-07" else "2026-12-31",
                     "owner": "supervisor", "reason": "离线契约债"} for ac_id in ("AC-07", *URGENT)]
        self.sources = {
            "prd": {"schema": "codist/prd-contract-baseline@1", "frozen_at": "2026-11-29", "items": baseline},
            "layers": [{"from": "alpha", "to": "beta", "owner": "supervisor", "reason": "层例外", "due": "M9@2027-01-01"}],
            "clock": [{"path": "src/codist/example.py", "line": 11, "owner": "supervisor", "reason": "时钟例外",
                       "due": "M10A@2026-12-01"}],
            "ratchet": {"src/codist/other.py": {"owner": "supervisor", "lines": 401, "due": "M10A@2026-12-01"},
                        "src/codist/larger.py": {"owner": "supervisor", "lines": 410}},
            "capability": {"schema": "codist/capability-baseline@1", "items": [
                {"capability": "cli:codist.example", "kind": "cli", "owner": "supervisor", "due": "2026-12-01"}]},
            "run_debt": {"schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-12-01", "items": [
                {"drawing": "DRW-0005", "rev": 5, "task": "T05", "run": "C-03", "expected": "X-03",
                 "cmd": RUN_COMMAND, "reason": "待补断言", "target_milestone": "M10A"}]},
            "manual": [{"ac_id": "AC-02", "owner": "supervisor", "status": "open", "due": "2026-12-01",
                        "by": "", "at": "", "evidence": ""}],
            "review": {"schema": "codist/review-debt@1", "items": [
                self.review_row(number, "placeholder", "2025-12-31") for number in range(1, 47)]},
        }
        self.index = {}
        self.ledger = ledger_store.Ledger(self.root)
        self.ledger.path.parent.mkdir()
        self.ledger.path.touch()
        self.record_arch()
        self.record_close()
        self.write_prd(register=True)
        self.original = deepcopy(self.sources)
        for table in ORDINARY:
            self.write_table(table)
        self.git("init", "--quiet", "--template=")
        self.revision = self.commit_tables("immutable debt fixture")
        self.enterContext(patch.object(debt, "FROZEN_REV", self.revision))
        self.sources["review"]["items"].append(self.review_row(47, "placeholder", "2026-12-01"))
        self.write_table("review")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True,
                              text=True, timeout=10).stdout.strip()

    def commit_tables(self, message="fixture snapshot"):
        self.git("-c", "core.autocrlf=false", "add", "--", *(key.split("#")[0] for key, _ in ORDINARY.values()))
        tree = self.git("write-tree")
        return self.git("-c", "user.name=Fixture", "-c", "user.email=offline@example.invalid",
                        "commit-tree", tree, "-m", message)

    def event(self, kind, role, obj, payload, **kwargs):
        actor = {"role": role, "id": f"offline-{role}"}
        if kind in ledger_core.REGISTRATION_EVENTS:
            return fixture_append(self.ledger, kind, actor, obj, payload, at=STAMP, **kwargs)
        return self.ledger.append(kind, actor, obj, payload, at=STAMP, **kwargs)

    def record_arch(self):
        self.event("arch.registered", "validator", {"kind": "arch", "id": "ARCH-0001", "rev": 12},
                   {"arch_id": "ARCH-0001", "revision": 12, "arch_hash": "1" * 64})

    def record_close(self):
        self.event("milestone.closed", "validator", {"kind": "milestone", "id": "M9"},
                   {"milestone_id": "M9", "evidence_digest": "2" * 64})

    def record_prd(self):
        conf = self.block["confirmation"]
        hsh, dig = prd_hash(self.block), conf["digest"]
        ev = self.event("prd.registered", "validator",
                        {"kind": "prd", "id": self.block["prd_id"], "rev": self.block["revision"]},
                        {"prd_id": self.block["prd_id"], "revision": self.block["revision"], "prd_hash": hsh,
                         "digest": dig, "title": self.block["title"],
                         "req_count": len(self.block["requirements"]), "ac_count": len(self.block["acceptance"]),
                         "confirmed_by": conf["by"], "confirmed_at": conf["at"],
                         **({"authorization": conf["authorization"]} if "authorization" in conf else {})})
        prd_registry.write_artifact(self.root, self.block, hsh, dig)
        prd_registry.append_registry(self.root, {"prd_id": self.block["prd_id"], "revision": self.block["revision"],
                                                 "prd_hash": hsh, "digest": dig, "at": ev["at"]})

    def record_drawing(self, block: dict):
        hsh = drawing_schema.drawing_hash(block)
        self.event("drawing.validated", "validator",
                   {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
                   {"drawing_id": block["drawing_id"], "revision": block["revision"], "drawing_hash": hsh,
                    "json_hash": hsh, "prd": block["prd"], "task_ids": [t["task_id"] for t in block["tasks"]]})
        return hsh

    def append_invalid(self, kind, role, obj, payload):
        last = self.ledger.verified_events()[-1]
        invalid = {**last, "seq": last["seq"] + 1, "prev_hash": last["hash"], "type": kind,
                   "event_id": "invalid-fixture", "actor": {"role": role, "id": f"offline-{role}"},
                   "object": obj, "payload": payload}
        invalid["hash"] = ledger_core.envelope_hash(invalid)
        with self.ledger.path.open("ab") as handle:
            handle.write(json.dumps(invalid).encode() + b"\n")
        return invalid["seq"]

    @staticmethod
    def review_row(number, status, due):
        return {"artifact": {"kind": "drawing", "id": f"DRW-{number:04}", "rev": 1, "hash": "0" * 64},
                "status": status, "due": due, "owner": "supervisor", "reason": "离线占位夹具",
                "target_milestone": "M9"}

    def write(self, relative, value):
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)).encode("utf-8")
        target.write_bytes(raw)
        return {"path": relative, "sha256": hashlib.sha256(raw).hexdigest()}

    def write_table(self, table):
        val = "\n".join(map(json.dumps, self.sources[table])) + "\n" if table == "manual" else self.sources[table]
        self.write(ORDINARY[table][0].split("#")[0], val)

    def write_prd(self, *, register=False):
        self.block["confirmation"]["digest"] = prd_digest(self.block["requirements"], self.block["acceptance"])
        self.sources["prd"]["prd"] = {"id": self.block["prd_id"], "revision": self.block["revision"], "hash": prd_hash(self.block)}
        self.write("prd/PRD-0001.md", sample_markdown(self.block))
        self.write_table("prd")
        if register: self.record_prd()

    def repair_ac(self, ac_id: str, *, remove_baseline=True, register=True, bump_rev=True):
        if bump_rev: self.block["revision"] += 1
        next(item for item in self.block["acceptance"] if item["ac_id"] == ac_id)["verify"].update(SAMPLE_MANUAL_POLICY)
        if remove_baseline: self.sources["prd"]["items"] = [r for r in self.sources["prd"]["items"] if r["ac_id"] != ac_id]
        self.write_prd(register=register)

    def repair_prd(self): self.repair_ac("AC-07")

    def verify(self, today=CLOSE):
        self.write(debt.DISPOSITIONS, self.index)
        before = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        with redirect_stdout(io.StringIO()) as output:
            result = debt.main(["--root", str(self.root), "--milestone", "M10A", "--now", today.isoformat()])
        report = json.loads(output.getvalue())
        self.assertEqual(result, 0 if report["ok"] else 2)
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()})
        report["exit"] = result
        return report

    def ordinary(self, table):
        key, check = ORDINARY[table]
        sources = self.original
        rows = {"prd": sources["prd"]["items"][0], "layers": sources["layers"][0], "clock": sources["clock"][0],
                "ratchet": sources["ratchet"]["src/codist/other.py"], "capability": sources["capability"]["items"][0],
                "manual": sources["manual"][0], "review": self.sources["review"]["items"][-1],
                "run_debt": {**sources["run_debt"]["items"][0], "due": "2026-12-01", "owner": "supervisor"}}
        return key, rows[table], check

    def urgent(self, ac_id):
        return PRD_PATH + f'#["{ac_id}","manual_fields"]', next(r for r in self.original["prd"]["items"] if r["ac_id"] == ac_id)

    def authorize(self, key, row):
        self.index.setdefault(key, {})["authorization"] = self.write(f"proof/{digest(row)}.extension.json", {
            "schema": "codist/debt-extension@1", "debt": key, "debt_sha256": digest(row), "by": "operator",
            "reason": f"为 {row['ac_id']} 请求单笔处置窗口", "target_milestone": "M10", "from_due": "2026-11-30", "due": row["due"]})

    def dispose(self, key, row, kind, evidence, seq, **claimed):
        self.index.setdefault(key, {})["disposition"] = self.write(f"proof/{digest(row)}.disposition.json", {
            "schema": "codist/debt-disposition@1", "kind": kind, "debt": key, "debt_sha256": digest(row),
            "event_seq": seq, "evidence": evidence, **claimed})

    def clear(self, key, row, check, *, accepted=True, source=None, unpinned=False):
        binding, prefix = {"debt": key, "debt_sha256": digest(row), "check": check}, f"proof/{digest(row)}"
        raw = {**binding, "ok": True, "exit_code": 0, "findings": [], "stdout": "offline fixture", "stderr": "", **(source or {})}
        evidence = self.write(f"{prefix}.cleared.json", {
            **binding, "schema": "codist/debt-clearance@1", "outcome": "settled", "exit_code": 0,
            "source": self.write(f"{prefix}.source.json", raw)})
        seq = 1
        if accepted:
            obj, report = {"kind": "task", "id": "DRW-0005/T05", "rev": 5}, ({**evidence, "sha256": "0" * 64} if unpinned else evidence)
            review = self.event("review.received", "reviewer", obj, {
                "review_id": digest(row), "dispatch_id": "offline", "verdict": "pass", "counts": {}, "findings": [], "report": report})
            seq = self.event("task.accepted", "supervisor", obj, {"task_id": obj["id"], "review_id": digest(row)},
                             cause_seq=review["seq"])["seq"]
        self.dispose(key, row, "cleared", evidence, seq)

    def dispose_all(self):
        for table in ORDINARY: self.clear(*self.ordinary(table))
        for ac_id in URGENT:
            key, row = self.urgent(ac_id)
            self.authorize(key, row)
            self.clear(key, row, "prd:manual_fields")

    def assert_blocked(self, report, subject, detail):
        self.assertEqual(report["exit"], 2, report)
        self.assertFalse(report["ok"], report)
        self.assertTrue(any(f["subject"] == subject and detail in f["detail"] for f in report["findings"]), report)

    def test_prd_check_green_at_close(self):
        self.assertEqual(self.verify(BEFORE)["prd_check_exit"], 0)
        result = self.verify()
        self.assertEqual(result["prd_check_exit"], 2, result)
        self.assertIn("E_PRD_BASELINE_OVERDUE", {f["code"] for f in result["findings"] if f["subject"] == "prd/PRD-0001.md"})
        self.repair_prd()
        self.dispose_all()
        result = self.verify()
        self.assertEqual(result["prd_check_exit"], 0)
        self.assertEqual(result["exit"], 2, result)
        prd_key = ORDINARY["prd"][0]
        self.assertEqual(result["dispositions"][prd_key]["status"], "cleared")
        self.assertEqual(result["dispositions"][prd_key]["verification"]["exit_code"], 0)
        for table in ("prd", "layers", "clock", "ratchet"):
            path = ORDINARY[table][0].split("#")[0]
            self.assertIn(path, result["tables"])
            with self.subTest(missing=table):
                (self.root / path).unlink()
                missing = self.verify()
                self.assert_blocked(missing, path, "必需原表缺失")
                faults = missing["findings"]
                self.assertTrue(any(row["code"] == "E_FIELD_MISSING" and row["subject"] == path for row in faults), faults)
                self.write_table(table)

    def test_each_due_debt_disposed(self):
        self.dispose_all()
        forged = self.verify()
        expected = {key for key, _ in ORDINARY.values()}
        self.assertEqual(set(forged["dispositions"]), expected)
        self.assertEqual({k: row["status"] for k, row in forged["dispositions"].items()}, dict.fromkeys(expected, "blocked"))
        self.assert_blocked(forged, ORDINARY["prd"][0], "现行 PRD 基线仍豁免该笔债")
        self.repair_prd()
        report = self.verify()
        self.assertEqual(report["dispositions"][ORDINARY["prd"][0]]["status"], "cleared")
        self.assertEqual(report["dispositions"][ORDINARY["prd"][0]]["verification"]["ac_id"], "AC-07")
        for key in expected - {ORDINARY["prd"][0]}:
            self.assertEqual(report["dispositions"][key]["status"], "blocked", key)
        self.assertEqual(report["tables"]["reviews/REVIEW-DEBT.json"]["historical_placeholders"], 46)
        for key in sorted(expected):
            with self.subTest(missing=key):
                entry = self.index.pop(key)
                try:
                    self.assert_blocked(self.verify(), key, "缺逐笔处置")
                finally:
                    self.index[key] = entry
        artifact = next(self.root.glob("proof/*.cleared.json"))
        raw = artifact.read_bytes()
        artifact.write_bytes(raw + b" ")
        self.assertIn("凭证哈希不符", str(self.verify()["findings"]))
        artifact.write_bytes(raw)
        # 全部 46 条历史占位逐键核对：修改任一条报 REQ-187，冻结与活表同为非法日期均精确命中该占位键
        all_hist_keys = {f'reviews/REVIEW-DEBT.json#["drawing","DRW-{n:04}",1]' for n in range(1, 47)}
        for item in self.sources["review"]["items"][:46]: item["reason"] = "不可重写"
        self.write_table("review")
        self.assertEqual({f["subject"] for f in self.verify()["findings"] if "REQ-187" in f["detail"]}, all_hist_keys)
        for item, orig in zip(self.sources["review"]["items"][:46], self.original["review"]["items"][:46]): item["reason"] = orig["reason"]
        extra = self.sources["review"]["items"].pop()
        for item in self.sources["review"]["items"]: item["due"] = "2026-02-30"
        self.write_table("review")
        bad_rev = self.commit_tables("bad historical placeholder dates")
        self.sources["review"]["items"].append(extra)
        self.write_table("review")
        with patch.object(debt, "FROZEN_REV", bad_rev):
            bad_date_report = self.verify()
        self.assertEqual({f["subject"] for f in bad_date_report["findings"] if "day is out of range" in f["detail"]}, all_hist_keys)

    def test_batch_due_shift_rejected(self):
        self.repair_prd()
        self.dispose_all()
        for table in ("layers", "clock", "capability"):
            data = self.sources[table]
            row = data["items"][0] if table == "capability" else data[0]
            row["due"] = "2027-01-20" if table == "capability" else "M11@2027-01-20"
            self.write_table(table)
        result = self.verify()
        self.assertEqual(result["prd_check_exit"], 0)
        shifted = {ORDINARY[table][0] for table in ("layers", "clock", "capability")}
        for key in shifted:
            self.assert_blocked(result, key, "不得顺延或批量改期")

    def test_four_urgent_debts_require_separate_settlement(self):
        self.repair_prd()
        self.dispose_all()
        unrepaired = self.verify()
        self.assertEqual(set(unrepaired["urgent"]), set(URGENT))
        for ac_id in URGENT:
            key, row = self.urgent(ac_id)
            self.assertEqual(unrepaired["urgent"][ac_id]["status"], "blocked")
            self.assertIsNone(unrepaired["urgent"][ac_id].get("disposition_status"))
            self.assert_blocked(unrepaired, key, "现行 PRD 基线仍豁免该笔债")
        for ac_id in URGENT:
            self.repair_ac(ac_id)
        report = self.verify()
        for ac_id in URGENT:
            key, row = self.urgent(ac_id)
            self.assertEqual(report["urgent"][ac_id]["status"], "blocked")
            self.assertEqual(report["urgent"][ac_id]["disposition_status"], "cleared")
            self.assertEqual(report["urgent"][ac_id]["verification"]["ac_id"], ac_id)
            self.assertEqual(report["urgent"][ac_id]["original_sha256"], digest(row))
            for required, detail in (("authorization", "缺独立操作员授权"), ("disposition", "缺逐笔处置")):
                with self.subTest(ac=ac_id, missing=required):
                    ref = self.index[key].pop(required)
                    try:
                        missing = self.verify()
                        self.assert_blocked(missing, key, detail)
                        self.assertEqual(missing["urgent"][ac_id]["status"], "blocked")
                        if required == "disposition":
                            self.assertIsNone(missing["urgent"][ac_id].get("disposition_status"))
                    finally:
                        self.index[key][required] = ref
        key, row = self.urgent("AC-43")
        original = deepcopy(self.index[key])
        ref = original["authorization"]
        authorization = json.loads((self.root / ref["path"]).read_bytes())
        for field in ("reason", "target_milestone"):
            with self.subTest(missing=field):
                self.index[key]["authorization"] = self.write("proof/incomplete.json", {
                    name: value for name, value in authorization.items() if name != field})
                self.assert_blocked(self.verify(), key, "理由或 M10 到期目标")
        self.index[key]["authorization"] = self.index[self.urgent("AC-40")[0]]["authorization"]
        self.assert_blocked(self.verify(), key, "凭证复用，或未绑定单笔标识与原表行哈希")
        self.index[key] = original
        self.dispose(key, row, "adjudicated", original["disposition"], 1)
        self.assert_blocked(self.verify(), key, "普通裁决或顺延不算清偿")

    def test_prd_same_debt_red_to_green_rejects_neighbor_and_shortcuts(self):
        key, row, check = self.ordinary("prd")
        self.clear(key, row, check, accepted=False)
        # 1) 只修隔壁 AC-40，AC-07 仍红
        self.repair_ac("AC-40")
        self.assert_blocked(self.verify(), key, "现行 PRD 基线仍豁免该笔债")
        # 2) 只从基线删 AC-07 不修 PRD → 仍红
        self.sources["prd"]["items"] = [r for r in self.sources["prd"]["items"] if r["ac_id"] != "AC-07"]
        self.write_table("prd")
        self.assert_blocked(self.verify(), key, "契约缺陷仍在")
        # 3) 直接删掉 AC-07（AC 消失）+ 重注册 → 仍红
        saved_ac = deepcopy(next(ac for ac in self.block["acceptance"] if ac["ac_id"] == "AC-07"))
        self.block["revision"] += 1
        self.block["acceptance"] = [ac for ac in self.block["acceptance"] if ac["ac_id"] != "AC-07"]
        for req in self.block["requirements"]:
            req["acceptance"] = [a for a in req["acceptance"] if a != "AC-07"]
        self.write_prd(register=True)
        self.assert_blocked(self.verify(), key, "未唯一定位到受需求引用的 AC-07")
        # 4) 恢复并真实修复 AC-07 + 更新基线 pin，但不注册到账本 → 仍红
        self.block["revision"] += 1
        saved_ac["verify"].update(SAMPLE_MANUAL_POLICY)
        self.block["acceptance"].append(saved_ac)
        self.block["requirements"][0]["acceptance"].append("AC-07")
        self.write_prd(register=False)
        self.assert_blocked(self.verify(), key, "未在已核验账本注册或已漂移")
        # 5) 合法注册新 PRD 后，无 task.accepted/review.received 受理链仍仅 AC-07 变 cleared 且带实测依据
        self.record_prd()
        self.assertFalse(any(e["type"] in {"task.accepted", "review.received"} for e in self.ledger.verified_events()))
        report = self.verify()
        self.assertEqual(report["dispositions"][key]["status"], "cleared")
        ver = report["dispositions"][key]["verification"]
        self.assertEqual(ver["debt"], key)
        self.assertEqual((ver["artifact"]["rev"], ver["artifact"]["hash"]), (self.block["revision"], prd_hash(self.block)))
        self.assertEqual((ver["date"], ver["exit_code"]), (CLOSE.isoformat(), 0))
        for other_table in set(ORDINARY) - {"prd"}:
            self.assertEqual(report["dispositions"][ORDINARY[other_table][0]]["status"], "blocked")

    def test_vacuous_or_substituted_command_cannot_clear_run_debt(self):
        run_key, run_row, _ = self.ordinary("run_debt")
        # 1) 原债为 --help，或处置另指必退 0 命令 → 缺有效检查绑定，且绝不执行
        for fake_check in (RUN_COMMAND, "{python} -c 'raise SystemExit(0)'"):
            self.clear(run_key, run_row, fake_check, accepted=False)
            with patch.object(closure, "_run_command", side_effect=AssertionError("vacuous command must not run")):
                report = self.verify()
            self.assert_blocked(report, run_key, "本笔债缺有效检查绑定")
            self.assertEqual(report["dispositions"][run_key]["status"], "blocked")
        # 2) 已注册非空洞命令：实跑通过 → cleared 并带六要素；四种异常回执均拒
        self.repair_prd()
        self.write("test_ok.py", "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertEqual(1 + 1, 2)\n")
        real_cmd = "{python} -m unittest test_ok"
        block, md = sample_drawing_doc("DRW-0005", 6, "T05", "C-03", real_cmd, expect_exit=0)
        self.write("drawings/DRW-0005.md", md)
        drw_hash = self.record_drawing(block)
        self.sources["run_debt"]["items"] = []
        self.write_table("run_debt")
        self.clear(run_key, run_row, "{python} -c 'raise SystemExit(0)'", accepted=False)
        with patch.object(closure, "_run_command", side_effect=AssertionError("substituted command must not run")):
            self.assert_blocked(self.verify(), run_key, "清偿收据检查口径与已绑定命令不符")
        self.clear(run_key, run_row, real_cmd, accepted=False)
        self.assertFalse(any(e["type"] in {"task.accepted", "review.received"} for e in self.ledger.verified_events()))
        green = self.verify()
        self.assertEqual(green["dispositions"][run_key]["status"], "cleared", green["findings"])
        ver = green["dispositions"][run_key]["verification"]
        self.assertEqual((ver["debt"], ver["cmd"], ver["date"], ver["exit_code"]), (run_key, real_cmd, CLOSE.isoformat(), 0))
        self.assertEqual(ver["artifact"], {"kind": "drawing", "id": "DRW-0005", "rev": 6, "hash": drw_hash})
        self.assertTrue(ver["output_sha256"] and ver["content_sha256"])
        for bad_name, fake_res in (
            ("timeout", {"actual_exit": None, "timeout": True, "self_skipped": False, "isolation_violation": False}),
            ("nonzero", {"actual_exit": 1, "timeout": False, "self_skipped": False, "isolation_violation": False}),
            ("self_skipped", {"actual_exit": None, "timeout": False, "self_skipped": True, "isolation_violation": False}),
            ("isolation_violation", {"actual_exit": 42, "timeout": False, "self_skipped": False, "isolation_violation": True}),
        ):
            with self.subTest(bad=bad_name), patch.object(closure, "_run_command", return_value=fake_res):
                bad = self.verify()
            self.assert_blocked(bad, run_key, "逐笔命令实测未通过")
            self.assertEqual(bad["dispositions"][run_key]["status"], "blocked")

    def test_accepted_receipt_rejects_failed_original_with_valid_hashes(self):
        self.repair_prd()
        key, row, check = self.ordinary("prd")
        for failure in ({"exit_code": 3}, {"stdout": "E_FIELD_MISSING: gate rejected"},
                        {"stderr": "E_FIELD_MISSING: gate rejected"}):
            with self.subTest(failure=failure):
                self.clear(key, row, check, source=failure)
                result = self.verify()
                self.assert_blocked(result, key, "清偿原件不是本笔债的成功输出")
                self.assertEqual(result["dispositions"][key]["status"], "blocked")
        self.clear(key, row, "prd:two_criteria")
        self.assert_blocked(self.verify(), key, "清偿收据检查口径与原债绑定不符")

    def test_four_self_asserted_extensions_with_valid_hashes_are_rejected(self):
        self.repair_prd()
        for ac_id in URGENT:
            self.repair_ac(ac_id)
        self.dispose_all()
        report = self.verify()
        self.assertEqual(set(report["urgent"]), set(URGENT))
        self.assertEqual(len({self.index[self.urgent(ac)[0]]["authorization"]["sha256"] for ac in URGENT}), 4)
        for ac_id in URGENT:
            key, _ = self.urgent(ac_id)
            self.assert_blocked(report, key, "账本尚无绑定本债 ID、冻结行哈希、理由及 M10 目标的事件契约")
            self.assertEqual(report["urgent"][ac_id]["status"], "blocked")
            self.assertEqual(report["urgent"][ac_id]["disposition_status"], "cleared")

    def test_foreign_verified_adjudication_rejected_on_first_use(self):
        key, row, _ = self.ordinary("review")
        artifact = {"kind": "drawing", "id": "DRW-0048", "rev": 2}
        evidence = self.write("proof/foreign.json", artifact)
        event = self.event("finding.adjudicated", "reviewer", artifact,
                           {"fid": "foreign-review-finding", "verdict": "dismissed", "reason": "另一笔有效 v1 裁决"})
        self.assertEqual(self.ledger.verified_events()[-1], event)
        self.dispose(key, row, "adjudicated", evidence, event["seq"],
                     artifact={**artifact, "hash": evidence["sha256"]}, code="E_ARCH_RATCHET_GROWTH")
        self.assert_blocked(self.verify(), key, "与原债的制品版本不符")

    def test_gate_binding_matches_original_artifact_version_hash_and_code(self):
        artifact = {"kind": "drawing", "id": "DRW-0047", "rev": 1, "hash": "a" * 64}
        original = {"artifact": artifact, "code": "E_ARCH_RATCHET_GROWTH"}
        peer = {"artifact": {**artifact, "id": "DRW-0048"}, "code": original["code"]}
        debt._gate_binding(original, deepcopy(original), artifact["hash"])
        debt._gate_binding(peer, deepcopy(peer), artifact["hash"])
        for foreign in (peer, {**original, "artifact": {**artifact, "rev": 2}},
                        {**original, "artifact": {**artifact, "hash": "b" * 64}},
                        {**original, "code": "E_FIELD_MISSING"}):
            with self.subTest(foreign=foreign), self.assertRaisesRegex(ValueError, "与原债.*门禁码不符"):
                debt._gate_binding(original, foreign, foreign["artifact"]["hash"])
        with self.assertRaisesRegex(ValueError, "与原债.*门禁码不符"):
            debt._gate_binding(original, deepcopy(original), "b" * 64)

    def test_disposition_enforces_gate_binding_on_code_and_artifact_hash(self):
        block, md = sample_drawing_doc("DRW-0047", 1, "T01", "C-01", "{python} -m codist.prd check prd/PRD-0001.md")
        self.write("drawings/DRW-0047.md", md)
        real_hash = drawing_schema.drawing_hash(block)
        art = {"kind": "drawing", "id": "DRW-0047", "rev": 1, "hash": real_hash}
        row = {"artifact": art, "code": "E_RUN_DEBT_EXPIRED", "status": "placeholder", "due": "2026-12-01"}
        key = ORDINARY["review"][0]
        evidence = self.write("proof/gate-v2-binding.json", {"note": "valid-evidence"})
        record = {"schema": "codist/debt-disposition@1", "kind": "adjudicated", "debt": key,
                  "debt_sha256": digest(row), "event_seq": 99, "evidence": evidence}
        base_event = {"seq": 99, "type": "finding.adjudicated", "actor": {"role": "reviewer", "id": "rev-1"},
                      "object": {"kind": "drawing", "id": "DRW-0047", "rev": 1}, "at": STAMP,
                      "payload": {"schema": "finding.adjudicated@2", "source": "gate", "ruling": "gate_wrong",
                                  "reason": "门禁误报", "code": "E_RUN_DEBT_EXPIRED", "artifact": dict(art)}}
        # 只改门禁码，再只改制品哈希：均须在 _disposition 入口抛该绑定不符
        wrong_code = deepcopy(base_event)
        wrong_code["payload"]["code"] = "E_TEACHING_MISSING"
        wrong_hash = deepcopy(base_event)
        wrong_hash["payload"]["artifact"]["hash"] = "b" * 64
        for label, ev in (("wrong_code", wrong_code), ("wrong_hash", wrong_hash)):
            with self.subTest(case=label), self.assertRaisesRegex(ValueError, "REQ-188 裁决与原债的制品/版本/哈希或门禁码不符"):
                debt._disposition(self.root, record, row, "review", {99: ev}, False, set(), CHECK_AT)
        with self.assertRaisesRegex(ValueError, "账本凭证复用"):
            debt._disposition(self.root, record, row, "review", {99: base_event}, False, {99}, CHECK_AT)

    def test_main_exit_code_mapping(self):
        green_report = {"milestone": "M10A", "now": CLOSE.isoformat(), "prd_check_exit": 0, "tables": {},
                        "urgent": {}, "dispositions": {}, "findings": [], "ok": True}
        blocked_report = {**green_report, "findings": [{"code": "E_FIELD_MISSING", "subject": "x", "detail": "blocked"}], "ok": False}
        for expected_exit, payload in ((0, green_report), (2, blocked_report)):
            with self.subTest(expected_exit=expected_exit), patch.object(debt, "check", return_value=payload):
                with redirect_stdout(io.StringIO()) as out:
                    rc = debt.main(["--root", str(self.root), "--milestone", "M10A", "--now", CLOSE.isoformat()])
                self.assertEqual(rc, expected_exit)
                self.assertEqual(json.loads(out.getvalue()), payload)

    def test_legacy_adjudication_cannot_become_gate_adjudication(self):
        key, row, _ = self.ordinary("review")
        obj = {f: row["artifact"][f] for f in ("kind", "id", "rev")}
        event = self.event("finding.adjudicated", "reviewer", obj,
                           {"fid": "review-finding", "verdict": "dismissed", "reason": "真实读者可接受的 v1"})
        self.dispose(key, row, "adjudicated", self.write("proof/legacy.json", obj), event["seq"])
        self.assert_blocked(self.verify(), key, "旧版评审裁决不是 gate @2 裁决")

    def test_malformed_gate_adjudication_fails_real_reader(self):
        key, row, _ = self.ordinary("review")
        obj = {f: row["artifact"][f] for f in ("kind", "id", "rev")}
        seq = self.append_invalid("finding.adjudicated", "reviewer", obj, {
            "schema": "finding.adjudicated@2", "code": "E_ARCH_RATCHET_GROWTH", "source": "gate",
            "ruling": "gate_wrong", "reason": "缺必填键 artifact"})
        self.dispose(key, row, "adjudicated", self.write("proof/gate.json", obj), seq)
        report = self.verify()
        self.assert_blocked(report, "closure_debt", "缺必填键 ['artifact']")
        self.assertIn("E_LEDGER_SCHEMA", {f["code"] for f in report["findings"]})

    def test_verified_placeholder_is_not_independently_authorized_waiver(self):
        key, row, _ = self.ordinary("review")
        obj = {f: row["artifact"][f] for f in ("kind", "id", "rev")}
        event = self.event("review.waived", "supervisor", obj, {
            "object": {"kind": obj["kind"], "id": obj["id"], "revision": obj["rev"]},
            "reason": "合法占位，不是性质评审", "expires_at": "2027-01-01T00:00:00Z",
            "authorization": "operator@offline-grant:仅允许占位"})
        self.assertEqual(self.ledger.verified_events()[-1], event)
        self.dispose(key, row, "waived", self.write("proof/waiver.json", obj), event["seq"])
        self.assert_blocked(self.verify(), key, "缺核验过的性质评审决定和独立的操作员豁免授权")

    def test_unregistered_waiver_fails_real_reader(self):
        key, row, _ = self.ordinary("review")
        evidence = self.write("proof/waiver.json", row["artifact"])
        seq = self.append_invalid("evidence.unknown_waiver", "supervisor", row["artifact"], {
            "artifact": {**row["artifact"], "hash": evidence["sha256"]}, "finding_hash": digest(row),
            "conclusion": "discipline_only", "review_id": "RV-1", "decided_by": "operator", "capability_ref": "self-asserted"})
        self.dispose(key, row, "waived", evidence, seq)
        report = self.verify()
        self.assert_blocked(report, "closure_debt", "事件类型未登记：evidence.unknown_waiver")
        self.assertIn("E_SEGMENT_TAMPERED", {f["code"] for f in report["findings"]})

    def test_registered_malformed_waiver_fails_with_ledger_schema(self):
        key, row, _ = self.ordinary("review")
        evidence = self.write("proof/waiver-bad.json", row["artifact"])
        seq = self.append_invalid("evidence.waived", "supervisor", row["artifact"], {
            "artifact": {**row["artifact"], "hash": evidence["sha256"]}, "finding_hash": digest(row),
            "conclusion": "discipline_only", "review_id": "RV-1", "expires_at": "2027-01-01T00:00:00+08:00"})
        self.dispose(key, row, "waived", evidence, seq)
        report = self.verify()
        self.assert_blocked(report, "closure_debt", "E_PAYLOAD_SCHEMA")
        self.assertIn("E_LEDGER_SCHEMA", {f["code"] for f in report["findings"]})

    def test_missing_ledger_with_milestone_anchored_debt_is_rejected(self):
        self.repair_prd()
        self.dispose_all()
        self.assertEqual(self.verify()["dispositions"][ORDINARY["prd"][0]]["status"], "cleared")
        for p in (self.ledger.path, self.ledger.head_path): p.unlink()
        self.ledger.lock_path.unlink(missing_ok=True)
        self.ledger.path.parent.rmdir()
        result = self.verify()
        self.assert_blocked(result, "closure_debt", "账本或当前段不存在")
        self.assertIn("E_LEDGER_MISSING", {f["code"] for f in result["findings"]})

    def test_verified_ledger_without_required_baselines_is_rejected(self):
        raw, head = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        for missing, record in (("milestone.closed (M9)", self.record_arch), ("arch.registered (ARCH-0001)", self.record_close)):
            with self.subTest(missing=missing):
                self.ledger.path.write_bytes(b"")
                self.ledger.head_path.unlink()
                record()
                self.assert_blocked(self.verify(), "ledger", f"缺核验的历史基准事件 {missing}")
                self.ledger.path.write_bytes(raw)
                self.ledger.head_path.write_bytes(head)

    def test_frozen_git_object_is_read_instead_of_live_tables(self):
        key, original, _ = self.ordinary("layers")
        self.sources["layers"][0]["reason"] = "不同的现表内容"
        self.write_table("layers")
        self.assertEqual(debt._frozen(self.root)["layers"], [original])
        result = self.verify()
        self.assert_blocked(result, key, "缺逐笔处置")
        self.assertEqual(result["dispositions"][key]["debt_sha256"], digest(self.sources["layers"][0]))

    def test_missing_frozen_git_object_never_falls_back_to_live_tables(self):
        self.repair_prd()
        self.dispose_all()
        self.assertTrue(all((self.root / key.split("#")[0]).is_file() for key, _ in ORDINARY.values()))
        with patch.object(debt, "FROZEN_REV", "f" * 40):
            result = self.verify()
        self.assert_blocked(result, "arch/layers-allowlist.json", "读不到冻结原状")
        self.assertEqual(result["tables"], {})


class ProductionAnchorTest(unittest.TestCase):
    """不替换 FROZEN_REV 的独立生产锚用例 + Git replace 防篡改用例。"""

    def test_production_frozen_anchor_and_real_snapshot(self):
        self.assertEqual(debt.FROZEN_REV, "9564fd399e6f770b59c4161051bd6eb611811ca0")
        frozen = debt._frozen(REPO_ROOT)
        self.assertEqual(frozen["prd"]["prd"], {
            "id": "PRD-0001", "revision": 48,
            "hash": "7c555eacf96c7bb36dcf2fcce81f4fd011a0bb5a2e02b7cec97b344de7453452",
        })
        self.assertEqual(sum(1 for r in frozen["review"]["items"] if r.get("status") == "placeholder"), 46)

    def test_git_replace_cannot_tamper_frozen_snapshot(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        git = lambda *a: subprocess.run(["git", *a], cwd=root, check=True, capture_output=True, text=True, timeout=10).stdout.strip()
        git("init", "--quiet", "--template=")
        orig = {
            "layers": [{"from": "alpha", "to": "beta", "owner": "supervisor", "reason": "原始冻结内容", "due": "M9@2027-01-01"}],
            "clock": [], "ratchet": {}, "prd": {"schema": "codist/prd-contract-baseline@1", "items": []},
            "capability": {"schema": "codist/capability-baseline@1", "items": []},
            "review": {"schema": "codist/review-debt@1", "items": []}, "manual": [],
            "run_debt": {"schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-12-01", "items": []},
        }
        def commit(tables):
            for name, rel in debt.PATHS.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("" if name == "manual" else json.dumps(tables[name], ensure_ascii=False), encoding="utf-8")
            git("-c", "core.autocrlf=false", "add", "--", *debt.PATHS.values())
            return git("-c", "user.name=Fixture", "-c", "user.email=offline@example.invalid",
                       "commit-tree", git("write-tree"), "-m", "snap")
        orig_rev = commit(orig)
        fake = deepcopy(orig)
        fake["layers"][0]["reason"] = "被 git replace 篡改的内容"
        git("replace", orig_rev, commit(fake))
        self.assertIn("被 git replace 篡改的内容", git("show", f"{orig_rev}:arch/layers-allowlist.json"))
        with patch.object(debt, "FROZEN_REV", orig_rev):
            self.assertEqual(debt._frozen(root)["layers"][0]["reason"], "原始冻结内容")

    def test_staged_git_view_reads_frozen_anchor_and_rejects_writes(self):
        staged = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve() / "staged"
        staged.mkdir()
        view = closure._stage_git_view(REPO_ROOT, staged)
        self.assertIsNotNone(view)
        self.addCleanup(closure._unprotect_git_view, view)
        # Positive: frozen snapshot readable from staged without live working-tree tables
        self.assertFalse((staged / "arch/layers-allowlist.json").exists())
        frozen = debt._frozen(staged)
        self.assertEqual(frozen["prd"]["prd"]["revision"], 48)
        self.assertEqual(sum(1 for r in frozen["review"]["items"] if r.get("status") == "placeholder"), 46)
        # Negative: writes to refs/index/replace rejected, and missing frozen rev still fails closed
        for args in (
            ("update-ref", "refs/heads/forged", debt.FROZEN_REV),
            ("replace", debt.FROZEN_REV, debt.FROZEN_REV),
            ("add", "."),
        ):
            res = subprocess.run(["git", *args], cwd=staged, capture_output=True, check=False, timeout=10)
            self.assertNotEqual(res.returncode, 0, f"expected write rejection for {args}")
        with patch.object(debt, "FROZEN_REV", "f" * 40), self.assertRaises(debt.DebtError):
            debt._frozen(staged)

    def test_staged_git_view_validates_alternates_and_rejects_links(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        src = base / "repo"
        (src / ".git/objects/info").mkdir(parents=True)
        (src / ".git/HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        # 1) Valid single-hop shared-clone alternate directory is accepted
        pool = base / "shared-objects"
        pool.mkdir()
        (src / ".git/objects/info/alternates").write_bytes((pool.as_posix() + "\n").encode("utf-8"))
        staged_ok = base / "staged-ok"
        staged_ok.mkdir()
        view_ok = closure._stage_git_view(src, staged_ok)
        self.assertIsNotNone(view_ok)
        self.addCleanup(closure._unprotect_git_view, view_ok)
        # 2) Nonexistent or chained alternates target must be refused
        for bad_alt in ("/nonexistent/objects\n", f'"{pool.as_posix()}"\n'):
            (src / ".git/objects/info/alternates").write_bytes(bad_alt.encode("utf-8"))
            staged1 = base / f"staged-bad-{abs(hash(bad_alt))}"
            staged1.mkdir()
            self.assertIsNone(closure._stage_git_view(src, staged1))
            self.assertFalse((staged1 / ".git").exists())
        (pool / "info").mkdir()
        (pool / "info/alternates").write_text("/chained\n", encoding="utf-8")
        (src / ".git/objects/info/alternates").write_bytes((pool.as_posix() + "\n").encode("utf-8"))
        staged_chain = base / "staged-chain"
        staged_chain.mkdir()
        self.assertIsNone(closure._stage_git_view(src, staged_chain))
        self.assertFalse((staged_chain / ".git").exists())
        # 3) Junction/symlink for .git/objects must be refused
        ext = base / "external-objects"
        ext.mkdir()
        linked_src = base / "linked-repo"
        (linked_src / ".git").mkdir(parents=True)
        (linked_src / ".git/HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        if subprocess.run(["cmd", "/c", "mklink", "/J", str(linked_src / ".git/objects"), str(ext)], capture_output=True).returncode == 0:
            staged2 = base / "staged2"
            staged2.mkdir()
            self.assertIsNone(closure._stage_git_view(linked_src, staged2))
            self.assertFalse((staged2 / ".git").exists())
