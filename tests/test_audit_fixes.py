"""AC-132…AC-140 的验收方法：每条对应 PRD 里一条 case。

这些方法**故意是红的**：它们描述的是施工（DRW-0016）之后才应成立的行为。
每完成一条 REQ，对应方法由施工者写成真正的断言（构造夹具 → 跑命令 → 断言退出码与副作用），
独立评审逐条比对「方法体断言了什么」与 PRD 里该 case 的 criterion 是否同一件事。

红是诚实的：实现没到位就该红。不许用 ``skipTest`` 或空断言把它变成绿的
（REQ-108 的本意就是「不许把没做到的记成通过」）。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist.canonical import prd_hash
from codist.drawing import test_target_resolver
from codist.drawing_schema import drawing_hash
from codist.drawing_selfproof import check_deliverable_trace

from tests.drawing_support import strict_drawing, strict_prd_block

ROOT = Path(__file__).resolve().parents[1]
CASES_TIMEOUT = 120


def _pending(case: str, must_assert: str) -> None:
    """未实现：抛 NotImplementedError，消息里写清这条 case 必须断言什么。"""
    raise NotImplementedError(f"{case} 尚未实现，必须断言：{must_assert}")


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((ROOT / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(*argv: str) -> subprocess.CompletedProcess:
    """跑真实 CLI（子进程），cwd 固定在仓库根，PYTHONPATH 指向 src。"""
    return subprocess.run(
        [sys.executable, "-m", *argv], cwd=str(ROOT), env=_env(),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=CASES_TIMEOUT, check=False,
    )


def _detail(result: subprocess.CompletedProcess) -> str:
    return f"exit={result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _case(case_id: str, cmd: str = "{python} -m codist.ledger verify --full",
          expect_exit: int = 0) -> dict:
    return {"id": case_id, "cmd": cmd, "expect_exit": expect_exit}


def _prd_block(
    cases: list[dict],
    *,
    criterion: str = "c1 通过。",
    setup: list | None = None,
    acceptance: list[dict] | None = None,
) -> dict:
    """最小可过 ``--stage list`` 的 PRD 机器块：一条需求 + 一条 cases 验收。"""
    verify: dict = {"kind": "cases", "cases": cases}
    if setup is not None:
        verify["setup"] = setup
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": 1,
        "title": "cases 契约夹具",
        "goal": "验证 cases 契约与逐条执行",
        "requirements": [{
            "req_id": "REQ-01",
            "statement": "做一件事。",
            "origin": "user",
            "source_refs": ["codist/2026-11-08-ac-contract#02"],
            "acceptance": ["AC-01"],
        }],
        "acceptance": acceptance if acceptance is not None else [{
            "ac_id": "AC-01",
            "criterion": criterion,
            "verify": verify,
        }],
    }


def _write_prd(path: Path, block: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(
        f"# 夹具\n\n正文不是契约。\n\n```codist-prd\n{body}\n```\n",
        encoding="utf-8", newline="\n")
    return path


def _check_prd(path: Path) -> subprocess.CompletedProcess:
    return _run("codist.prd", "check", str(path), "--stage", "list")


class ReviewRecord(unittest.TestCase):
    """REQ-108 / AC-132：评审记录必须可核。"""

    def test_c1_complete_record_accepted(self) -> None:
        _pending("c1", "conclusion/reviewer/at/scope 四项齐全且 conclusion=pass 的记录可用于放行")

    def test_c2_stub_record_rejected(self) -> None:
        _pending("c2", "只写 conclusion=pass 的 4 字段 stub 被注册门拒绝（不得放行）")

    def test_c3_fail_conclusion_not_releasing(self) -> None:
        _pending("c3", "conclusion=fail 的记录不得作为放行依据，只能登记为债务")

    def test_c4_naive_timestamp_rejected(self) -> None:
        _pending("c4", "at 不带时区的记录被拒（没有时区就无法与注册时刻比较）")


class SignIdentity(unittest.TestCase):
    """REQ-109 / AC-133：签名身份必须绑定四角色。"""

    def test_c1_default_by_agent(self) -> None:
        _pending("c1", "没有显式授权时 confirmation.by 与账本 confirmed_by 都是 agent，不是 operator")

    def test_c2_no_impersonation(self) -> None:
        _pending("c2", "手写 by=operator 而没有授权来源时被拒，且留下越权痕迹")

    def test_c3_unauthorized_substitution_rejected(self) -> None:
        _pending("c3", "非本人、无授权的代签被拒")

    def test_c4_delegated_with_grant(self) -> None:
        _pending("c4", "操作员显式授权后：confirmed_by 记实际签署者，另记授权来源，两个事实都能从账本读出")

    def test_c5_readonly_verifiable(self) -> None:
        _pending("c5", "只读校验者不改任何文件即可复算摘要并核对签名与内容一致")


class WaiverGrant(unittest.TestCase):
    """REQ-110 / AC-134：豁免与授权入账。"""

    def test_c1_waiver_event(self) -> None:
        _pending("c1", "占位放行写出一条含对象/版本/理由/到期/来源的事件")

    def test_c2_grant_event(self) -> None:
        _pending("c2", "授权写出一条含对象/版本/理由/到期/授权来源的事件")

    def test_c3_ledger_distinguishes(self) -> None:
        _pending("c3", "账本能区分「评审过」与「豁免放行」（两者的 fold 结果不同）")


class Resign(unittest.TestCase):
    """REQ-111 / AC-135：升版后的重签。"""

    def test_c1_resign_updates_digest(self) -> None:
        _pending("c1", "prd confirm --resign 重算摘要并写入新签名，摘要与机器块内容一致")

    def test_c2_history_kept(self) -> None:
        _pending("c2", "旧签名不被覆盖，历史签名仍可读出")

    def test_c3_idempotent(self) -> None:
        _pending("c3", "同内容重复重签：文件字节不变且不新增事件")

    def test_c4_no_manual_edit(self) -> None:
        _pending("c4", "整个重签过程不需要人手改机器块（无需删 confirmation 段）")


class AcResolvability(unittest.TestCase):
    """REQ-112 / AC-136：AC 可解析门 fail-closed。"""

    def test_c1_declared_module_suffices(self) -> None:
        _pending("c1", "没有源码树，但图纸声明的模块与 path_prefix 足以判定可解析 → 放行")

    def test_c2_unresolvable_rejected(self) -> None:
        _pending("c2", "没有源码树且声明不到 → 拒（不得因为目录不存在就整段关闭）")


class EntryProducer(unittest.TestCase):
    """REQ-113 / AC-137：入口必须有生产者。"""

    def test_c1_declared_owner_ok(self) -> None:
        _pending("c1", "入口模块由本图 modules 声明且被 created/authority 覆盖 → 放行")

    def test_c2_covered_but_not_declared(self) -> None:
        _pending("c2", "有任务覆盖但没在 modules 里声明 → 拒")

    def test_c3_declared_but_not_covered(self) -> None:
        _pending("c3", "在 modules 里声明了但没有任何任务覆盖 → 拒")

    def test_c4_is_new_not_bypass(self) -> None:
        _pending("c4", "is_new 的新建文件仍要走属主判定，不能绕过")


class UpstreamPin(unittest.TestCase):
    """REQ-114 / AC-138：上游事实只认已注册版本。"""

    def test_c1_pinned_revision_accepted(self) -> None:
        _pending("c1", "下游引用的版本与账本里已注册的那一版一致 → 放行")

    def test_c2_draft_mismatch_rejected(self) -> None:
        _pending("c2", "Markdown 工作稿与已注册版本不一致 → 拒")

    def test_c3_historical_drawing_pin(self) -> None:
        _pending("c3", "按 REQ-37：历史图纸钉住旧版本仍可取 hash，不因 PRD 升版而失效")

    def test_c4_anchor_baseline_enforced(self) -> None:
        _pending("c4", "PRD 新版本注册：删锚点或把判定降级 → 拒；锚点单调基线生效")

    def test_c5_milestone_confirm_reads_pin(self) -> None:
        _pending("c5", "里程碑确认从账本读 pin；计划工作稿的 pin 与账本不一致 → 拒")

    def test_c6_three_way_pin_mismatch(self) -> None:
        _pending("c6", "PRD、ARCH、计划三方 pin 各自有登记但互不一致 → 拒")


def _findings(result: subprocess.CompletedProcess) -> list[dict]:
    """``codist.prd check`` 把 findings 打成 JSON 数组；解析失败直接判测试失败。"""
    return json.loads(result.stdout)


def _codes(result: subprocess.CompletedProcess) -> list[str]:
    return [item["code"] for item in _findings(result)]


def _messages(result: subprocess.CompletedProcess, code: str) -> list[str]:
    return [item["message"] for item in _findings(result) if item["code"] == code]


class CasesContract(unittest.TestCase):
    """REQ-115 / AC-139：AC 契约的 cases 表达（真实 ``codist.prd check`` 子进程）。"""

    def test_c1_valid_cases_accepted(self) -> None:
        block = _prd_block(
            [
                _case("c1", "{python} -m codist.ledger verify --full"),
                _case("c2", "{python} -m codist.ledger verify --schema"),
            ],
            criterion="正例 c1 必须通过；反例 c2 必须通过。",
            setup=["{python} -m codist.ledger rotate --force"],
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", block)
            before = path.read_bytes()
            result = _check_prd(path)
            self.assertEqual(result.returncode, 0, _detail(result))
            self.assertEqual(_findings(result), [], _detail(result))
            # 只读校验：文件不改、不落产物。
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(sorted(p.name for p in path.parent.parent.iterdir()),
                             ["prd"], "prd check 只读，不得写产物或账本")

    def test_c2_missing_case_id_rejected(self) -> None:
        block = _prd_block(
            [_case("c1"), _case("c2", "{python} -m codist.ledger verify --schema")],
            criterion="只点名 c1 通过。",
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", block)
            result = _check_prd(path)
            self.assertEqual(result.returncode, 2, _detail(result))
            unbound = _messages(result, "E_AC_CASE_UNBOUND")
            self.assertEqual(len(unbound), 1, _detail(result))
            self.assertIn("c2", unbound[0])
            self.assertNotIn("c1", unbound[0])

    def test_c3_duplicate_id_rejected(self) -> None:
        duplicate = _prd_block([_case("c1"), _case("c1")], criterion="c1 通过。")
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", duplicate)
            result = _check_prd(path)
            self.assertEqual(result.returncode, 2, _detail(result))
            self.assertIn("E_AC_UNVERIFIABLE", _codes(result))
            self.assertTrue(
                any("c1" in message and "重复" in message
                    for message in _messages(result, "E_AC_UNVERIFIABLE")),
                _detail(result),
            )
        malformed = _prd_block([_case("x1")], criterion="x1 通过。")
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", malformed)
            result = _check_prd(path)
            self.assertEqual(result.returncode, 2, _detail(result))
            paths = [item["path"] for item in _findings(result)
                     if item["code"] == "E_AC_UNVERIFIABLE"]
            self.assertIn("/acceptance/0/verify/cases/0/id", paths)

    def test_c4_nonportable_cmd_rejected(self) -> None:
        drive = _prd_block(
            [_case("c1", r"C:\Python312\python.exe -m codist.ledger verify --full")],
            criterion="c1 通过。",
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", drive)
            result = _check_prd(path)
            self.assertEqual(result.returncode, 2, _detail(result))
            self.assertIn("/acceptance/0/verify/cases/0/cmd",
                          [item["path"] for item in _findings(result)
                           if item["code"] == "E_CMD_NOT_PORTABLE"])
        bad_setup = _prd_block(
            [_case("c1")],
            criterion="c1 通过。",
            setup=["python -m codist.ledger verify --full"],
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", bad_setup)
            result = _check_prd(path)
            self.assertEqual(result.returncode, 2, _detail(result))
            self.assertIn("/acceptance/0/verify/setup/0",
                          [item["path"] for item in _findings(result)
                           if item["code"] == "E_CMD_NOT_PORTABLE"])

    def test_c5_setup_must_be_verify_level(self) -> None:
        accepted = _prd_block(
            [_case("c1")],
            criterion="c1 通过。",
            setup=["{python} -m codist.ledger verify --full"],
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", accepted)
            result = _check_prd(path)
            self.assertEqual(result.returncode, 0, _detail(result))
            self.assertEqual(_findings(result), [], _detail(result))
        nested = _case("c1")
        nested["setup"] = ["{python} -m codist.ledger verify --full"]
        rejected = _prd_block([nested], criterion="c1 通过。")
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_prd(Path(tmp) / "prd" / "PRD-0001.md", rejected)
            result = _check_prd(path)
            self.assertEqual(result.returncode, 2, _detail(result))
            paths = [item["path"] for item in _findings(result)
                     if item["code"] == "E_AC_UNVERIFIABLE"]
            self.assertIn("/acceptance/0/verify/cases/0/setup", paths)
            self.assertTrue(
                any("验收级" in message
                    for message in _messages(result, "E_AC_UNVERIFIABLE")),
                _detail(result),
            )


def _drawing_block(prd_block: dict, *, drawing_id: str = "DRW-9001") -> dict:
    """能过收口 L0 的最小图纸：一个任务整条认领 AC-01。"""
    pin = {"id": "PRD-0001", "rev": 1, "hash": prd_hash(prd_block)}
    return {
        "schema": "codist/drawing@5",
        "drawing_id": drawing_id,
        "revision": 1,
        "title": "cases 逐条执行夹具",
        "milestone": "M1",
        "prd": pin,
        "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        "entry": "T01",
        "tasks": [{
            "task_id": "T01",
            "title": "夹具任务",
            "kind": "build",
            "depends_on": [],
            "steps": [{"n": 1, "action": "夹具绿灯步骤",
                       "run": {"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0}}],
            "done_when": {"evidence": ["C-01"], "fail": ["命令退出 0 但没有断言"]},
            "traces": {"prd": copy_pin(pin), "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "declarations": {},
        }],
        "forbidden": [],
    }


def copy_pin(pin: dict) -> dict:
    return {"id": pin["id"], "rev": pin["rev"], "hash": pin["hash"]}


def _write_drawing(root: Path, block: dict) -> None:
    path = root / "drawings" / f"{block['drawing_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(
        f"# 夹具\n\n正文不是契约。\n\n```codist-drawing\n{body}\n```\n",
        encoding="utf-8", newline="\n")
    _write_json(root / "drawings" / "REGISTRY.json", {
        "schema": "codist/drawing-registry@1",
        "entries": [{
            "at": "2026-11-08T00:00:00.000Z",
            "drawing_id": block["drawing_id"],
            "revision": block["revision"],
            "drawing_hash": drawing_hash(block),
        }],
    })


def _closure_root(
    parent: str | Path,
    cases: list[dict],
    *,
    setup: list | None = None,
    criterion: str | None = None,
) -> Path:
    """最小收口根：plan + PRD（cases 验收）+ 已注册图纸；无账本、无源码树。"""
    root = Path(parent) / "repo"
    ids = "、".join(case["id"] for case in cases)
    block = _prd_block(cases, criterion=criterion or f"{ids} 逐条通过。", setup=setup)
    _write_prd(root / "prd" / "PRD-0001.md", block)
    _write_json(root / "docs" / "plan.milestones.json", {
        "schema": "codist/plan-milestones@1",
        "milestones": [{"id": "M1"}],
        "requirement_milestone": {"REQ-01": "M1"},
    })
    _write_drawing(root, _drawing_block(block))
    return root


class CasesExecution(unittest.TestCase):
    """REQ-116 / AC-140：收口与出图按 case 逐条执行（真实 ``codist.closure`` 子进程）。"""

    def _check(self, root: Path) -> subprocess.CompletedProcess:
        return _run("codist.closure", "check", "--milestone", "M1",
                    "--root", str(root), "--json")

    def _data(self, result: subprocess.CompletedProcess) -> dict:
        self.assertTrue(result.stdout.strip(), _detail(result))
        return json.loads(result.stdout)

    def _cases(self, data: dict) -> list[dict]:
        return [entry for entry in data["evidence"] if entry.get("kind") == "case"]

    def test_c1_all_cases_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _closure_root(tmp, [
                _case("c1", "{python} -c open('run.log','a').write('c1')"),
                _case("c2", "{python} -c open('run.log','a').write('c2')"),
            ])
            result = self._check(root)
            self.assertEqual(result.returncode, 0, _detail(result))
            data = self._data(result)
            self.assertEqual(data["gaps"], [], _detail(result))
            cases = self._cases(data)
            self.assertEqual([entry["id"] for entry in cases], ["AC-01/c1", "AC-01/c2"])
            for entry in cases:
                self.assertEqual(entry["expect_exit"], 0, entry)
                self.assertEqual(entry["actual_exit"], 0, entry)
                self.assertTrue(entry["ok"], entry)
            self.assertEqual((root / "run.log").read_text(encoding="utf-8"), "c1c2")

    def test_c2_unexecuted_case_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _closure_root(tmp, [
                _case("c1", "{python} -c open('run.log','a').write('c1')"),
                # 自指命令：收口不执行它（这条 case 因此没有结果）；真跑会写一条账本事件。
                _case("c2", "{python} -m codist.closure confirm --milestone M1"),
            ])
            result = self._check(root)
            self.assertEqual(result.returncode, 2, _detail(result))
            data = self._data(result)
            subjects = [gap["subject"] for gap in data["gaps"]]
            self.assertIn("AC-01/c2", subjects, _detail(result))
            gap = next(item for item in data["gaps"] if item["subject"] == "AC-01/c2")
            self.assertIn("c2", gap["detail"])
            self.assertIn("未执行", gap["detail"])
            cases = {entry["id"]: entry for entry in self._cases(data)}
            self.assertTrue(cases["AC-01/c1"]["ok"], cases["AC-01/c1"])
            self.assertFalse(cases["AC-01/c2"]["executed"], cases["AC-01/c2"])
            self.assertIsNone(cases["AC-01/c2"]["actual_exit"])
            # 副作用证明：这条 case 若被执行，会追加一条 milestone.closed。
            self.assertFalse((root / "ledger").exists(), "未执行的 case 不得留下账本")

    def test_c3_mismatched_exit_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _closure_root(tmp, [
                _case("c1", "{python} -c open('run.log','a').write('c1')"),
                _case("c2", "{python} -c exit(3)", 0),
            ])
            result = self._check(root)
            self.assertEqual(result.returncode, 2, _detail(result))
            data = self._data(result)
            gap = next((item for item in data["gaps"] if item["subject"] == "AC-01/c2"), None)
            self.assertIsNotNone(gap, _detail(result))
            self.assertIn("c2", gap["detail"])
            self.assertIn("3", gap["detail"])
            self.assertIn("0", gap["detail"])
            cases = {entry["id"]: entry for entry in self._cases(data)}
            self.assertTrue(cases["AC-01/c1"]["ok"], cases["AC-01/c1"])
            self.assertEqual(cases["AC-01/c2"]["actual_exit"], 3, cases["AC-01/c2"])
            self.assertFalse(cases["AC-01/c2"]["ok"], cases["AC-01/c2"])
            self.assertEqual((root / "run.log").read_text(encoding="utf-8"), "c1")

    def test_c4_receipt_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # 声明顺序 c2 → c1（不是字典序）：收据必须按声明顺序，而不是排序结果。
            root = _closure_root(tmp, [
                _case("c2", "{python} -c open('run.log','a').write('c2')"),
                _case("c1", "{python} -c open('run.log','a').write('c1')"),
            ])
            first = self._check(root)
            second = self._check(root)
            self.assertEqual(first.returncode, 0, _detail(first))
            self.assertEqual(second.returncode, 0, _detail(second))
            self.assertEqual(first.stdout, second.stdout, "两次收口收据必须逐字相同")
            data = self._data(first)
            self.assertEqual([entry["id"] for entry in self._cases(data)],
                             ["AC-01/c2", "AC-01/c1"])
            self.assertEqual(data["digest"], self._data(second)["digest"])

    def test_c5_setup_failure_blocks_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _closure_root(
                tmp,
                [_case("c1", "{python} -c open('run.log','a').write('c1')")],
                setup=["{python} -c exit(1)"],
            )
            result = self._check(root)
            self.assertEqual(result.returncode, 2, _detail(result))
            data = self._data(result)
            subjects = [gap["subject"] for gap in data["gaps"]]
            self.assertIn("AC-01/setup#1", subjects, _detail(result))
            evidence = data["evidence"]
            setup_entries = [entry for entry in evidence if entry.get("kind") == "setup"]
            self.assertEqual([entry["id"] for entry in setup_entries], ["AC-01/setup#1"])
            self.assertEqual(setup_entries[0]["actual_exit"], 1)
            self.assertFalse(setup_entries[0]["ok"])
            cases = self._cases(data)
            self.assertEqual([entry["id"] for entry in cases], ["AC-01/c1"])
            self.assertFalse(cases[0]["executed"], cases[0])
            # setup 失败后一条 case 都不跑：标记为副作用的用例文件不得出现。
            self.assertFalse((root / "run.log").exists(), "setup 失败仍执行了 case")

    def test_c6_setup_result_in_receipt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _closure_root(
                tmp,
                [_case("c1", "{python} -c open('run.log','a').write('c1')")],
                setup=[
                    "{python} -c open('setup.log','a').write('s1')",
                    "{python} -c open('setup.log','a').write('s2')",
                ],
            )
            result = self._check(root)
            self.assertEqual(result.returncode, 0, _detail(result))
            data = self._data(result)
            setup_entries = [entry for entry in data["evidence"]
                             if entry.get("kind") == "setup"]
            self.assertEqual([entry["id"] for entry in setup_entries],
                             ["AC-01/setup#1", "AC-01/setup#2"])
            self.assertEqual([entry["actual_exit"] for entry in setup_entries], [0, 0])
            self.assertEqual([entry["expect_exit"] for entry in setup_entries], [0, 0])
            self.assertTrue(all(entry["ok"] for entry in setup_entries), setup_entries)
            self.assertEqual((root / "setup.log").read_text(encoding="utf-8"), "s1s2")

    def test_c7_partial_case_coverage_rejected(self) -> None:
        prd = strict_prd_block()
        coverage_cases = [
            _case("c1", "{python} -m unittest "
                        "tests.test_audit_fixes.CasesContract.test_c1_valid_cases_accepted"),
            _case("c2", "{python} -m unittest "
                        "tests.test_audit_fixes.CasesContract.test_c2_missing_case_id_rejected"),
            _case("c3", "{python} -m unittest "
                        "tests.test_audit_fixes.CasesContract.test_c3_duplicate_id_rejected"),
        ]
        for acceptance in prd["acceptance"]:
            if acceptance["ac_id"] == "AC-01":
                acceptance["criterion"] = "c1、c2、c3 三条都要跑。"
                acceptance["verify"] = {"kind": "cases", "cases": coverage_cases}
        block = strict_drawing(prd)
        # 步骤只执行 c1；c2/c3 没有执行入口。
        block["tasks"][0]["steps"][0]["run"]["cmd"] = coverage_cases[0]["cmd"]
        findings: list[dict] = []
        check_deliverable_trace(
            block, prd, findings, resolve_target=test_target_resolver(ROOT))
        missing = [item for item in findings if item["code"] == "E_AC_NOT_EXECUTED"]
        self.assertEqual(len(missing), 2, findings)
        joined = "\n".join(item["message"] for item in missing)
        self.assertIn("c2", joined)
        self.assertIn("c3", joined)
        self.assertNotIn("case c1", joined)
        self.assertEqual(
            sorted(item["path"] for item in missing),
            ["/tasks/0/traces/ac_refs/0", "/tasks/0/traces/ac_refs/0"],
        )
        # 反向对照：步骤改成父目标（真会跑到三条 method）时不再报缺覆盖。
        block["tasks"][0]["steps"][0]["run"]["cmd"] = (
            "{python} -m unittest tests.test_audit_fixes.CasesContract")
        full: list[dict] = []
        check_deliverable_trace(
            block, prd, full, resolve_target=test_target_resolver(ROOT))
        self.assertEqual(
            [item for item in full if item["code"] == "E_AC_NOT_EXECUTED"], [], full)

    def test_c8_setup_once_before_cases(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _closure_root(
                tmp,
                [
                    _case("c1", "{python} -c open('order.log','a').write('c1')"),
                    _case("c2", "{python} -c open('order.log','a').write('c2')"),
                ],
                setup=["{python} -c open('order.log','a').write('setup')"],
            )
            result = self._check(root)
            self.assertEqual(result.returncode, 0, _detail(result))
            data = self._data(result)
            self.assertEqual(
                [entry["id"] for entry in data["evidence"]
                 if entry.get("kind") in ("setup", "case")],
                ["AC-01/setup#1", "AC-01/c1", "AC-01/c2"],
            )
            self.assertEqual(
                sum(1 for entry in data["evidence"] if entry.get("kind") == "setup"), 1)
            # setup 只跑一次且在所有 case 之前：日志必须恰好是 setup→c1→c2。
            self.assertEqual(
                (root / "order.log").read_text(encoding="utf-8"), "setupc1c2")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
