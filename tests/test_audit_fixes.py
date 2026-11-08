"""AC-132…AC-140 的验收方法：每条对应 PRD 里一条 case。

这些方法**故意是红的**：它们描述的是施工（DRW-0016）之后才应成立的行为。
每完成一条 REQ，对应方法由施工者写成真正的断言（构造夹具 → 跑命令 → 断言退出码与副作用），
独立评审逐条比对「方法体断言了什么」与 PRD 里该 case 的 criterion 是否同一件事。

红是诚实的：实现没到位就该红。不许用 ``skipTest`` 或空断言把它变成绿的
（REQ-108 的本意就是「不许把没做到的记成通过」）。
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import (
    drawing, ownership, prd, prd_consistency, prd_schema, review_debt, review_placeholder,
)
from codist.arch_schema import content_digest
from codist.canonical import prd_hash
from codist.drawing import test_target_resolver
from codist.drawing_schema import drawing_hash
from codist.drawing_selfproof import check_deliverable_trace, check_entry_producers
from codist.ledger_core import LedgerError, PayloadSchemaError, validate_payload
from codist.ledger_store import Ledger
from codist.scope_drift import ChangedLine, FileDiff

from tests.drawing_support import minimal_drawing, strict_drawing, strict_prd_block
from tests.support import sample_block, sample_markdown
from tests.test_arch_register import SAMPLE as ARCH_SAMPLE
from tests.test_arch_register import arch_events, write_arch, write_prd_registry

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


TZ_AT = "2026-11-08T19:00:00+08:00"
NAIVE_AT = "2026-11-08T19:00:00"
#: REQ-109 的显式授权来源（沿用 ``operator@<时点或决定号>:<理由>`` 形式）。
AUTHORIZATION = "operator@2026-11-08T19:05:00+08:00:操作员授权 agent 代签本轮 PRD（夹具）"
REVIEWER = {"id": "codex-independent-r8", "role": "independent-reviewer",
            "independence_declared": True}


def _review_record(
    kind: str,
    artifact_id: str,
    revision: int,
    digest: str,
    **overrides: object,
) -> dict:
    """一份四项齐全的评审记录；``overrides`` 用来构造各类反例。"""
    record: dict = {
        "schema": "codist/prd-review@1",
        "artifact": {"kind": kind, "id": artifact_id, "rev": revision, "hash": digest},
        "conclusion": "pass",
        "reviewer": dict(REVIEWER),
        "at": TZ_AT,
        "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
    }
    record.update(overrides)
    return record


def _snapshot(root: Path) -> dict[str, bytes]:
    """整棵根的逐文件字节快照：只读校验者的「不改任何文件」断言面。"""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


class ReviewRecord(unittest.TestCase):
    """REQ-108 / AC-132：评审记录必须可核（真实 ``codist.arch register`` 注册门）。"""

    DIGEST = content_digest(ARCH_SAMPLE)

    def _gate(self, record: dict | None) -> tuple[subprocess.CompletedProcess, list[dict]]:
        """临时根：ARCH 夹具 + 评审记录；跑真实注册门，返回 (结果, arch.registered 事件)。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            write_prd_registry(root)
            path = write_arch(root, ARCH_SAMPLE)
            if record is not None:
                target = review_placeholder.review_path(root, "ARCH-0001", 1)
                target.parent.mkdir(parents=True, exist_ok=True)
                _write_json(target, record)
            result = _run("codist.arch", "register", str(path), "--root", str(root))
            return result, arch_events(root)

    def test_c1_complete_record_accepted(self) -> None:
        record = _review_record("arch", "ARCH-0001", 1, self.DIGEST)
        self.assertEqual(review_placeholder.validate_review_record(record), [],
                         "四项齐全且 conclusion=pass 的记录必须判可核")
        result, events = self._gate(record)
        self.assertEqual(result.returncode, 0, _detail(result))
        self.assertEqual([event["type"] for event in events], ["arch.registered"])
        self.assertEqual(events[0]["payload"]["arch_id"], "ARCH-0001")

    def test_c2_stub_record_rejected(self) -> None:
        # A1 的复现形态：把整份评审换成一行只写结论的 stub（四项缺三项）。
        stub = {
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 1,
                         "hash": self.DIGEST},
            "conclusion": "pass",
        }
        result, events = self._gate(stub)
        self.assertEqual(result.returncode, 2, _detail(result))
        self.assertIn("E_REVIEW_RECORD_INCOMPLETE", result.stdout, _detail(result))
        self.assertEqual(events, [], "stub 被拒时不得落 arch.registered")

    def test_c3_fail_conclusion_not_releasing(self) -> None:
        result, events = self._gate(
            _review_record("arch", "ARCH-0001", 1, self.DIGEST, conclusion="fail"))
        self.assertEqual(result.returncode, 2, _detail(result))
        self.assertIn("E_REVIEW_NOT_PASSING", result.stdout, _detail(result))
        self.assertEqual(events, [], "结论不是 pass 时不得放行注册")
        # 「只能登记为债务」：债务条目形状合法且结论可读（复核归 review_debt）。
        row = review_placeholder.debt_row(
            "arch", "ARCH-0001", 1, self.DIGEST,
            conclusion="fail", reviewer=REVIEWER["id"], at=TZ_AT,
            owner="supervisor", due="2026-12-31", target_milestone="M6",
        )
        self.assertEqual(set(row), set(review_debt.ITEM_KEYS))
        self.assertIn(row["status"], review_debt.STATUSES)
        self.assertIn("fail", row["reason"])

    def test_c4_naive_timestamp_rejected(self) -> None:
        result, events = self._gate(
            _review_record("arch", "ARCH-0001", 1, self.DIGEST, at=NAIVE_AT))
        self.assertEqual(result.returncode, 2, _detail(result))
        self.assertIn("E_REVIEW_TIMESTAMP", result.stdout, _detail(result))
        self.assertEqual(events, [], "时点判不了时不得放行注册")


