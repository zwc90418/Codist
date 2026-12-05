"""AC-132…AC-140 的验收方法：每条对应 PRD 里一条 case。

这些方法**故意是红的**：它们描述的是施工（DRW-0016）之后才应成立的行为。
每完成一条 REQ，对应方法由施工者写成真正的断言（构造夹具 → 跑命令 → 断言退出码与副作用），
独立评审逐条比对「方法体断言了什么」与 PRD 里该 case 的 criterion 是否同一件事。

红是诚实的：实现没到位就该红。不许用 ``skipTest`` 或空断言把它变成绿的
（REQ-108 的本意就是「不许把没做到的记成通过」）。
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import (
    arch_impact, drawing, ledger_shapes, ownership, prd, prd_consistency, prd_schema,
    review_debt, review_placeholder, review_schema,
)
from codist.arch_schema import content_digest
from codist.canonical import prd_hash
from codist.drawing import test_target_resolver
from codist.drawing_schema import drawing_hash
from codist.drawing_selfproof import check_deliverable_trace, check_entry_producers
from codist.ledger_core import (
    REVIEWED, REVIEW_STATES, UNRECORDED, WAIVED,
    LedgerError, PayloadSchemaError, fold_review_states, review_fact_payload,
    review_state, validate_payload,
)
from codist.ledger_store import Ledger
from codist.scope_drift import ChangedLine, FileDiff

from tests import design_chain_support
from tests import test_prd_registration as registration
from tests.drawing_support import minimal_drawing, strict_drawing, strict_prd_block
from tests.support import sample_block, sample_markdown
from tests.test_arch_register import PRD_BLOCK as ARCH_PRD_BLOCK
from tests.test_arch_register import SAMPLE as ARCH_SAMPLE
from tests.test_arch_register import arch_events, write_arch, write_prd_registry
from tests.test_arch_rubric import GUARDS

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

    def _gate(
        self, record: dict | None, *, make_record=None
    ) -> tuple[subprocess.CompletedProcess, list[dict]]:
        """临时根：ARCH 夹具 + 评审记录；跑真实注册门，返回 (结果, arch.registered 事件)。

        根里同时落一条真实的 ``prd.registered`` rev17（含 ``prd/PRD-0001.rev17.json``
        封套）：``@2`` 注册门会按 ``input.pins`` 核对上游 pin 的账本事件与内容哈希，
        没有这条事件，任何 ``@2`` 报告都过不了——这是夹具缺事实，不是判据放宽。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            write_prd_registry(root)
            prd_digest = ARCH_SAMPLE["prd"]["hash"]
            design_chain_support.append_prd(root, revision=17, digest=prd_digest)
            _write_json(root / "prd" / "PRD-0001.rev17.json", {
                "schema": "codist/prd-artifact@1",
                "prd_id": "PRD-0001",
                "revision": 17,
                "prd_hash": prd_digest,
                "digest": prd_digest,
                "machine": ARCH_PRD_BLOCK,
            })
            path = write_arch(root, ARCH_SAMPLE)
            if make_record is not None:
                record = make_record(root, path)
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

    #: 历史 ``codist/review@1`` 报告的真实形状（``reviews/DRW-0017.rev1.review.r1.json``）：
    #: 10 个字段，**没有** type/mode/stage 三轴，``reviewer`` 只有 model/effort/independent
    #: （没有身份），也没有被评对象的 ``scope`` 摘要。三轴与 input/coverage 是
    #: ``codist/review@2`` 才要求的报告契约（REQ-130）。
    def _v1_report(self, **overrides: object) -> dict:
        record: dict = {
            "schema": "codist/review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 1,
                         "hash": self.DIGEST},
            "conclusion": "pass",
            "reviewer": {"model": "gpt-6-astra", "effort": "high",
                         "independent": True},
            "at": TZ_AT,
            "verdict_reason": "历史报告：只有结论，没有三轴与范围摘要",
            "counts": {"p0": 0, "p1": 0, "p2": 0, "p3": 0},
            "findings": [],
        }
        record.update(overrides)
        return record

    def test_c5_incomplete_axes_rejected(self) -> None:
        """AC-132/c5：缺 type/mode/stage 任一轴的 ``@1`` 报告不得放行。

        断言面与 c1…c4 同一处——真实 ``codist.arch register`` 注册门（``require_record``）：

        - ``codist/review@1`` 的历史报告没有任何三轴（也没有 ``scope`` / reviewer 身份），
          必须被拒、点名拒绝码 ``E_REVIEW_RECORD_INCOMPLETE``，且不落 ``arch.registered``；
        - 把三轴逐字补上（``type`` / ``mode`` / ``stage`` 各给合法值）**也不能**把一份
          ``@1`` 报告变成放行依据：仍然退 2、仍然没有事件。这正是 c5 要否掉的
          「缺轴 / 只补声明就能过」两条捷径。

        边界（收据「未证明事项」同文）：三轴**字段级**校验（机器算出的 mode/stage 与报告声明
        比对、``@2`` 缺轴即拒）属 ``codist/review@2`` 报告契约，落在 T08 的
        ``review_schema``/``review_checks``；本方法锁的是注册门当下可判的那一半——
        ``@1`` 报告不得放行。不得把本方法读成「@2 缺轴已被实现拒绝」。
        """
        legacy = self._v1_report()
        for axis in ("type", "mode", "stage"):
            self.assertNotIn(axis, legacy, f"@1 报告的夹具本身不得带 {axis} 轴")

        result, events = self._gate(legacy)
        self.assertEqual(result.returncode, 2, _detail(result))
        self.assertIn("E_REVIEW_RECORD_INCOMPLETE", result.stdout, _detail(result))
        self.assertEqual(events, [], "@1 报告不得作为放行依据")

        # 直接走同一判据：三轴缺失的 @1 记录不可核（不是靠文案判的）。
        direct = review_placeholder.validate_review_record(legacy)
        self.assertTrue(direct, "缺三轴的 @1 报告必须判不可核")
        self.assertIn("E_REVIEW_RECORD_INCOMPLETE",
                      [item["code"] for item in direct])

        # 只补三轴声明不改结果：@1 报告仍不得放行（缺项不是只有三轴这一项）。
        signed = self._v1_report(type="arch", mode="baseline", stage="S3")
        self.assertEqual((signed["type"], signed["mode"], signed["stage"]),
                         ("arch", "baseline", "S3"))
        result2, events2 = self._gate(signed)
        self.assertEqual(result2.returncode, 2, _detail(result2))
        self.assertIn("E_REVIEW_RECORD_INCOMPLETE", result2.stdout, _detail(result2))
        self.assertEqual(events2, [], "给 @1 报告补三轴声明不得变成放行依据")

    def test_c6_pass_with_notes_registrable(self) -> None:
        """AC-132/c6：合法 ``@2``（三轴、input 绑定、coverage 齐全且未 stale）的
        ``pass-with-notes`` 必须可注册，其 P2 findings 转收口债。

        用同一处真实注册门断言四件事：

        1. 合法 @2 的 ``pass-with-notes`` 能过门：退出 0，并落一条 ``arch.registered``；
        2. 记录只要还有**未关闭的 P1**，同一份 ``pass-with-notes`` 就不得放行
           （``E_REVIEW_NOT_PASSING``，无事件）——「合法」包含「阻塞项已清」；
        3. P2 finding 能落成 ``codist/review-debt@1`` 条目（形状过 ``review_debt`` 的
           键集与状态闭集，owner/due 随条目带出），即 P2 转收口债而不是无债放行；
        4. 断言的是账本副作用（``arch.registered`` 事件），不是文案。
        """
        p2 = {
            "id": "F-01",
            "fid": "1a2b3c4d",
            "severity": "P2",
            "status": "open",
            "code": "E_REVIEW_NOTE",
            "path": "/modules",
            "object": {"kind": "arch", "id": "ARCH-0001"},
            "message": "review_placeholder 的模块职责描述与 ARCH 的层级表述不一致",
            "evidence": "ARCH-0001 modules[review_placeholder].layer = service",
            "owner": "supervisor",
            "due": "2026-12-31",
        }
        req_refs = sorted({
            req
            for component in ARCH_SAMPLE["components"]
            for req in component.get("req_refs", [])
        })

        def v2(relative: str, raw: bytes, issues: list[dict]) -> dict:
            """一份真实 ``codist/review@2`` 报告（三轴 + input 绑定 + coverage）。

            ``input.artifact`` 绑的是**这次要注册的字节**（``write_arch`` 写出的
            ``ARCH-0001.md``）：sha256 与 bytes_len 都从盘上重算；``input.pins``
            是 ARCH 机器块声明的 PRD rev17；``materials`` / ``coverage`` 也齐全。
            """
            digest = hashlib.sha256(raw).hexdigest()
            proof = {"design_point": relative, "observation": "夹具只检查本地 ARCH 注册，无外部服务。"}
            return {
                "schema": "codist/review@2",
                "type": "arch",
                "mode": "baseline",
                "stage": "架构完成",
                "input": {
                    "artifact": {
                        "kind": "arch",
                        "id": "ARCH-0001",
                        "rev": 1,
                        "label": relative,
                        "path": relative,
                        "sha256": digest,
                        "bytes_len": len(raw),
                    },
                    "pins": [{
                        "kind": "prd",
                        "id": "PRD-0001",
                        "rev": 17,
                        "hash": ARCH_SAMPLE["prd"]["hash"],
                    }],
                    "rubric": review_schema.RUBRIC,
                    "materials": {relative: digest},
                },
                "coverage": {
                    "anchors": [], "req_refs": list(req_refs),
                    "ac_refs": [], "tasks": [],
                },
                # 随 ec9a6b7 更新：新 ARCH 评审报告必须对三栏和五项护城河给出证据。
                "rubric": {"lenses": {
                    "biz": {"evidence": f"{relative} 声明由暂存根提供的 PRD pin。"},
                    "break": {"evidence": f"{relative} 通过原始字节摘要防止候选替换。"},
                    "arch": {"guards": {
                        guard: {**answers, "evidence": [proof]} for guard, answers in GUARDS.items()
                    }},
                }},
                "findings": list(issues),
                "exits": [],
                "conclusion": "pass-with-notes",
                "reviewer": {
                    "by": REVIEWER["id"],
                    "role": REVIEWER["role"],
                    "independence_declared": True,
                },
                "at": TZ_AT,
                "brief": "ARCH-0001 rev1 基线评审：三轴、字节绑定与 coverage 齐全。",
            }

        record = v2("ARCH-0001.md", b"fixture", [p2])
        # 这里只做形状/放行依据的自检；真实根与字节由下面的注册门核。
        self.assertEqual(review_schema.check_release_basis(record), [],
                         "合法 @2 的 pass-with-notes 必须判可核（未 stale、无 P0/P1）")

        result, events = self._gate(
            None,
            make_record=lambda root, path: v2(
                path.relative_to(root).as_posix(), path.read_bytes(), [p2]),
        )
        self.assertEqual(result.returncode, 0, _detail(result))
        self.assertEqual([event["type"] for event in events], ["arch.registered"],
                         "@2 的 pass-with-notes 必须可注册，且只落一条 arch.registered")
        self.assertEqual(events[0]["payload"]["arch_id"], "ARCH-0001")

        # 合法 = 没有未关闭的 P0/P1：同样的 @2 报告带一条 open p1 时必须拒。
        blocking = dict(
            p2, id="F-02", fid="9f8e7d6c", severity="P1",
            evidence=[{"design_point": "ARCH 注册", "observation": "关键操作没有恢复路径。"}],
        )
        result_block, events_block = self._gate(
            None,
            make_record=lambda root, path: v2(
                path.relative_to(root).as_posix(), path.read_bytes(), [blocking]),
        )
        self.assertEqual(result_block.returncode, 2, _detail(result_block))
        # @2 注册门对未清 P1 的拒绝码来自同一张 P0–P3 表（review_checks），
        # 不是 legacy validate_review_record 的 E_REVIEW_NOT_PASSING。
        self.assertIn("E_MILESTONE_NOT_READY", result_block.stdout, _detail(result_block))
        self.assertEqual(events_block, [], "P1 未清时 pass-with-notes 不得放行注册")

        # P2 findings 转收口债：每条 P2 都落成 review_debt 认得的条目。
        self.assertEqual([item["severity"] for item in record["findings"]], ["P2"])
        row = review_placeholder.debt_row(
            "arch", "ARCH-0001", 1, self.DIGEST,
            conclusion=record["conclusion"], reviewer=REVIEWER["id"], at=TZ_AT,
            owner="supervisor", due="2026-12-31", target_milestone="M6",
            reason=(f"{p2['fid']} {p2['path']}: {p2['message']}；"
                    "记录结论是 pass-with-notes，P2 转收口债"),
        )
        self.assertEqual(set(row), set(review_debt.ITEM_KEYS))
        self.assertIn(row["status"], review_debt.STATUSES)
        self.assertEqual(row["owner"], "supervisor")
        self.assertEqual(row["due"], "2026-12-31")
        self.assertEqual(row["artifact"],
                         {"kind": "arch", "id": "ARCH-0001", "rev": 1,
                          "hash": self.DIGEST})
        self.assertIn("pass-with-notes", row["reason"])
        self.assertIn(p2["fid"], row["reason"])

        # 收口债清单（reviews/P2-DEBT.json）要能被真实消费者读回：P2 finding 不是只拼了个形状。
        item = {
            "id": p2["fid"], "severity": "p2", "status": "open",
            "owner": "supervisor", "due": "2026-12-31",
            "artifact": "ARCH-0001.rev1", "summary": p2["message"],
        }
        document = {"schema": review_debt.P2_SCHEMA, "items": [item]}
        self.assertEqual(review_debt.validate_p2(document), [],
                         "P2 收口债条目必须过 codist/p2-debt@1 的形状判据")
        with tempfile.TemporaryDirectory() as tmp:
            _write_json(Path(tmp) / "reviews" / "P2-DEBT.json", document)
            self.assertEqual(review_debt.open_p2(tmp), [item],
                             "P2 债必须能被 open_p2 读回（仍未关闭）")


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
    """REQ-110 / AC-134：豁免与授权入账（真实 Ledger 写入 + fold 三态）。

    断言对象是**账本副作用**：写入的事件类型与 payload、同键重放的条数、缺字段时
    有没有落盘，以及 fold 出来的状态。不靠文案，也不接受「只写一个磁盘文件」。
    """

    SUPERVISOR = {"role": "supervisor", "id": "supervisor"}
    EXPIRES = "2026-12-31T00:00:00+08:00"

    def _payload(self, **overrides: object) -> dict:
        facts = {
            "object_kind": "ac",
            "object_id": "AC-134",
            "revision": 28,
            "reason": "占位放行：本轮先登记豁免，评审债务由督导跟",
            "expires_at": self.EXPIRES,
            "authorization": AUTHORIZATION,
        }
        facts.update(overrides)
        return review_fact_payload(**facts)  # type: ignore[arg-type]

    def _root(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "repo"
        root.mkdir()
        return root

    def _events(self, root: Path) -> list[dict]:
        return Ledger(root).events()

    def test_c1_waiver_event(self) -> None:
        root = self._root()
        ledger = Ledger(root)
        payload = self._payload()
        # 前提：五事实齐全（对象+版本 / 理由 / 到期 / 授权来源）。
        self.assertEqual(set(payload), set(ledger_shapes.SHAPES["review.waived"].required))
        self.assertEqual(payload["object"], {"kind": "ac", "id": "AC-134", "revision": 28})
        event, created = ledger.record_waiver(payload, actor=self.SUPERVISOR, at=TZ_AT)
        self.assertTrue(created, "第一次登记必须真的写入")
        self.assertEqual(event["type"], "review.waived")
        self.assertEqual(event["payload"], payload)
        self.assertEqual(event["object"], {"kind": "ac", "id": "AC-134", "rev": 28})
        self.assertEqual(event["at"], TZ_AT, "到期与签署时点由命令行注入，不读墙钟")
        self.assertEqual(len(self._events(root)), 1, "占位放行必须恰好写一条事件")
        self.assertEqual(ledger.verify(), 1, "合法事件必须过链校验")
        # 同一键重放：不追加第二条、也不改既有事件。
        again, created_again = ledger.record_waiver(payload, actor=self.SUPERVISOR, at=TZ_AT)
        self.assertFalse(created_again)
        self.assertEqual(again["seq"], event["seq"])
        self.assertEqual(len(self._events(root)), 1, "同一 (type, 对象, 版本) 只许一条")
        # 缺理由 / 缺到期 / 缺来源：三条反例各拒一次，且账本一条都不多。
        for missing in ("reason", "expires_at", "authorization"):
            broken = dict(payload)
            del broken[missing]
            with self.subTest(missing=missing):
                with self.assertRaises(PayloadSchemaError) as caught:
                    ledger.record_waiver(broken, actor=self.SUPERVISOR, at=TZ_AT)
                self.assertIn(missing, str(caught.exception),
                              "拒绝必须点名缺的字段，不许静默放过")
                self.assertEqual(len(self._events(root)), 1, "被拒的 payload 不得进账本")
        # 值层面的反例同样 fail-closed：理由空白、到期不带时区、来源不是 operator@。
        for bad in (
            self._payload(reason="   "),
            self._payload(expires_at="2026-12-31T00:00:00"),
            self._payload(authorization="supervisor 说可以"),
        ):
            with self.subTest(payload=bad):
                with self.assertRaises(PayloadSchemaError):
                    ledger.record_waiver(bad, actor=self.SUPERVISOR, at=TZ_AT)
        self.assertEqual(len(self._events(root)), 1)

    def test_c2_grant_event(self) -> None:
        root = self._root()
        ledger = Ledger(root)
        ledger.record_waiver(self._payload(), actor=self.SUPERVISOR, at=TZ_AT)
        payload = self._payload(
            object_kind="task", object_id="T03", revision=1,
            reason="operator 授权本轮任务扩权",
        )
        event, created = ledger.record_grant(payload, actor=self.SUPERVISOR, at=TZ_AT)
        self.assertTrue(created)
        self.assertEqual(event["type"], "grant.recorded")
        self.assertEqual(event["payload"], payload)
        self.assertEqual(event["payload"]["authorization"], AUTHORIZATION)
        self.assertEqual(event["payload"]["expires_at"], self.EXPIRES)
        self.assertEqual(
            [item["type"] for item in self._events(root)],
            ["review.waived", "grant.recorded"], "占位与授权各写恰好一条事件")
        self.assertEqual(ledger.verify(), 2)
        # 幂等键只看 (type, 对象, 版本)：换理由重放也不产生第二条。
        again, created_again = ledger.record_grant(payload, actor=self.SUPERVISOR, at=TZ_AT)
        self.assertFalse(created_again)
        self.assertEqual(again["seq"], event["seq"])
        self.assertEqual(len(self._events(root)), 2)
        for missing in ("reason", "expires_at", "authorization"):
            broken = dict(payload)
            del broken[missing]
            with self.subTest(missing=missing):
                with self.assertRaises(PayloadSchemaError):
                    ledger.record_grant(broken, actor=self.SUPERVISOR, at=TZ_AT)
        self.assertEqual(len(self._events(root)), 2, "被拒的授权不得进账本")
        # 越权写：worker 不得登记豁免（能力表闭集），拒绝本身留 capability.denied。
        with self.assertRaises(LedgerError) as caught:
            Ledger(root).record_grant(payload, actor={"role": "worker", "id": "w-01"}, at=TZ_AT)
        self.assertEqual(caught.exception.code, "E_CAPABILITY")
        self.assertEqual(
            [item["type"] for item in self._events(root)],
            ["review.waived", "grant.recorded", "capability.denied"])

    def test_c3_ledger_distinguishes(self) -> None:
        root = self._root()
        ledger = Ledger(root)
        # ① 评审过：review.received（verdict=pass）指向 (drawing, DRW-0001, rev1)。
        ledger.append(
            "review.received",
            {"role": "reviewer", "id": "codex-independent-r8"},
            {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            {"review_id": "RV-0001", "dispatch_id": "D-0001", "verdict": "pass",
             "counts": {"p0": 0, "p1": 0}, "findings": [], "report": {}},
            at=TZ_AT,
        )
        # ② 豁免放行：review.waived 指向 (ac, AC-134, rev28)。
        ledger.record_waiver(self._payload(), actor=self.SUPERVISOR, at=TZ_AT)
        # ③ 没有记录：(drawing, DRW-0002, rev1) 一条事件都没有。
        events = self._events(root)
        folded = fold_review_states(events)
        reviewed = folded["drawing/DRW-0001@1"]["state"]
        waived = folded["ac/AC-134@28"]["state"]
        unrecorded = review_state(
            events, object_kind="drawing", object_id="DRW-0002", revision=1)
        self.assertEqual(reviewed, REVIEWED)
        self.assertEqual(waived, WAIVED)
        self.assertEqual(unrecorded, UNRECORDED)
        # 三态互不相等：豁免放行不得被读成评审过。
        self.assertEqual({reviewed, waived, unrecorded}, set(REVIEW_STATES))
        self.assertNotEqual(reviewed, waived)
        self.assertNotEqual(waived, unrecorded)
        self.assertNotIn(WAIVED, {REVIEWED})
        self.assertEqual(
            [item["verdict"] for item in folded["drawing/DRW-0001@1"]["reviews"]], ["pass"])
        # 同对象既有评审又有豁免：仍按豁免放行读（不得用评审事件冒充评审过）；
        # 反向：verdict != pass 的评审事件不算评审过。
        ledger.append(
            "review.received",
            {"role": "reviewer", "id": "codex-independent-r8"},
            {"kind": "ac", "id": "AC-134", "rev": 28},
            {"review_id": "RV-0002", "dispatch_id": "D-0002", "verdict": "pass",
             "counts": {"p0": 0}, "findings": [], "report": {}},
            at=TZ_AT,
        )
        ledger.append(
            "review.received",
            {"role": "reviewer", "id": "codex-independent-r8"},
            {"kind": "drawing", "id": "DRW-0003", "rev": 1},
            {"review_id": "RV-0003", "dispatch_id": "D-0003", "verdict": "fail",
             "counts": {"p0": 1}, "findings": [], "report": {}},
            at=TZ_AT,
        )
        events = self._events(root)
        mixed = fold_review_states(events)["ac/AC-134@28"]
        self.assertEqual(mixed["state"], WAIVED, "豁免放行优先，且不得冒充评审过")
        self.assertEqual(len(mixed["reviews"]), 1, "评审事件本身仍可读，但不改状态")
        self.assertEqual(
            review_state(events, object_kind="drawing", object_id="DRW-0003", revision=1),
            UNRECORDED, "结论不是 pass 的评审不构成放行依据")


class Resign(unittest.TestCase):
    """REQ-111 / AC-135：升版后的重签（真实 CLI + 账本历史 + 字节幂等）。"""

    OLD_AT = "2026-11-07T00:00:00+08:00"

    def _root(self, *, signed: bool = True) -> tuple[Path, Path, dict, str]:
        """临时根 + 一份「正文已改、旧签名摘要不符」的 PRD；返回旧摘要。"""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "repo"
        root.mkdir()
        block = copy.deepcopy(sample_block())
        block.pop("confirmation", None)
        stale_digest = prd_schema.confirmation_hash(block)
        if signed:
            block["confirmation"] = {
                "by": "operator",
                "at": self.OLD_AT,
                "digest": stale_digest,
                "authorization": AUTHORIZATION,
            }
        # 升版：改的是 confirmation_hash 覆盖的那段（requirements / acceptance）。
        block["requirements"][0]["statement"] += "（升版后已改，旧签名摘要不再相符）"
        path = root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(sample_markdown(block), encoding="utf-8", newline="\n")
        return root, path, block, stale_digest

    def _block(self, path: Path) -> dict:
        block, findings = prd.parse_document(path.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        return block

    def _resigned(self, root: Path) -> list[dict]:
        return [event for event in Ledger(root).events() if event["type"] == "prd.resigned"]

    def test_c1_resign_updates_digest(self) -> None:
        root, path, block, stale_digest = self._root()
        self.assertNotEqual(
            stale_digest, prd_schema.confirmation_hash(block),
            "前提：旧签名摘要已与正文不符（B3 的复现形态）")
        result = _run("codist.prd", "confirm", "--resign", str(path),
                      "--at", TZ_AT, "--root", str(root))
        self.assertEqual(result.returncode, 0, _detail(result))
        updated = self._block(path)
        digest = prd_schema.confirmation_hash(updated)
        self.assertEqual(updated["confirmation"]["digest"], digest,
                         "重签必须重算摘要，且摘要与机器块内容一致")
        self.assertNotEqual(digest, stale_digest)
        self.assertEqual(updated["confirmation"]["at"], TZ_AT)
        self.assertEqual(updated["confirmation"]["by"], "agent", "默认签署者仍是 agent")
        events = self._resigned(root)
        self.assertEqual(len(events), 1, "重签写一条 prd.resigned")
        payload = events[0]["payload"]
        self.assertEqual(payload["digest"], digest)
        self.assertEqual(payload["confirmed_at"], TZ_AT)
        self.assertEqual(payload["validator"], "codist.prd")
        self.assertEqual(payload["superseded"]["digest"], stale_digest,
                         "旧签名（被取代的那条）必须记在事件里")
        self.assertEqual(payload["superseded"]["at"], self.OLD_AT)
        self.assertEqual(Ledger(root).verify(), 1)

    def test_c2_history_kept(self) -> None:
        root, path, _, stale_digest = self._root()
        self.assertEqual(
            _run("codist.prd", "confirm", "--resign", str(path),
                 "--at", TZ_AT, "--root", str(root)).returncode, 0)
        updated = self._block(path)
        events = self._resigned(root)
        self.assertEqual(len(events), 1)
        payload = events[0]["payload"]
        # 账本里读得出前后两条：旧签名（被取代）在前，当前签名在后。
        chain = [
            {"digest": payload["superseded"]["digest"], "at": payload["superseded"]["at"]},
            {"digest": payload["digest"], "at": payload["confirmed_at"]},
        ]
        self.assertEqual(len(chain), 2)
        self.assertEqual(chain[0]["digest"], stale_digest)
        self.assertNotEqual(chain[0]["digest"], chain[1]["digest"])
        self.assertEqual(chain[0]["at"], self.OLD_AT)
        self.assertEqual(chain[1]["at"], TZ_AT)
        self.assertEqual(chain[1]["digest"], updated["confirmation"]["digest"])
        # 旧签名没有被「吃掉」：它只存在于历史里，当前签名是新的那一条。
        self.assertNotEqual(updated["confirmation"]["digest"], stale_digest)
        # 旧签名不是从文件里读的（文件里只剩当前签名），只能从账本读出。
        self.assertNotIn(stale_digest, path.read_text(encoding="utf-8"))

    def test_c3_idempotent(self) -> None:
        root, path, _, _ = self._root()
        first = _run("codist.prd", "confirm", "--resign", str(path),
                     "--at", TZ_AT, "--root", str(root))
        self.assertEqual(first.returncode, 0, _detail(first))
        after_first = path.read_bytes()
        events_after_first = Ledger(root).events()
        second = _run("codist.prd", "confirm", "--resign", str(path),
                      "--at", TZ_AT, "--root", str(root))
        self.assertEqual(second.returncode, 0, _detail(second))
        self.assertEqual(path.read_bytes(), after_first, "同内容重复重签不得改文件字节")
        self.assertEqual(len(Ledger(root).events()), len(events_after_first),
                         "同内容重复重签不得新增事件")
        self.assertEqual(len(self._resigned(root)), 1)
        # 第三次换成普通 confirm：同样幂等（幂等键不取决于用哪个开关）。
        third = _run("codist.prd", "confirm", str(path), "--at", TZ_AT,
                     "--root", str(root))
        self.assertEqual(third.returncode, 0, _detail(third))
        self.assertEqual(path.read_bytes(), after_first)
        self.assertEqual(len(Ledger(root).events()), len(events_after_first))

    def test_c4_no_manual_edit(self) -> None:
        root, path, _, stale_digest = self._root()
        before = path.read_text(encoding="utf-8")
        # 前提：机器块里**还留着**旧的 confirmation 段，摘要是不符的。
        stale_block = self._block(path)
        self.assertEqual(stale_block["confirmation"]["digest"], stale_digest)
        self.assertIn('"confirmation"', before)
        # 旧的唯一出路（先删 confirmation 段再 confirm）不再是必要条件：
        # 不删、不手填摘要，直接 --resign 就能签上。
        result = _run("codist.prd", "confirm", "--resign", str(path),
                      "--at", TZ_AT, "--root", str(root))
        self.assertEqual(result.returncode, 0, _detail(result))
        updated = self._block(path)
        self.assertEqual(updated["confirmation"]["digest"],
                         prd_schema.confirmation_hash(updated))
        # 正文没有被改：requirements / acceptance 逐字保留（只是确认段换了）。
        self.assertEqual(updated["requirements"], stale_block["requirements"])
        self.assertEqual(updated["acceptance"], stale_block["acceptance"])
        # 反向对照：没有旧签名时 --resign 不是「凭空重签」的借口，必须 exit 2，
        # 且不写盘、不落事件（W-10 的负例口径）。
        unsigned_root, unsigned_path, _, _ = self._root(signed=False)
        unsigned_before = unsigned_path.read_bytes()
        rejected = _run("codist.prd", "confirm", "--resign", str(unsigned_path),
                        "--at", TZ_AT, "--root", str(unsigned_root))
        self.assertEqual(rejected.returncode, 2, _detail(rejected))
        self.assertIn("E_INPUT", rejected.stderr, _detail(rejected))
        self.assertEqual(unsigned_path.read_bytes(), unsigned_before)
        self.assertFalse((unsigned_root / "ledger").exists(), "被拒的重签不得落账本")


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
                block, stage="list", prd_block=prd_block, root=root, strict=True, today=date(2026, 11, 19))
            unreachable = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
            self.assertEqual(unreachable, [],
                             f"声明了 src/codist/demo 就必须放行；实际：{findings}")
            # 反向对照：同一个没有 src/ 的根，把声明换成别的模块 → 必须报且点名 AC-01。
            stripped = copy.deepcopy(block)
            stripped["architecture"]["modules"] = [{
                "id": "other", "layer": "io", "path_prefix": "src/other/module.py",
                "responsibility": "对照", "change_reason": "对照"}]
            other = drawing.validate_machine(
                stripped, stage="list", prd_block=prd_block, root=root, strict=True, today=date(2026, 11, 19))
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
    """REQ-114 / AC-138：上游事实只认已注册版本（c1…c6，每条都是可复跑的事实）。"""

    # ------------------------------------------------------------------ 夹具
    def _milestone_root(self) -> tuple[tempfile.TemporaryDirectory, Path, dict]:
        """一套「可确认的 plan」临时根：三方 pin 默认一致（PRD rev19 / ARCH rev1）。"""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        fixture = design_chain_support.milestones_confirm_root(root)
        return holder, root, fixture

    def _prd_draft(self, root: Path) -> dict:
        block, findings = prd.parse_document(
            (root / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
        self.assertEqual(findings, [], "前提：工作稿机器块可解析")
        return block

    def _events(self, root: Path) -> list[dict]:
        return Ledger(root).verified_events()

    # ------------------------------------------------------------------ c1
    def test_c1_pinned_revision_accepted(self) -> None:
        _, root, fixture = self._milestone_root()
        # 前提：计划钉的版本 == 账本已注册版本 == 工作稿内容。
        registered = [
            event["payload"] for event in self._events(root)
            if event["type"] == "prd.registered"
        ]
        self.assertEqual(len(registered), 1)
        self.assertEqual(registered[0]["revision"], fixture["plan"]["prd"]["rev"])
        self.assertEqual(registered[0]["prd_hash"], fixture["plan"]["prd"]["hash"])
        self.assertEqual(prd_hash(self._prd_draft(root)), fixture["digest"])
        result = _run("codist.milestones", "check",
                      "docs/MILESTONES.draft.md", "--root", str(root), "--json")
        self.assertEqual(result.returncode, 0, _detail(result))
        self.assertNotIn("E_MS_PRD_MISMATCH", result.stdout)
        self.assertFalse((root / "docs" / "plan.milestones.json").exists(), "check 只读")

    # ------------------------------------------------------------------ c2
    def test_c2_draft_mismatch_rejected(self) -> None:
        _, root, fixture = self._milestone_root()
        drifted = self._prd_draft(root)
        drifted["goal"] = "工作稿擅自改了目标，但没有升版"
        design_chain_support.write_prd_block(root, drifted)
        drifted_hash = prd_hash(drifted)
        # 取值面变了：工作稿确实不同了。
        self.assertNotEqual(drifted_hash, fixture["digest"])
        # (a) 计划仍钉已注册版本、工作稿漂移 → 拒。
        first = _run("codist.milestones", "check",
                     "docs/MILESTONES.draft.md", "--root", str(root), "--json")
        self.assertEqual(first.returncode, 2, _detail(first))
        self.assertIn("E_MS_PRD_MISMATCH", first.stdout)
        # (b) 把计划重钉到漂移后的工作稿（计划与工作稿互相吻合）→ 仍然拒：
        #     只有账本能说「这一版没注册」，这条才是 c2 的判据所在。
        repinned = copy.deepcopy(fixture["plan"])
        repinned["prd"]["hash"] = drifted_hash
        design_chain_support.write_plan_draft(root, repinned)
        second = _run("codist.milestones", "check",
                      "docs/MILESTONES.draft.md", "--root", str(root), "--json")
        self.assertEqual(second.returncode, 2, _detail(second))
        mismatches = [item for item in json.loads(second.stdout)
                      if item["code"] == "E_MS_PRD_MISMATCH"]
        self.assertTrue(mismatches, _detail(second))
        notes = "；".join(item["message"] for item in mismatches)
        self.assertIn("工作稿", notes)
        self.assertIn("已注册", notes)
        self.assertEqual(mismatches[0]["path"], "/prd/hash")

    # ------------------------------------------------------------------ c3
    def test_c3_historical_drawing_pin(self) -> None:
        """REQ-37 / REQ-114 前半句：历史图纸钉住的旧版本仍可取 hash、仍可校验。

        按 REQ-37，当前图纸保留已注册的 pin。历史样本独立取自账本里 DRW-0015
        **rev2** 的 ``drawing.validated`` 事件：
        该事件声明的 ``payload.prd`` 是 rev22 + hash，断言账本与注册产物两侧都仍能
        取到同一个 hash、且 ``prd/PRD-0001.rev22.json`` 的 ``prd_hash`` 与 machine
        重算值都等于它。这比“读当前图纸文件”更强：旧版本即使已被新图取代，也仍可校验。
        """
        drawing_path = ROOT / "drawings" / "DRW-0015.md"
        drawing_block, findings = drawing.read_document(drawing_path)
        self.assertEqual(findings, [])
        events = Ledger(ROOT).verified_events()
        latest = arch_impact.latest_prd_rev(events, "PRD-0001")
        self.assertIsNotNone(latest)
        registrations = [
            event["payload"] for event in events
            if event.get("type") == "drawing.validated"
            and isinstance(event.get("payload"), dict)
            and event["payload"].get("drawing_id") == "DRW-0015"
        ]
        historical = [payload for payload in registrations if payload.get("revision") == 2]
        self.assertEqual(
            len(historical), 1, "前提：账本里有 DRW-0015 rev2 的注册事实")
        pinned = historical[0]["prd"]
        pinned_rev, pinned_hash = pinned["rev"], pinned["hash"]
        # 前提：历史 revision 钉的不是最新版（否则证明不了「不因升版失效」）。
        self.assertLess(pinned_rev, latest)
        registered = registrations[-1]
        self.assertEqual(drawing_block["revision"], registered["revision"],
                         "当前图纸 revision 须匹配账本最新注册事件")
        current_pin = drawing_block["prd"]
        self.assertEqual(current_pin, registered["prd"],
                         "当前图纸 PRD pin 须匹配账本最新注册事件")
        self.assertEqual(current_pin["id"], "PRD-0001")
        current_hash = arch_impact.prd_hash_of(events, current_pin["rev"], current_pin["id"])
        self.assertIsNotNone(current_hash)
        self.assertEqual(current_pin["hash"], current_hash)
        # 旧版本仍可取 hash：账本与注册产物两侧都在。
        self.assertEqual(
            arch_impact.prd_hash_of(events, pinned_rev, "PRD-0001"), pinned_hash)
        artifact_path = ROOT / "prd" / f"PRD-0001.rev{pinned_rev}.json"
        self.assertTrue(artifact_path.is_file(), f"缺历史注册产物 {artifact_path}")
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        self.assertEqual(artifact["prd_hash"], pinned_hash)
        self.assertEqual(prd_hash(artifact["machine"]), pinned_hash)
        # 仍可校验：当前图纸（rev3）从出图口退 0——历史图升版不使其失效。
        result = _run("codist.drawing", "check",
                      f"drawings/{drawing_path.name}", "--stage", "list")
        self.assertEqual(result.returncode, 0, _detail(result))

    # ------------------------------------------------------------------ c4
    def test_c4_anchor_baseline_enforced(self) -> None:
        """PRD 新版本注册核锚点单调基线：删锚点或降级被拒，判不了即拒。"""
        holders: list[tempfile.TemporaryDirectory] = []
        self.addCleanup(lambda: [holder.cleanup() for holder in holders])

        def registration_root(*, baseline: dict | None, coverage: dict,
                              titles: list[str], refs: tuple[str, ...]) -> tuple[Path, Path]:
            holder = tempfile.TemporaryDirectory()
            holders.append(holder)
            repo = registration.RegistrationRoot(Path(holder.name))
            repo.write_discussion(titles=titles, coverage=coverage)
            if baseline is not None:
                repo.write_baseline(baseline)
            return repo.root, repo.write_prd(registration.prd_block(refs=refs))

        def register(root: Path, path: Path) -> subprocess.CompletedProcess:
            return _run("codist.prd", "register", str(path), "--root", str(root))

        one = registration.ONE_ANCHOR_BASELINE
        # 绿路径：基线 = 当前判定 → 注册成功，事件落账。
        root, path = registration_root(
            baseline=one, coverage=registration.ONE_ANCHOR_COVERAGE,
            titles=["背景"], refs=(registration.ANCHOR,))
        good = register(root, path)
        self.assertEqual(good.returncode, 0, _detail(good))
        self.assertTrue((root / "prd" / "REGISTRY.json").is_file())
        # ① 删锚点：基线里有 SECOND 的判定，正文与账本里没了 → 拒。
        root, path = registration_root(
            baseline={**one, registration.SECOND: {"verdict": "prd", "target": "REQ-01"}},
            coverage=registration.ONE_ANCHOR_COVERAGE,
            titles=["背景"], refs=(registration.ANCHOR,))
        dropped = register(root, path)
        self.assertEqual(dropped.returncode, 2, _detail(dropped))
        self.assertIn("E_ANCHOR_MISSING", dropped.stdout)
        self.assertIn(registration.SECOND, dropped.stdout)
        self.assertFalse((root / "prd" / "REGISTRY.json").exists())
        # ② 判定降级：ANCHOR 从 prd 改成 out_of_scope（正文还在）→ 拒并写明降级。
        root, path = registration_root(
            baseline={registration.ANCHOR: {"verdict": "prd", "target": "REQ-01"},
                      registration.SECOND: {"verdict": "prd", "target": "REQ-01"}},
            coverage={
                registration.ANCHOR: {"title": "背景", "verdict": "out_of_scope",
                                      "reason": "改主意了"},
                registration.SECOND: {"title": "讨论结论", "verdict": "prd",
                                      "target": "REQ-01"},
            },
            titles=["背景", "讨论结论"], refs=(registration.SECOND,))
        downgraded = register(root, path)
        self.assertEqual(downgraded.returncode, 2, _detail(downgraded))
        self.assertIn("E_ANCHOR_MISSING", downgraded.stdout)
        self.assertIn("降级", downgraded.stdout)
        # ③ 判不了即拒：基线缺失，不得静默跳过。
        root, path = registration_root(
            baseline=None, coverage=registration.ONE_ANCHOR_COVERAGE,
            titles=["背景"], refs=(registration.ANCHOR,))
        missing = register(root, path)
        self.assertEqual(missing.returncode, 2, _detail(missing))
        self.assertIn("E_ANCHOR_MISSING", missing.stdout)
        self.assertIn("判不了", missing.stdout)

    # ------------------------------------------------------------------ c5
    def test_c5_milestone_confirm_reads_pin(self) -> None:
        _, root, fixture = self._milestone_root()
        # 计划与工作稿互相吻合（旧判据会放行），但账本登记的是另一份内容 → 拒。
        design_chain_support.append_prd(root, fixture["plan"]["prd"]["rev"],
                                        digest="a" * 64)
        result = _run("codist.milestones", "check",
                      "docs/MILESTONES.draft.md", "--root", str(root), "--json")
        self.assertEqual(result.returncode, 2, _detail(result))
        mismatches = [item for item in json.loads(result.stdout)
                      if item["code"] == "E_MS_PRD_MISMATCH"]
        self.assertTrue(mismatches, _detail(result))
        self.assertEqual(mismatches[0]["path"], "/prd/hash")
        self.assertIn("prd.registered", mismatches[0]["message"])
        # confirm 走同一套判定：pin 不一致时一条事件都不追加。
        before = len(self._events(root))
        confirmed = _run("codist.milestones", "confirm",
                         "docs/MILESTONES.draft.md", "--root", str(root))
        self.assertEqual(confirmed.returncode, 2, _detail(confirmed))
        self.assertEqual(len(self._events(root)), before)
        self.assertFalse((root / "docs" / "plan.milestones.json").exists())

    # ------------------------------------------------------------------ c6
    def test_c6_three_way_pin_mismatch(self) -> None:
        _, root, fixture = self._milestone_root()
        # PRD 账本与计划一致；ARCH 注册事件钉的是另一份 PRD hash → 三方不一致即拒
        # （不是取其中之一了事）。
        installed = design_chain_support.append_arch(
            root,
            dict(design_chain_support.arch_block(revision=2),
                 prd={"id": "PRD-0001", "rev": 19, "hash": "f" * 64}),
        )
        plan = copy.deepcopy(fixture["plan"])
        plan["arch"] = {"id": "ARCH-0001", "rev": 2, "hash": installed["digest"]}
        design_chain_support.write_plan_draft(root, plan)
        result = _run("codist.milestones", "check",
                      "docs/MILESTONES.draft.md", "--root", str(root), "--json")
        self.assertEqual(result.returncode, 2, _detail(result))
        mismatches = [item for item in json.loads(result.stdout)
                      if item["code"] == "E_MS_PRD_MISMATCH"]
        self.assertTrue(mismatches, _detail(result))
        self.assertEqual([item["path"] for item in mismatches], ["/arch"])
        self.assertIn("三方 pin 不一致", mismatches[0]["message"])
        self.assertIn("ARCH", mismatches[0]["message"])
        self.assertIn("PRD", mismatches[0]["message"])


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
