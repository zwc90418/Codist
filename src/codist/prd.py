"""PRD 校验与注册入口。

``check`` 只读；``register`` 先跑同一套全量校验，通过后按顺序写：

1. ``prd.registered`` 事件（真值，最先落）；
2. ``prd/<id>.rev<n>.json``（校验产物，可由事件与 md 重建）；
3. ``prd/REGISTRY.json``（索引）。

崩溃后重跑即可补齐后两步；重复注册幂等，不产生新事件。
契约见 ``docs/PRD.draft.md``。

注册前还要过**需求覆盖门禁**（``codist.sources``）：项目一旦有
``reqdiscuss/<project>/``，锚点没判完、或者某条 REQ 没回指认领它的锚点，
就拒绝注册（``E_SRC_COVERAGE_OPEN``）。已注册的同版本重放不受影响。

同一道门上还有**锚点单调基线**（REQ-114 后半句）：新版本注册时历史锚点不得消失、
判定不得降级（``prd`` → ``to_prd`` / ``out_of_scope`` 之类），基线缺失或不可读
按「判不了即拒」处理（``E_ANCHOR_MISSING``）。判据与 ``codist.sources`` 是同一个
函数，注册门与 ``sources check`` 不许分叉。

``check`` 还有一条**契约债棘轮**（R1 / AC-141）：``docs/prd-contract-baseline.json``
按 ``(prd.id, prd.revision, prd.hash)`` 冻结已注册 PRD 的存量契约债。命中基线的
block 降级为 warn ``E_PRD_CONTRACT_DEBT``，基线外的新债仍是 block；PRD 升版即
``E_PRD_BASELINE_PIN`` 强制重新冻结。判据在 ``codist.prd_contract_baseline``。
``register`` 与 ``check`` 共用 :func:`_verdict` 这一个判定面：注册不再绕过基线，
带已冻结存量债的 PRD 可以升版，基线外的新债照旧拒绝。

退出码：0 pass / 2 reject（含用法错误与未知的 ``--fail-on`` 码）/
3 ``--fail-on`` 点名码命中或内部/调用错误 / 4 账本被占用（可重试）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from .canonical import prd_digest, prd_hash
from .codes import CODES, finding
from .ledger_store import Ledger, LedgerBusy, LedgerError
from . import prd_contract_baseline
from .prd_checks import check_consistency, check_glossary, check_semantics
from .prd_consistency import check_requirement_refs
from .prd_parse import parse_document
from . import prd_registration
from .prd_registration import (
    REGISTRATION_SCHEMA,
    ConfirmationMismatch,
    IdentityError,
    check_registry,
    identity_findings,
    signature_problems,
    write_confirmation,
)
from .prd_registry import append_registry, load_registry, write_artifact
from .prd_schema import check_ids, check_structure
from .sources_model import gate_findings


def validate_machine(
    block: dict[str, Any],
    *,
    stage: str = "full",
    registry_entries: Iterable[dict[str, Any]] = (),
    ledger_events: Iterable[dict[str, Any]] | None = None,
    artifact_dir: str | Path | None = None,
) -> list[dict[str, str]]:
    """校验机器块。``stage="list"`` 只做确认前的自检，不碰 registry。"""
    if stage not in {"list", "full"}:
        raise ValueError(f"未知阶段：{stage}")

    findings: list[dict[str, str]] = []
    check_structure(block, stage, findings)
    if findings:  # 结构错短路，避免后续检查产生噪音
        return findings

    check_ids(block, findings)
    if stage == "full":
        check_registry(
            block,
            registry_entries,
            findings,
            ledger_events=ledger_events,
            artifact_dir=artifact_dir,
        )
    check_semantics(block, stage, findings)
    if stage == "full":
        check_consistency(block, findings)
    return findings


def read_source(
    path: str | Path,
) -> tuple[str | None, dict[str, Any] | None, list[dict[str, str]]]:
    """读文件并切出机器块；同时返回原文（术语表判定要看正文）。"""
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, None, [finding("E_BLOCK_NOT_JSON", "/", "文件不是合法 UTF-8，无法解析机器块")]
    block, findings = parse_document(text)
    return text, block, findings


def read_document(
    path: str | Path,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """旧调用面的两个返回值；需要正文时用 :func:`read_source`。"""
    _, block, findings = read_source(path)
    return block, findings


def check_file(
    path: str | Path,
    *,
    stage: str = "full",
    root: str | Path = ".",
    include_warnings: bool = False,
    today: date | str | None = None,
) -> list[dict[str, str]]:
    """读一份 PRD 并校验；返回 findings（空列表即通过）。

    ``today`` 是契约债基线的“今天”：CLI 传系统日期，测试传固定日期，纯判定
    （:func:`codist.prd_contract_baseline.evaluate`）只收参数、不读墙钟。
    """
    return _verdict(
        path,
        root,
        stage=stage,
        include_warnings=include_warnings,
        today=today,
    )


def _verdict(
    path: str | Path,
    root: str | Path = ".",
    *,
    stage: str = "full",
    include_warnings: bool = False,
    today: date | str | None = None,
    registry_entries: Iterable[dict[str, Any]] | None = None,
    source: tuple[str | None, dict[str, Any] | None, list[dict[str, str]]] | None = None,
) -> list[dict[str, str]]:
    """``check`` 与 ``register`` 共用的唯一判定面。

    这里依次跑机器块校验、签名身份、术语表、需求引用，再按
    ``docs/prd-contract-baseline.json`` 做 AC-141 存量债降级，最后按
    ``include_warnings`` 过滤。基线语义只在这一处实现：注册不能另起一套，
    否则“带已冻结存量债升版”会在注册这一步失效。

    ``registry_entries`` 只为注册保留原有调用面：注册只拿 registry 判版本唯一性，
    与 ``check`` 的 ``_full``（额外读账本与产物目录）有别；两者的判定顺序与
    基线降级完全相同。``source`` 让注册复用同一份已读入的正文，避免锁内二次读盘。
    """
    if source is None:
        text, block, parse_findings = read_source(path)
    else:
        text, block, parse_findings = source
    if block is None or parse_findings:
        return parse_findings
    if stage == "list":
        findings = validate_machine(block, stage="list")
    elif registry_entries is None:
        findings = _full(block, root)
    else:
        findings = validate_machine(
            block, stage="full", registry_entries=registry_entries
        )
    check_signature_identity(block, root, findings, stage=stage)
    check_glossary(block, findings, text)
    check_requirement_refs(block, root, findings)
    # R1 棘轮：AC-141 的存量契约债按 (prd.id, prd.revision, prd.hash) 钉版本降级；
    # 基线外的新 finding 仍是 block，基线里没有对应 finding 的条目报 stale。
    # 只有被校验的是**本项目注册位**（<root>/prd/）里的 PRD 时才套这份基线：拿
    # 项目基线去 PIN 一份外部夹具文件，会把“别的 PRD”误报成版本不符。
    if _baseline_applies(path, root):
        baseline = prd_contract_baseline.load(
            Path(root) / prd_contract_baseline.RELATIVE_PATH
        )
        if baseline is not None:
            findings = prd_contract_baseline.evaluate(
                findings, block, baseline, today=_today(today)
            )
    if not include_warnings:
        findings = [f for f in findings if f.get("severity") != "warn"]
    return findings


def _baseline_applies(path: str | Path, root: str | Path) -> bool:
    """被校验文件是否位于该项目的 ``prd/`` 注册位（基线只描述这个位置的文件）。"""
    try:
        return Path(path).resolve().is_relative_to((Path(root) / "prd").resolve())
    except OSError:  # pragma: no cover - 路径解析失败按“不适用”处理
        return False


def _today(value: date | str | None) -> date:
    """把注入的“今天”规范成 ``date``；缺省取系统日期（只有 CLI 缺省走这里）。"""
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str):
        return date.fromisoformat(value)
    return date.today()


def _registered_event(root: str | Path, block: dict[str, Any]) -> dict[str, Any] | None:
    """账本里与这份正文同一版本的事件 payload（``prd_id`` / ``revision`` / ``prd_hash`` 同值）。"""
    prd_id, revision = block.get("prd_id"), block.get("revision")
    if not isinstance(prd_id, str) or not isinstance(revision, int):
        return None
    content_hash = prd_hash(block)
    try:
        for event in Ledger(root).events():
            payload = event.get("payload") if isinstance(event, dict) else None
            if (
                isinstance(event, dict)
                and event.get("type") == "prd.registered"
                and isinstance(payload, dict)
                and payload.get("prd_id") == prd_id
                and payload.get("revision") == revision
                and payload.get("prd_hash") == content_hash
            ):
                return payload
    except (LedgerError, OSError):
        return None
    return None


def _identity_code(code: str) -> str:
    """把身份判定的内部码映射到已登记的 PRD 码（R4：不临时发明新码）。"""
    return "E_FIELD_OUT_OF_RANGE" if code == "E_IDENTITY_UNAUTHORIZED" else "E_REGISTRY_MISMATCH"


def check_signature_identity(
    block: dict[str, Any],
    root: str | Path,
    findings: list[dict[str, str]],
    *,
    stage: str = "full",
) -> None:
    """REQ-109 / AC-133：签名身份必须与实际签署者、账本事实对得上。

    - 新签名（账本里还没有这一版）：``operator`` 必须带 ``authorization``；没有显式授权
      的任何路径都不得写出 ``confirmed_by: "operator"``；
    - 已注册版本：历史内容不追溯（``prd`` 侧 ratchet），但账本 ``confirmed_by`` 与
      ``confirmation.by`` 不一致即拒；新格式事件（带 ``validator``）缺字段即拒。

    码只用已登记的 PRD 码：取值越界归 ``E_FIELD_OUT_OF_RANGE``（签名者/授权来源），
    账本与正文对不上归 ``E_REGISTRY_MISMATCH``。``full`` 阶段里「签名者不在闭集」
    由 ``check_consistency`` 报，这里不重复报同一条。
    """
    confirmation = block.get("confirmation")
    if not isinstance(confirmation, dict):
        return  # 缺 confirmation 由 check_consistency 报（list 阶段不判签名）
    payload = _registered_event(root, block)
    if payload is None:
        by, authorization = confirmation.get("by"), confirmation.get("authorization")
        problems = signature_problems(by, authorization)
        if stage == "full":
            # 闭集之外的身份由 check_consistency 统一报，避免同一条两次。
            problems = [item for item in problems if item["kind"] != "signer"]
        for problem in problems:
            findings.append(finding(
                "E_FIELD_OUT_OF_RANGE", "/confirmation/by", problem["message"]))
        return
    for item in identity_findings(confirmation, payload=payload):
        findings.append(finding(_identity_code(item["code"]), item["path"], item["message"]))


def _record_identity_denial(
    root: str | Path, path: str | Path, problems: list[str], attempted_by: Any
) -> None:
    """越权代签被拒时留痕（``capability.denied``）：拒绝本身也要能从账本读出来。"""
    try:
        block, _ = read_document(path)
    except (OSError, ValueError, UnicodeError):
        block = None
    prd_id = block.get("prd_id") if isinstance(block, dict) else None
    role = "operator" if attempted_by == "operator" else "worker"
    try:
        Ledger(root).append(
            "capability.denied",
            {"role": "validator", "id": "codist.prd"},
            {"kind": "prd", "id": prd_id if isinstance(prd_id, str) else "unknown"},
            {
                "attempted_type": "prd.confirm",
                "actor_role": role,
                "actor_id": str(attempted_by),
                "reason": "签署身份不可核：" + "；".join(problems),
            },
        )
    except (LedgerError, OSError):
        return


def _full(block: dict, root: str | Path) -> list[dict[str, str]]:
    entries = load_registry(root)
    events = Ledger(root).verified_events()
    return validate_machine(
        block,
        stage="full",
        registry_entries=entries,
        ledger_events=events,
        artifact_dir=Path(root) / "prd",
    )


def _registered_payload(
    block: dict[str, Any], content_hash: str, digest: str
) -> dict[str, Any]:
    """``prd.registered`` payload：签署者与执行工具是两个字段（REQ-109）。

    ``confirmed_by`` 记**实际签署者**（默认 agent），``validator`` 记**执行写入的工具**；
    代签时另记 ``authorization``（操作员的授权来源）。``schema`` 是新格式标记，
    让账本读得出「这条事件带完整身份」，历史事件按 ratchet 不追溯。
    """
    confirmation = block["confirmation"]
    payload = {
        "schema": REGISTRATION_SCHEMA,
        "prd_id": block["prd_id"],
        "revision": block["revision"],
        "prd_hash": content_hash,
        "digest": digest,
        "title": block["title"],
        "req_count": len(block["requirements"]),
        "ac_count": len(block["acceptance"]),
        "confirmed_by": confirmation["by"],
        "confirmed_at": confirmation["at"],
        "validator": prd_registration.VALIDATOR,
    }
    if isinstance(confirmation.get("authorization"), str):
        payload["authorization"] = confirmation["authorization"]
    return payload


def _ensure_event(
    ledger: Ledger,
    block: dict[str, Any],
    content_hash: str,
    digest: str,
    *,
    locked: bool = False,
) -> tuple[dict[str, Any], bool]:
    existing = ledger.find_event(
        "prd.registered",
        prd_id=block["prd_id"],
        revision=block["revision"],
        prd_hash=content_hash,
    )
    if existing is not None:
        return existing, False
    event = ledger.append(
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": block["prd_id"], "rev": block["revision"]},
        _registered_payload(block, content_hash, digest),
        locked=locked,
    )
    return event, True


def _revision_conflict(
    ledger: Ledger, prd_id: str, revision: int, content_hash: str
) -> bool:
    """账本里同一版本已存在且哈希不同 → 拒绝；账本是版本唯一性的主判据。"""
    other = ledger.find_event("prd.registered", prd_id=prd_id, revision=revision)
    if other is None:
        return False
    same = ledger.find_event(
        "prd.registered", prd_id=prd_id, revision=revision, prd_hash=content_hash
    )
    return same is None


def _commit_registration(
    root: str | Path,
    ledger: Ledger,
    block: dict[str, Any],
    content_hash: str,
    digest: str,
) -> tuple[dict[str, Any], Path, bool]:
    event, created = _ensure_event(
        ledger, block, content_hash, digest, locked=True
    )
    artifact = write_artifact(root, block, content_hash, digest)
    append_registry(
        root,
        {
            "prd_id": block["prd_id"],
            "revision": block["revision"],
            "prd_hash": content_hash,
            "digest": digest,
            "at": event["at"],
        },
    )
    return event, artifact, created


def _coverage_open(findings: list[dict[str, str]]) -> dict[str, str]:
    """把覆盖账本上的逐条问题收成一条注册侧 finding（明细由 sources check 给）。"""
    counts = Counter(item["code"] for item in findings)
    detail = "、".join(f"{code}×{number}" for code, number in sorted(counts.items()))
    return finding(
        "E_SRC_COVERAGE_OPEN",
        "/requirements",
        f"需求讨论的覆盖检查未通过（{detail}）；"
        "跑 {python} -m codist.sources check --prd <本文件> 看逐条明细",
    )


def _review_gate(
    root: str | Path,
    block: dict[str, Any],
    digest: str,
    path: str | Path | None = None,
    snapshot: bytes | None = None,
) -> list[dict[str, str]]:
    """REQ-100：新版本注册前必须有占位或评审记录二者之一。

    只在生效点（账本里第一条 ``@3`` 的 ``arch.registered``）之后判：引入这条规则的
    那一轮不许反过来把所有历史 PRD 与离线夹具判红。码表归 ``drawing_codes`` §8.19。

    ``codist/review@2`` 报告不再按 legacy 记录的形状读：判定交给
    :func:`codist.review_checks.gates`（REQ-131 / AC-156），用本次注册对象的独立
    artifact 核字节绑定、scope 覆盖与 P0/P1；``pass`` / ``pass-with-notes`` 放行，
    其余原样返回 gate 的 findings。legacy 评审记录与占位仍走
    :func:`codist.review_placeholder.require_record`，历史注册不因此判红。

    ``snapshot`` 是调用方在锁内**首次读入**的字节：注册提交的机器块与评审门核的
    字节必须是同一份，不能在门里再读一次盘（两次读之间的替换会让“评过 B 却注册 A”）。
    直接调用（无快照）时退回读 ``path``，保持三参调用面。
    """
    from . import arch_impact, review_placeholder, review_schema

    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError):
        return []  # 空账本 = 没有生效点，规则还没开始生效
    if arch_impact.adoption_seq(events) is None:
        return []
    prd_id, revision = block.get("prd_id"), block.get("revision")
    if not isinstance(prd_id, str) or not isinstance(revision, int):
        return []
    report = review_placeholder.load_review(root, prd_id, revision)
    if isinstance(report, dict) and report.get("schema") == review_schema.SCHEMA:
        return _review_checks_gate(root, block, report, path, snapshot)
    return [
        {"code": item["code"], "severity": "block", "path": item["path"],
         "message": item["message"]}
        for item in review_placeholder.require_record(
            root, kind="prd", artifact_id=prd_id, revision=revision, digest=digest
        )
    ]


def _review_artifact(
    root: str | Path,
    block: dict[str, Any],
    path: str | Path | None,
    snapshot: bytes | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """本次注册对象的独立 artifact：路径、字节哈希与自己的 REQ/AC 范围。

    报告里的 ``input.artifact`` 只是声明；门要核的是盘上这份字节。``snapshot``
    给出时用它（锁内首次读入、即将提交的那份），不再二次读盘；缺快照的直接调用
    才读 ``path``。读不到就判不了，按 fail-closed 拒（不放行、也不退回把 @2
    报告当 legacy 记录读）。
    """
    prd_id, revision = block["prd_id"], block["revision"]
    target = Path(path) if path is not None else Path(root) / "prd" / f"{prd_id}.md"
    raw = snapshot
    if raw is None:
        try:
            raw = target.read_bytes()
        except OSError as exc:
            return None, [finding(
                "E_FIELD_MISSING", "/artifact/path",
                f"读不到被签对象 {target}（{exc}）：没有独立字节就核对不了 @2 报告，判不了即拒",
            )]
    try:
        relative = target.resolve().relative_to(Path(root).resolve()).as_posix()
    except (OSError, ValueError):
        # 根外路径不能回退成 basename：那会让门去核仓库里的同名文件，而不是本次
        # 注册对象。拿不到仓库相对路径就判不了绑定，fail-closed。
        return None, [finding(
            "E_FIELD_MISSING", "/artifact/path",
            f"被签对象 {target} 不在项目根 {Path(root)} 之内：拿不到仓库相对路径，"
            "无法把 @2 报告绑到本次注册的字节，判不了即拒",
        )]
    requirements = [
        item.get("req_id") for item in block.get("requirements") or []
        if isinstance(item, dict) and isinstance(item.get("req_id"), str)
    ]
    acceptance = [
        item.get("ac_id") for item in block.get("acceptance") or []
        if isinstance(item, dict) and isinstance(item.get("ac_id"), str)
    ]
    return {
        "kind": "prd",
        "id": prd_id,
        "rev": revision,
        "label": target.name,
        "path": relative,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes_len": len(raw),
        "scope": {"anchors": [], "req_refs": requirements,
                  "ac_refs": acceptance, "tasks": []},
    }, []


def _review_checks_gate(
    root: str | Path,
    block: dict[str, Any],
    report: dict[str, Any],
    path: str | Path | None,
    snapshot: bytes | None,
) -> list[dict[str, str]]:
    """``@2`` 报告的注册门：判定只有 :func:`codist.review_checks.gates` 一处。

    ``now`` 取 ``confirmation.at``：``prd confirm`` 已按签署时点判过一次豁免有效期，
    注册再按同一时点复核，避免同一条豁免在 confirm 放行、在 register 变红。
    """
    from . import review_checks, review_schema

    artifact, problems = _review_artifact(root, block, path, snapshot)
    if artifact is None:
        return problems
    confirmation = block.get("confirmation")
    stamp = confirmation.get("at") if isinstance(confirmation, dict) else None
    verdict = review_checks.gates(
        root,
        report=report,
        artifact=artifact,
        now=stamp if isinstance(stamp, str) else None,
    )["registration"]
    if verdict["verdict"] in review_schema.PASSING_CONCLUSIONS:
        return []
    return [dict(item) for item in verdict["findings"]]


def register_file(
    path: str | Path, *, root: str | Path = ".", today: date | str | None = None
) -> dict[str, Any]:
    """全量校验（与 ``check`` 共用 :func:`_verdict`，含契约债基线）通过后注册。

    整段事务持写者锁，读一次、校验一次、写一次。``today`` 与 :func:`check_file`
    同义，供测试注入基线到期判定用的“今天”；CLI 缺省取系统日期。
    """
    ledger = Ledger(root)
    with ledger.locked():
        text, block, parse_findings = read_source(path)
        if block is None or parse_findings:
            return {"ok": False, "findings": parse_findings}

        prd_id = block["prd_id"]
        revision = block["revision"]
        content_hash = prd_hash(block)
        digest = prd_digest(block["requirements"], block["acceptance"])
        # 与 check 同一判定：基线命中的存量债在这里同样降级为 warn，不再阻断注册；
        # 基线外的新债仍是 block。失败判据就是“block findings 非空”——warning
        # （需求引用、无命令可达等）照旧不拒绝，但原样交回调用方，不静默。
        verdict = _verdict(
            path,
            root,
            stage="full",
            include_warnings=True,
            today=today,
            registry_entries=load_registry(root),
            source=(text, block, parse_findings),
        )
        findings = [item for item in verdict if item.get("severity") != "warn"]
        if findings:
            return {"ok": False, "findings": findings}
        warnings = [item for item in verdict if item.get("severity") == "warn"]
        if _revision_conflict(ledger, prd_id, revision, content_hash):
            return {
                "ok": False,
                "findings": [
                    finding(
                        "E_REVISION_REWRITTEN",
                        "/revision",
                        f"账本已注册 {prd_id} rev{revision} 且内容哈希不同；同版本不许改写",
                    )
                ],
            }
        # 覆盖门禁：新版本才查；已注册的同一版重放不因为账本后改而失败。
        replay = ledger.find_event(
            "prd.registered", prd_id=prd_id, revision=revision, prd_hash=content_hash
        )
        if replay is None:
            gate = gate_findings(Path(root), block)
            if gate:
                return {"ok": False, "findings": [_coverage_open(gate)]}
            # REQ-114 后半句：新版本注册自身核的是**锚点单调基线**——历史锚点不得消失、
            # 判定不得降级，判不了即拒（B4：这条以前不在注册链上）。
            from .sources import registration_baseline

            baseline = registration_baseline(root)
            if baseline:
                return {"ok": False, "findings": baseline}
            # 同一份锁内读入的字节交给评审门：注册提交的机器块与 @2 报告核的
            # 字节必须是同一份，不在门里二次读盘（README 的“读一次、校验一次”）。
            review = _review_gate(
                root, block, content_hash, path,
                text.encode("utf-8") if isinstance(text, str) else None,
            )
            if review:
                return {"ok": False, "findings": review}

        event, artifact, created = _commit_registration(
            root, ledger, block, content_hash, digest
        )
        return {
            "ok": True,
            "prd_id": prd_id,
            "revision": revision,
            "prd_hash": content_hash,
            "digest": digest,
            "artifact": _display_path(artifact, root),
            "event_seq": event["seq"],
            "already": not created,
            # 注册不因 warning 拒绝（REQ-52/53），但注册路径也不许静默：
            # 判定里的 warn（需求引用、无命令可达、已冻结契约债）原样交回，由 CLI 打印。
            "warnings": warnings,
        }


def _display_path(path: Path, root: str | Path) -> str:
    """输出用 POSIX 相对路径，不把盘符或反斜杠带进机器可读结果。"""
    try:
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _ensure_resign_event(
    root: str | Path,
    block: dict[str, Any],
    superseded: dict[str, str],
    digest: str,
    *,
    signed_at: str,
    by: str,
    authorization: str | None,
) -> dict[str, Any]:
    """把一次重签写进账本：新签名 + 被取代的旧签名（REQ-111）。

    幂等键是 ``(type, prd_id, revision, digest)``：同内容重复重签不追加第二条事件；
    若上一次在「账本已写、文件未落」之间中断，重跑命中同键事件后照常补写文件。
    旧签名只进历史、不覆盖——``superseded`` 里的 ``digest``/``at`` 就是前后两条。
    """
    ledger = Ledger(root)
    existing = ledger.find_event(
        "prd.resigned",
        prd_id=block["prd_id"],
        revision=block["revision"],
        digest=digest,
    )
    if existing is not None:
        return existing
    payload: dict[str, Any] = {
        "prd_id": block["prd_id"],
        "revision": block["revision"],
        "prd_hash": prd_hash(block),
        "digest": digest,
        "confirmed_by": by,
        "confirmed_at": signed_at,
        "superseded": dict(superseded),
        "validator": prd_registration.VALIDATOR,
    }
    if authorization is not None:
        payload["authorization"] = authorization
    return ledger.append(
        "prd.resigned",
        {"role": "validator", "id": prd_registration.VALIDATOR},
        {"kind": "prd", "id": block["prd_id"], "rev": block["revision"]},
        payload,
        at=signed_at,
    )


def confirm(
    path: str | Path,
    *,
    by: str = prd_registration.DEFAULT_SIGNER,
    at: str | None = None,
    authorization: str | None = None,
    resign: bool = False,
    root: str | Path = ".",
) -> dict[str, Any]:
    """重算 requirements + acceptance 摘要并写 confirmation；不改正文。

    ``by`` 默认 ``agent``（REQ-109）：没有显式授权时任何路径都不得写出 operator。
    ``resign=True`` 是**升版后的重签**（REQ-111）：摘要不符时不再抛
    :class:`ConfirmationMismatch`，而是把旧签名（``digest`` + ``at``）追加成一条
    ``prd.resigned`` 事件后再写新签名；同内容重放幂等（字节不变、不新增事件）。
    """
    stamp = at or datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

    def record(block: dict[str, Any], superseded: dict[str, str], digest: str) -> None:
        # 只有重签分支会调用；写账本失败时上层不会落盘（旧签名历史先于文件）。
        _ensure_resign_event(
            root, block, superseded, digest,
            signed_at=stamp, by=by, authorization=authorization,
        )

    return write_confirmation(
        path, by=by, at=stamp, authorization=authorization,
        resign=resign, record=record if resign else None,
    )


#: 旧调用面的兼容别名；图纸 produces 的符号是 ``prd#confirm``。
confirm_file = confirm


def _parse_fail_on(values: Sequence[str]) -> tuple[list[str], str | None]:
    """把重复/逗号分隔的 ``--fail-on`` 解析成码表；空码与未知码不静默忽略。

    返回 ``(codes, error)``：``error`` 非空时调用方必须直接拒绝（退出 2），
    不得继续用残缺的码表跑校验。
    """
    codes: list[str] = []
    for value in values:
        for token in value.split(","):
            code = token.strip()
            if not code:
                return [], "E_FAIL_ON_EMPTY: --fail-on 不接受空码（可重复或逗号分隔）"
            if code not in CODES:
                return [], (
                    f"E_FAIL_ON_UNKNOWN: 未登记的校验码 {code!r}；"
                    f"--fail-on 只接受码表里的码（如 E_AC_UNREACHABLE）"
                )
            if code not in codes:
                codes.append(code)
    return codes, None


def _fail_on_hits(
    findings: Iterable[dict[str, str]], codes: Iterable[str]
) -> list[dict[str, str]]:
    """只把**指定码**升为 blocking；其余 warning 保持原样（不顺手全升）。"""
    wanted = set(codes)
    return [item for item in findings if item.get("code") in wanted]


class _ArgumentParser(argparse.ArgumentParser):
    """用法错误返回 3，不占用 2（2 表示校验拒绝）。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 调用
        raise ValueError(message)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="python -m codist.prd")
    subcommands = parser.add_subparsers(dest="command", required=True)

    check = subcommands.add_parser("check", help="只读校验一份 PRD")
    check.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    check.add_argument(
        "--stage",
        choices=("list", "full"),
        default="full",
        help="list = 确认前自检；full = 正式校验（含 registry 与确认摘要）",
    )
    check.add_argument("--root", default=".", help="项目根目录（registry 相对它定位）")
    check.add_argument(
        "--fail-on",
        action="append",
        default=[],
        metavar="CODE",
        help="把指定码当 blocking：命中即以 3 退出（可重复，也可逗号分隔）",
    )
    check.add_argument("--strict", action="store_true", help="有 warning 即以 2 退出")

    register = subcommands.add_parser("register", help="校验通过后注册 PRD")
    register.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    register.add_argument("--root", default=".", help="项目根目录（registry 相对它定位）")

    confirm_parser = subcommands.add_parser(
        "confirm", help="重算 content digest 并写 confirmation（不改正文）"
    )
    confirm_parser.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    confirm_parser.add_argument(
        "--by",
        default=prd_registration.DEFAULT_SIGNER,
        help="实际签署者：agent（默认）或 operator；operator 必须同时给 --authorized-by",
    )
    confirm_parser.add_argument(
        "--authorized-by",
        default="",
        metavar="operator@<时点或决定号>:<理由>",
        help="操作员的显式授权来源（代签时记进 confirmation.authorization 与账本）",
    )
    confirm_parser.add_argument(
        "--at", default="", help="注入时钟（ISO-8601 带时区）；缺省取当前时间"
    )
    confirm_parser.add_argument(
        "--resign",
        action="store_true",
        help="升版后重签：重算摘要、写新签名，旧签名（digest/at）进账本历史；同内容幂等",
    )
    confirm_parser.add_argument("--root", default=".", help="项目根目录（越权留痕与重签历史写这里的账本）")

    values = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parser.parse_args(values)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"codist.prd: {exc}", file=sys.stderr)
        message = str(exc)
        known = {"check", "register", "confirm"}
        # T04/C-05：未知子命令、缺子命令、缺必需参数退 2；已有子命令的
        # “选项值非法”（如 `--stage bogus`）保留既有的 3，不混为一类。
        if not values or values[0] not in known:
            return 2
        if "the following arguments are required" in message:
            return 2
        if "unrecognized arguments" in message:
            return 2
        return 3

    try:
        if args.command == "check":
            fail_on, fail_on_error = _parse_fail_on(args.fail_on)
            if fail_on_error is not None:
                print(fail_on_error, file=sys.stderr)
                return 2
            findings = check_file(
                args.file,
                stage=args.stage,
                root=args.root,
                include_warnings=True,
                today=date.today(),
            )
            print(json.dumps(findings, ensure_ascii=False, indent=2))
            # ``--strict`` 是「所有 warning 升 error」的既有开关，语义与退出码不动；
            # ``--fail-on`` 只收紧点名的码：命中即以 3 退出，未点名的 warning 仍不阻断。
            if args.strict:
                return 2 if findings else 0
            if _fail_on_hits(findings, fail_on):
                return 3
            return 0 if all(f.get("severity") == "warn" for f in findings) else 2

        if args.command == "confirm":
            result = confirm(
                args.file,
                by=args.by,
                at=args.at or None,
                authorization=args.authorized_by or None,
                resign=args.resign,
                root=args.root,
            )
            state = "已确认（未改动）" if result["already"] else "已写 confirmation"
            print(
                f"{result['prd_id']} rev{result['revision']} {state}："
                f"digest={result['digest']} prd_hash={result['prd_hash']}"
            )
            superseded = result.get("superseded")
            if isinstance(superseded, dict):
                # 旧签名不覆盖：把被取代的那一条读回来给操作员看（前后两条都在账本里）。
                print(
                    "旧签名入账本历史："
                    f"digest={superseded.get('digest')} at={superseded.get('at')}"
                )
            return 0

        result = register_file(args.file, root=args.root)
    except ConfirmationMismatch as exc:
        print(f"E_CONFIRMATION_MISMATCH: {exc}", file=sys.stderr)
        return 2
    except IdentityError as exc:
        if args.command == "confirm":
            _record_identity_denial(args.root, args.file, exc.problems, args.by)
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 2
    except LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 4
    except LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"E_INPUT: {exc}", file=sys.stderr)
        return 2 if args.command == "confirm" else 3
    except ValueError as exc:
        if args.command == "confirm":
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 2
        raise
    except RuntimeError as exc:
        print(f"E_INTERNAL: {exc}", file=sys.stderr)
        return 3

    if not result["ok"]:
        print(json.dumps(result["findings"], ensure_ascii=False, indent=2))
        return 2
    summary = {
        key: result[key]
        for key in (
            "prd_id",
            "revision",
            "prd_hash",
            "digest",
            "artifact",
            "event_seq",
            "already",
            "warnings",
        )
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