class SignIdentity(unittest.TestCase):
    """REQ-109 / AC-133：签名身份必须绑定四角色（真实 CLI + 账本副作用）。"""

    def _prd_root(self, confirmation: dict | None) -> tuple[str, Path, Path, dict]:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "repo"
        root.mkdir()
        block = sample_block()
        block.pop("confirmation", None)
        if confirmation is not None:
            block["confirmation"] = dict(confirmation)
        path = root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True)
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        return tmp.name, root, path, block

    def _register(self, root: Path, path: Path) -> subprocess.CompletedProcess:
        return _run("codist.prd", "register", str(path), "--root", str(root))

    def _events(self, root: Path, event_type: str) -> list[dict]:
        try:
            events = Ledger(root).verified_events()
        except LedgerError:
            return []  # 被拒的写入只留下锁/空目录：没有账本就等于没有事件
        return [event for event in events if event["type"] == event_type]

    def _denials(self, root: Path) -> list[dict]:
        return self._events(root, "capability.denied")

    def test_c1_default_by_agent(self) -> None:
        _, root, path, _ = self._prd_root(None)
        confirm = _run("codist.prd", "confirm", str(path), "--at", TZ_AT,
                       "--root", str(root))
        self.assertEqual(confirm.returncode, 0, _detail(confirm))
        block, findings = prd.parse_document(path.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.assertEqual(block["confirmation"]["by"], "agent",
                         "confirm 默认签署者必须是 agent，不是 operator")
        registered = self._register(root, path)
        self.assertEqual(registered.returncode, 0, _detail(registered))
        payloads = [event["payload"] for event in self._events(root, "prd.registered")]
        self.assertEqual(len(payloads), 1)
        payload = payloads[0]
        # 同一事实里两个不同字段：谁签的 vs 哪个工具写的。
        self.assertEqual(payload["confirmed_by"], "agent")
        self.assertEqual(payload["validator"], "codist.prd")
        self.assertNotEqual(payload["confirmed_by"], payload["validator"])
        self.assertEqual(payload["confirmed_by"], block["confirmation"]["by"])
        # 账本入口自己也拒“混用/缺失”：两个字段是两件事实，缺一或顶替都不进链。
        validate_payload("prd.registered", payload)
        mixed = dict(payload, validator=payload["confirmed_by"])
        with self.assertRaises(PayloadSchemaError, msg="validator 顶替 confirmed_by 必须拒"):
            validate_payload("prd.registered", mixed)
        missing = {key: value for key, value in payload.items() if key != "validator"}
        with self.assertRaises(PayloadSchemaError, msg="新格式事件缺 validator 必须拒"):
            validate_payload("prd.registered", missing)

    def test_c2_no_impersonation(self) -> None:
        # 手写 operator、没有授权来源：check 拒（真实非零退出码）。
        _, root, path, block = self._prd_root(None)
        block["confirmation"] = {
            "by": "operator", "at": TZ_AT,
            "digest": prd_schema.confirmation_hash(block),
        }
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        check = _run("codist.prd", "check", str(path), "--stage", "list",
                     "--root", str(root))
        self.assertEqual(check.returncode, 2, _detail(check))
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(check), _detail(check))
        # 注册路径同样不得把 operator 记进账本（任何路径都不许代填 operator）。
        register = self._register(root, path)
        self.assertEqual(register.returncode, 2, _detail(register))
        self.assertEqual(self._events(root, "prd.registered"), [],
                         "无授权来源的 operator 签名不得进账本")
        # 仓库里的静态反例（C-03 的入口命令）同样必须退 2。
        fixture = _run("codist.prd", "check",
                       "tests/fixtures/audit/identity/PRD-0001.md", "--stage", "list")
        self.assertEqual(fixture.returncode, 2, _detail(fixture))
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(fixture), _detail(fixture))
        # 试图用工具代填 operator：拒，并留下越权痕迹。
        attempt = _run("codist.prd", "confirm", str(path), "--by", "operator",
                       "--at", TZ_AT, "--root", str(root))
        self.assertEqual(attempt.returncode, 2, _detail(attempt))
        denied = self._denials(root)
        self.assertEqual(len(denied), 1, "越权代签被拒必须留痕")
        self.assertEqual(denied[0]["payload"]["attempted_type"], "prd.confirm")
        self.assertEqual(denied[0]["payload"]["actor_role"], "operator")
        self.assertIn("授权", denied[0]["payload"]["reason"])

    def test_c3_unauthorized_substitution_rejected(self) -> None:
        _, root, path, _ = self._prd_root(None)
        before = path.read_bytes()
        # supervisor 不是本人、也没有操作员授权：不得代签 PRD。
        attempt = _run("codist.prd", "confirm", str(path), "--by", "supervisor",
                       "--at", TZ_AT, "--root", str(root))
        self.assertEqual(attempt.returncode, 2, _detail(attempt))
        self.assertEqual(path.read_bytes(), before, "被拒的签署不得写盘")
        denied = self._denials(root)
        self.assertEqual(len(denied), 1, "越权代签被拒必须留痕")
        self.assertEqual(denied[0]["payload"]["actor_id"], "supervisor")
        self.assertEqual(denied[0]["payload"]["attempted_type"], "prd.confirm")
        # 授权后的正当代签对照夹具可以过自检（同样的事件里三个事实分开写）。
        delegated = _run("codist.prd", "check",
                         "tests/fixtures/audit/identity/delegated/PRD-0001.md",
                         "--stage", "list")
        self.assertEqual(delegated.returncode, 0, _detail(delegated))

    def test_c4_delegated_with_grant(self) -> None:
        _, root, path, _ = self._prd_root(None)
        confirm = _run("codist.prd", "confirm", str(path), "--by", "agent",
                       "--authorized-by", AUTHORIZATION, "--at", TZ_AT,
                       "--root", str(root))
        self.assertEqual(confirm.returncode, 0, _detail(confirm))
        block, findings = prd.parse_document(path.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.assertEqual(block["confirmation"]["by"], "agent")
        self.assertEqual(block["confirmation"]["authorization"], AUTHORIZATION)
        registered = self._register(root, path)
        self.assertEqual(registered.returncode, 0, _detail(registered))
        payload = self._events(root, "prd.registered")[0]["payload"]
        # 三个事实分别可读：实际签署者 / 授权来源 / 执行写入的工具。
        self.assertEqual(payload["confirmed_by"], "agent")
        self.assertEqual(payload["authorization"], AUTHORIZATION)
        self.assertEqual(payload["validator"], "codist.prd")

    def test_c5_readonly_verifiable(self) -> None:
        _, root, path, _ = self._prd_root(None)
        self.assertEqual(
            _run("codist.prd", "confirm", str(path), "--at", TZ_AT,
                 "--root", str(root)).returncode, 0)
        self.assertEqual(self._register(root, path).returncode, 0)
        before = _snapshot(root)
        events_before = Ledger(root).verified_events()
        check = _run("codist.prd", "check", str(path), "--root", str(root))
        self.assertEqual(check.returncode, 0, _detail(check))
        self.assertEqual(_snapshot(root), before, "只读校验不得改任何文件")
        self.assertEqual(len(Ledger(root).verified_events()), len(events_before),
                         "只读校验不得追加账本事件")
        # 复算摘要 + 核对签名与内容一致：只用文件与账本，不改任何东西。
        block, findings = prd.parse_document(path.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        digest = prd_schema.confirmation_hash(block)
        self.assertEqual(digest, block["confirmation"]["digest"])
        payload = [event["payload"] for event in events_before
                   if event["type"] == "prd.registered"][0]
        self.assertEqual(payload["digest"], digest)
        self.assertEqual(payload["prd_hash"], prd_hash(block))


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
    """REQ-112 / AC-136：AC 可解析门 fail-closed（两个方向都要有证据）。"""

    def _prd_block(self, cmd: str) -> dict:
        return {
            "schema": "codist/prd@2",
            "prd_id": "PRD-0001",
            "revision": 1,
            "title": "冷启动夹具",
            "goal": "声明足以判定即可解析",
            "requirements": [{
                "req_id": "REQ-01",
                "statement": "声明即判据。",
                "origin": "user",
                "source_refs": ["codist/2026-11-08-audit-gaps#06"],
                "acceptance": ["AC-01"],
            }],
            "acceptance": [{
                "ac_id": "AC-01",
                "criterion": "冷启动根上的命令必须可解析。",
                "verify": {"kind": "command", "cmd": cmd, "expect_exit": 0},
            }],
        }

    def test_c1_declared_module_suffices(self) -> None:
        cmd = "{python} -m codist.demo run"
        prd_block = self._prd_block(cmd)
        block = minimal_drawing(prd_block, schema="codist/drawing@1")
        self.assertIn("src/codist/demo",
                      [module["path_prefix"] for module in block["architecture"]["modules"]])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse((root / "src").exists(), "c1 的前提：根上没有源码树")
            findings = drawing.validate_machine(
                block, stage="list", prd_block=prd_block, root=root, strict=True)
            unreachable = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
            self.assertEqual(unreachable, [],
                             f"声明了 src/codist/demo 就必须放行；实际：{findings}")
            # 反向对照：同一个没有 src/ 的根，把声明换成别的模块 → 必须报且点名 AC-01。
            stripped = copy.deepcopy(block)
            stripped["architecture"]["modules"] = [{
                "id": "other", "layer": "io", "path_prefix": "src/other/module.py",
                "responsibility": "对照", "change_reason": "对照"}]
            other = drawing.validate_machine(
                stripped, stage="list", prd_block=prd_block, root=root, strict=True)
            hits = [item for item in other if item["code"] == "E_AC_UNREACHABLE"]
            self.assertEqual(len(hits), 1, other)
            self.assertIn("AC-01", hits[0]["message"])
            self.assertEqual(hits[0]["path"], "/acceptance/0/verify/cmd")

    def test_c2_unresolvable_rejected(self) -> None:
        fixture = ROOT / "tests" / "fixtures" / "audit" / "no-src"
        relative = fixture.relative_to(ROOT).as_posix()
        self.assertTrue((fixture / "DRW-0001.md").is_file())
        self.assertFalse((fixture / "src").exists(), "c2 的前提：夹具根没有源码树")
        result = _run("codist.drawing", "check", f"{relative}/DRW-0001.md",
                      "--stage", "list", "--root", relative, "--json")
        self.assertEqual(result.returncode, 2, _detail(result))
        findings = _findings(result)
        hits = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertEqual(len(hits), 1, _detail(result))
        self.assertIn("AC-01", hits[0]["message"])
        self.assertEqual(hits[0]["path"], "/acceptance/0/verify/cmd")
        # 判据是“声明到没有”，不是“目录在不在”：同一份 AC，补一条模块声明就不报了。
        prd_block, parse = prd.parse_document(
            (fixture / "prd" / "PRD-9001.md").read_text(encoding="utf-8"))
        self.assertEqual(parse, [])
        self.assertEqual(len(prd_consistency.unreachable_acs(prd_block, ROOT)), 1)
        self.assertEqual(prd_consistency.unreachable_acs(
            prd_block, ROOT, declared=["src/codist/no_src_fixture_missing.py"]), [])


class EntryProducer(unittest.TestCase):
    """REQ-113 / AC-137：入口必须有生产者（两个反向各一条 + is_new 不豁免）。"""

    FIXTURE = "tests/fixtures/audit/ghost-entry"

    def _check(self, name: str) -> subprocess.CompletedProcess:
        return _run("codist.drawing", "check", f"{self.FIXTURE}/{name}",
                    "--stage", "list", "--root", self.FIXTURE, "--json")

    def _block(self, name: str) -> dict:
        block, findings = drawing.read_document(ROOT / self.FIXTURE / name)
        self.assertEqual(findings, [])
        return block

    def _producer_hits(self, block: dict) -> list[dict]:
        findings: list[dict] = []
        check_entry_producers(block, findings)
        return [item for item in findings if item["code"] == "E_ARTIFACT_UNPRODUCED"]

    def _authority(self, block: dict) -> list[str]:
        return [symbol for task in block["tasks"]
                for symbol in task["declarations"].get("authority_of") or []]

    def test_c1_declared_owner_ok(self) -> None:
        # 正例：真实图纸的 7 条创建形式入口都“本图声明 + 有任务覆盖”，从出图口退 0。
        result = _run("codist.drawing", "check", "drawings/DRW-0016.md",
                      "--stage", "list", "--json")
        self.assertEqual(result.returncode, 0, _detail(result))
        self.assertEqual(
            [item for item in _findings(result) if item["code"] == "E_ARTIFACT_UNPRODUCED"], [])
        block, parse = drawing.read_document(ROOT / "drawings" / "DRW-0016.md")
        self.assertEqual(parse, [])
        self.assertEqual(self._producer_hits(block), [])
        # 去掉一条真实的覆盖（T03 的 ledger_core#validate_payload）：EP-05 必须被点名。
        # 这条变异证明 c1 不是空断言，也不是“只要 invoke 找得到自己就放行”。
        mutated = copy.deepcopy(block)
        for task in mutated["tasks"]:
            if task.get("task_id") == "T03":
                task["declarations"]["authority_of"].remove("ledger_core#validate_payload")
        hits = self._producer_hits(mutated)
        self.assertEqual(len(hits), 1, hits)
        self.assertIn("EP-05", hits[0]["message"])
        self.assertIn("declarations.created / authority_of", hits[0]["message"])

    def test_c2_covered_but_not_declared(self) -> None:
        block = self._block("DRW-0001.md")
        # 前提两条：有任务覆盖（authority_of），但 modules 里没有该模块。
        self.assertIn("ghost_entry#run", self._authority(block))
        self.assertEqual(
            [module["path_prefix"] for module in block["architecture"]["modules"]
             if "ghost_entry" in module["path_prefix"]], [])
        result = self._check("DRW-0001.md")
        self.assertEqual(result.returncode, 2, _detail(result))
        hits = [item for item in _findings(result) if item["code"] == "E_ARTIFACT_UNPRODUCED"]
        self.assertEqual(len(hits), 1, _detail(result))
        self.assertEqual(hits[0]["path"], "/architecture/entrypoints/0/invoke")
        self.assertIn("EP-01", hits[0]["message"])
        self.assertIn("architecture.modules", hits[0]["message"])

    def test_c3_declared_but_not_covered(self) -> None:
        block = self._block("DRW-0002.md")
        # 前提两条：modules 声明了该模块，但没有任何任务覆盖它。
        self.assertIn("src/codist/ghost_entry.py",
                      [module["path_prefix"] for module in block["architecture"]["modules"]])
        self.assertNotIn("ghost_entry#run", self._authority(block))
        result = self._check("DRW-0002.md")
        self.assertEqual(result.returncode, 2, _detail(result))
        hits = [item for item in _findings(result) if item["code"] == "E_ARTIFACT_UNPRODUCED"]
        self.assertEqual(len(hits), 1, _detail(result))
        self.assertEqual(hits[0]["path"], "/architecture/entrypoints/0/invoke")
        self.assertIn("EP-01", hits[0]["message"])
        self.assertIn("声明不等于有人交付", hits[0]["message"])

    def test_c4_is_new_not_bypass(self) -> None:
        # 非属主任务写新建文件：is_new 不再整段放行，仍按模块派生判（属主拒）。
        block = {
            "drawing_id": "DRW-9010",
            "forbidden": [],
            "architecture": {"modules": [{
                "id": "alpha", "layer": "io", "path_prefix": "src/codist/alpha.py",
                "responsibility": "夹具", "change_reason": "夹具"}]},
            "tasks": [
                {"task_id": "T01", "declarations": {"authority_of": ["alpha#run"]}},
                {"task_id": "T02", "declarations": {}},
            ],
        }
        owner, other = block["tasks"]
        new_module = FileDiff("src/codist/alpha.py", (ChangedLine(1, "+", "x = 1"),),
                              is_new=True)
        refused = ownership.judge_file(new_module, "src/codist/alpha.py", block, other)
        self.assertIsNotNone(refused, "新建文件也不能落进别人模块")
        self.assertEqual(refused.code, "E_SCOPE_DRIFT")
        self.assertIn("属主是别的任务", refused.detail)
        # 允许的一半：同一个新文件由模块属主自己写 → 放行（不是一刀切）。
        self.assertIsNone(
            ownership.judge_file(new_module, "src/codist/alpha.py", block, owner))
        # 无主的新路径也拒：给 repo（仓库里没有它的属主）就是 E_OWNER_UNKNOWN。
        scratch = FileDiff("notes/scratch.txt", (ChangedLine(1, "+", "x"),), is_new=True)
        repo = ownership.RepoIndex(paths=frozenset({"src/codist/alpha.py"}))
        unowned = ownership.judge_file(scratch, "notes/scratch.txt", block, other, repo=repo)
        self.assertIsNotNone(unowned, "新建不等于免检")
        self.assertEqual(unowned.code, "E_OWNER_UNKNOWN")
        # 另一半：本任务声明过的新建路径照旧放行。
        declaring = {"task_id": "T03", "declarations": {
            "created": [{"path": "tests/fixtures/t04/x.json", "reason": "新夹具"}]}}
        block["tasks"][1] = declaring
        declared = FileDiff("tests/fixtures/t04/x.json",
                            (ChangedLine(1, "+", "{}"),), is_new=True)
        self.assertIsNone(ownership.judge_file(
            declared, "tests/fixtures/t04/x.json", block, declaring))
        # 入口生产者同样不接受“新建文件”当交付：c3 的模块文件即使新建也判不出生产者。
        self.assertFalse((ROOT / "src" / "codist" / "ghost_entry.py").exists())
        self.assertEqual(len(self._producer_hits(self._block("DRW-0002.md"))), 1)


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
        # 盘符路径用拼接构造：文件自身要过可移植性扫描，被测命令本身必须不可移植。
        _drive_cmd = (
            "C" + ":" + chr(92) + "Python312" + chr(92)
            + "python.exe -m codist.ledger verify --full"
        )
        drive = _prd_block(
            [_case("c1", _drive_cmd)],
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
