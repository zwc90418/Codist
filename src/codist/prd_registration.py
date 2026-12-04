"""PRD 注册一致性：registry、账本事件、注册产物三方交叉核对。

``check`` 会传真实的 ``ledger_events`` 与 ``artifact_dir``；``register`` 修复
路径只做纯内容校验（两者为 None），因为它要用同一份内容重建索引与产物。
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Callable, Iterable

from .canonical import prd_hash
from .prd_parse import FENCE_CLOSE, FENCE_OPEN, parse_document
from .prd_schema import add, confirmation_hash, is_int

#: REQ-109：没有显式授权时，签名者只能是 ``agent``；``operator`` 只能由操作员本人
#: 或其显式授权产生。``supervisor`` 之类「非本人」的身份不得签 PRD。
SIGNERS = frozenset({"agent", "operator"})
DEFAULT_SIGNER = "agent"
#: 授权来源沿用仓库既有的 ``operator@<时点或决定号>:<理由>`` 形式（见 claims.py）。
AUTHORIZATION_PATTERN = re.compile(r"^operator@[^:\s]+:\S.*$")
#: 执行写入的工具模块：账本 payload 的 ``validator`` 字段（REQ-109）。
VALIDATOR = "codist.prd"
VALIDATOR_PATTERN = re.compile(r"^codist\.[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*$")
#: 新格式 ``prd.registered`` payload 的 schema 标记：带 ``validator`` 等身份字段。
REGISTRATION_SCHEMA = "codist/prd@2"


class ConfirmationMismatch(ValueError):
    """已有 confirmation.digest 与正文重算值不符：拒绝签入不一致的摘要。"""

    def __init__(self, stored: str | None, computed: str) -> None:
        self.stored = stored
        self.computed = computed
        super().__init__(
            f"已有 confirmation.digest={stored!r} 与正文重算值 {computed} 不符；"
            "拒绝签入不一致的摘要。升版后重签用 ``prd confirm --resign``："
            "它会重算摘要、写新签名，并把旧签名送进账本历史（不必删机器块）"
        )


class IdentityError(ValueError):
    """签署身份不可核：越权代签 / 冒称 operator / 缺授权来源（REQ-109 / AC-133）。"""

    def __init__(self, problems: list[dict[str, str]]) -> None:
        self.problems = [item["message"] for item in problems]
        self.code = "E_IDENTITY_UNAUTHORIZED"
        super().__init__("；".join(self.problems))


class RegistrationRefused(ValueError):
    """注册门拒绝（REQ-131 / AC-156）：``pass`` / ``pass-with-notes`` 之外不得注册。

    ``findings`` 是 :func:`codist.review_checks.gates` 的原样结论；``debt`` 是已经
    登记进 ``reviews/P2-DEBT.json`` 的条目（fail / 缺项只能登记为债）。
    """

    def __init__(self, findings: list[dict[str, str]], debt: list[dict[str, Any]] | None = None) -> None:
        self.findings = findings
        self.debt = list(debt or [])
        self.code = findings[0]["code"] if findings else "E_REVIEW_NOT_PASSING"
        super().__init__("；".join(
            f"{item['code']} {item['path']}: {item['message']}" for item in findings
        ) or "注册门拒绝")


def _discover_root(target: Path) -> Path:
    """找 ``reviews/`` 所在的仓库根；找不到就用 PRD 所在目录（历史调用面）。"""
    for parent in (target.parent, *target.parents):
        if (parent / "reviews").is_dir():
            return parent
        if parent == parent.parent:
            break
    return target.parent


def _discover_review(root: Path, prd_id: Any, revision: Any) -> dict[str, Any] | None:
    """找该 PRD 版本的评审记录（``reviews/<id>.rev<rev>.review.json``）。

    找到就交注册门判；没有就返回 ``None``（历史直签调用面：不凭空造评审）。
    """
    if not isinstance(prd_id, str) or not isinstance(revision, int):
        return None
    path = root / "reviews" / f"{prd_id}.rev{revision}.review.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def signature_problems(by: Any, authorization: Any = None) -> list[dict[str, str]]:
    """签署身份的合法性（纯函数）：返回问题清单，空列表表示可签。

    两个字段是两件事实，不许互相顶替：``confirmed_by`` 是**实际签署者**，
    ``authorization`` 是**操作员的授权来源**（仅代签时出现）。``kind`` 让调用方
    按判据去重（``signer`` / ``authorization`` / ``operator``），不靠文案猜。
    """
    problems: list[dict[str, str]] = []
    if not isinstance(by, str) or by not in SIGNERS:
        problems.append({"kind": "signer", "message": (
            f"签署者只能是 {sorted(SIGNERS)} 之一（默认 {DEFAULT_SIGNER}），实际 {by!r}；"
            "PRD 只能由操作员本人签，或 agent 经显式授权代签"
        )})
    if authorization is not None and (
        not isinstance(authorization, str)
        or AUTHORIZATION_PATTERN.fullmatch(authorization) is None
    ):
        problems.append({"kind": "authorization", "message": (
            f"授权来源必须是 operator@<时点或决定号>:<理由>，实际 {authorization!r}"
        )})
    elif by == "operator" and not authorization:
        problems.append({"kind": "operator", "message": (
            "operator 签名没有授权来源：没有显式授权时不得写 confirmed_by=operator"
            "（代签请用 --by agent --authorized-by operator@<时点或决定号>:<理由>）"
        )})
    return problems


def confirmation_identity(confirmation: Any) -> tuple[Any, Any]:
    """从 confirmation 里取 ``(实际签署者, 授权来源)``；缺失按 ``None`` 处理。"""
    if not isinstance(confirmation, dict):
        return None, None
    return confirmation.get("by"), confirmation.get("authorization")


def identity_findings(
    confirmation: Any,
    *,
    payload: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """同一事实里 ``confirmed_by`` 与 ``validator`` 必须分开且可对上（REQ-109）。

    - 两个字段都在：``confirmed_by`` 记签署者、``validator`` 记执行工具，缺一即拒；
    - 给了 ``payload``（账本事件）时，``confirmed_by`` 必须等于 confirmation 的签署者，
      授权来源也必须同值：账本与实际签署者不一致即拒；
    - 新格式事件（payload 带 ``schema``）必须带 ``validator``；历史事件没有它，
      按 ratchet 不追溯判红。
    """
    findings: list[dict[str, str]] = []
    by, authorization = confirmation_identity(confirmation)
    if payload is None:
        # 还没写进账本的新签名：内容级严格判（operator 必须带授权来源）。
        for problem in signature_problems(by, authorization):
            findings.append({"code": "E_IDENTITY_UNAUTHORIZED",
                             "severity": "block", "path": "/confirmation/by",
                             "message": problem["message"]})
        return findings
    if not isinstance(payload, dict):
        return [{"code": "E_IDENTITY_MISSING", "severity": "block", "path": "/payload",
                 "message": "账本 payload 必须是对象"}]
    confirmed_by = payload.get("confirmed_by")
    validator = payload.get("validator")
    # 新格式事件（带 schema 标记）必须两个字段都在；历史事件没有 validator，
    # 按 ratchet 不追溯判红，但“已有却写错/混用”照样拒。
    if payload.get("schema") == REGISTRATION_SCHEMA:
        if not isinstance(confirmed_by, str) or not confirmed_by.strip():
            findings.append({"code": "E_IDENTITY_MISSING",
                             "path": "/payload/confirmed_by",
                             "severity": "block",
                             "message": "账本缺 confirmed_by：读不出谁签的字"})
        if not isinstance(validator, str) or not validator.strip():
            findings.append({"code": "E_IDENTITY_MISSING",
                             "path": "/payload/validator",
                             "severity": "block",
                             "message": "账本缺 validator：读不出哪个工具执行的写入"})
    if isinstance(validator, str) and validator.strip():
        if VALIDATOR_PATTERN.fullmatch(validator) is None:
            findings.append({"code": "E_IDENTITY_MIXED",
                             "path": "/payload/validator",
                             "severity": "block",
                             "message": f"validator 必须是 codist.<module>，实际 {validator!r}："
                                        "执行工具不是签署者"})
        elif validator == confirmed_by:
            findings.append({"code": "E_IDENTITY_MIXED",
                             "path": "/payload",
                             "severity": "block",
                             "message": "confirmed_by 与 validator 是同一个值："
                                        "签署者与执行工具被混用一个字段"})
    if isinstance(confirmed_by, str) and isinstance(by, str) and confirmed_by != by:
        findings.append({"code": "E_IDENTITY_MISMATCH",
                         "path": "/payload/confirmed_by",
                         "severity": "block",
                         "message": f"账本 confirmed_by={confirmed_by!r} 与 confirmation.by={by!r} "
                                    "不一致：账本与实际签署者对不上"})
    recorded_authorization = payload.get("authorization")
    if authorization is not None and recorded_authorization != authorization:
        findings.append({"code": "E_IDENTITY_MISMATCH",
                         "path": "/payload/authorization",
                         "severity": "block",
                         "message": "账本的授权来源与 confirmation.authorization 不一致"})
    if payload.get("schema") == REGISTRATION_SCHEMA:
        for problem in signature_problems(confirmed_by, recorded_authorization):
            findings.append({"code": "E_IDENTITY_UNAUTHORIZED",
                             "path": "/payload/confirmed_by",
                             "severity": "block", "message": problem["message"]})
    return findings


def _replace_machine_block(text: str, block: dict[str, Any]) -> str:
    """只替换围栏内的 JSON，围栏外正文逐字保留。"""
    lines = text.splitlines(keepends=True)
    opening = next(
        (index for index, line in enumerate(lines) if line.strip() == FENCE_OPEN),
        None,
    )
    if opening is None:
        raise ValueError(f"找不到 {FENCE_OPEN} 围栏")
    closing = next(
        (
            index
            for index in range(opening + 1, len(lines))
            if lines[index].strip() == FENCE_CLOSE
        ),
        None,
    )
    if closing is None:
        raise ValueError(f"{FENCE_OPEN} 围栏没有闭合")
    body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
    return "".join(lines[: opening + 1]) + body + "".join(lines[closing:])


def _superseded_signature(existing: Any) -> dict[str, str]:
    """旧签名的可读事实（``digest`` + ``at``）；读不出就拒签，不猜。

    REQ-111 要的是「旧签名进历史，至少能读出 digest 与 at 的前后两条」。旧签名
    缺任一项就无法从账本读出前后两条，所以这里 fail-closed——但它不要求人手动
    改机器块：这两项本来就是 ``prd check`` 的必填面，能过校验的确认必然齐全。
    """
    if not isinstance(existing, dict):
        raise ValueError("旧 confirmation 不是对象：读不出被取代的签名")
    digest, at = existing.get("digest"), existing.get("at")
    if not isinstance(digest, str) or not digest.strip():
        raise ValueError("旧 confirmation 缺 digest：读不出被取代的签名，拒绝重签")
    if not isinstance(at, str) or not at.strip():
        raise ValueError("旧 confirmation 缺 at：读不出被取代的签名时点，拒绝重签")
    return {"digest": digest, "at": at}


def write_confirmation(
    path: str | Path,
    *,
    by: str = DEFAULT_SIGNER,
    at: str,
    authorization: str | None = None,
    resign: bool = False,
    record: Callable[[dict[str, Any], dict[str, str], str], None] | None = None,
    review: dict[str, Any] | None = None,
    root: str | Path | None = None,
    owner: str = "supervisor",
    due: str = "",
) -> dict[str, Any]:
    """重算摘要并写 ``confirmation``；已确认且摘要一致时一个字节都不改。

    - 身份（REQ-109）：``by`` 默认 ``agent``；``operator`` 必须带 ``authorization``，
      否则 :class:`IdentityError`，不写盘——**工具不代填 operator**；
    - **注册门（REQ-131 / AC-156，T12）**：``review`` 是本次注册所依据的
      ``codist/review@2`` 报告（也接受只读的历史记录，但历史记录会被拒）。判定只有
      :func:`codist.review_checks.gates` 一处：
      ``pass`` / ``pass-with-notes`` 可写 confirmation；``fail`` 或缺项抛
      :class:`RegistrationRefused`，且把 findings 作为 P2/P3 债登记进
      ``reviews/P2-DEBT.json``（fail / 缺项只能登记为债，不得注册）。
      ``review`` 缺省时按 ``reviews/<id>.rev<rev>.review.json`` 找；找不到就沿用
      历史直签调用面（T05 的 ``prd confirm`` 兼容路径）。**``resign=True`` 时整条
      注册门不适用**：resign 不注册新版本，注册门（AC-156）跳过，但函数入口的身份/
      授权校验照旧执行；
    - 只重算 ``requirements + acceptance``，要求正文机器块逐字不变；
    - 已有摘要与重算值不符且**没有** ``resign=True`` → :class:`ConfirmationMismatch`，
      不写盘（首次签名与升版重签是两条不同的路，默认不替人做决定）；
    - ``resign=True`` **且**已有摘要不符（REQ-111）：新签名覆盖 ``confirmation``，
      旧签名的 ``digest`` + ``at`` 经 ``record(block, superseded, digest)`` 交给调用方
      **先写进账本历史**，然后才落盘——写账本失败时文件不变，不会出现「签名换了但
      历史丢了」；已经同摘要的重放走幂等分支（字节不变、不产生事件）；
    - 原子替换，失败时原文件不变。
    """
    problems = signature_problems(by, authorization)
    if problems:
        raise IdentityError(problems)
    target = Path(path)
    raw = target.read_bytes()
    text = raw.decode("utf-8")
    block, findings = parse_document(text)
    if block is None or findings:
        raise ValueError("PRD 机器块不可用；先跑 codist.prd check --stage list")
    digest = confirmation_hash(block)
    existing = block.get("confirmation")
    superseded: dict[str, str] | None = None
    if isinstance(existing, dict):
        stored = existing.get("digest")
        if stored == digest:
            return {
                "ok": True,
                "already": True,
                "digest": digest,
                "prd_hash": prd_hash(block),
                "prd_id": block.get("prd_id"),
                "revision": block.get("revision"),
                "wrote": False,
                "superseded": None,
                "registration": None,
                "debt": [],
            }
        if not resign:
            raise ConfirmationMismatch(
                stored if isinstance(stored, str) else None, digest
            )
        superseded = _superseded_signature(existing)
        if record is not None:
            # 账本先写：旧签名是唯一一份历史，先落账再改文件，失败时文件不动。
            record(block, superseded, digest)
    elif resign:
        raise ValueError(
            "--resign 需要已有 confirmation：这是首次签名，用 ``prd confirm``；"
            "升版后摘要不符时才用 ``prd confirm --resign``"
        )

    # ---------------- 注册门（一处判定：review_checks#gates） ----------------
    registration: dict[str, Any] | None = None
    debt: list[dict[str, Any]] = []
    # ``resign`` 不注册新版本（REQ-111）：它只重算摘要、写新签名，把旧签名
    # （digest/at）送进 ``prd.resigned`` 历史。AC-156 约束的对象是**注册**，
    # 所以升版重签不适用注册门——这里显式跳过 ``review_checks#gates``。
    # 跳过的是注册门，不是身份门：``signature_problems`` 已在函数入口照旧执行，
    # operator 授权/越权校验仍然生效，不得借这条捷径放宽。
    if not resign:
        from . import review_checks, review_debt

        gate_root = Path(root) if root is not None else _discover_root(target)
        review_value = review if review is not None else _discover_review(
            gate_root, block.get("prd_id"), block.get("revision")
        )
        # 待签对象的**实际**绑定：路径、字节、独立 scope（PRD 的 REQ/AC 集合）。
        try:
            relative = target.resolve().relative_to(gate_root.resolve()).as_posix()
        except ValueError:
            relative = target.name
        requirements = [
            item.get("req_id") for item in block.get("requirements") or []
            if isinstance(item, dict) and isinstance(item.get("req_id"), str)
        ]
        acceptance = [
            item.get("ac_id") for item in block.get("acceptance") or []
            if isinstance(item, dict) and isinstance(item.get("ac_id"), str)
        ]
        artifact = {
            "kind": "prd",
            "id": block.get("prd_id"),
            "rev": block.get("revision"),
            "label": target.name,
            "path": relative,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes_len": len(raw),
            "scope": {"anchors": [], "req_refs": requirements,
                      "ac_refs": acceptance, "tasks": []},
        }
        # 注册门无条件判：即使没有报告，表里的未清 P0/P1 与形状问题也必须挡住签署。
        # 没有 ``reviews/`` 的纯 T05 直签夹具根按 legacy 兼容（没有可核评审事实可比），
        # 但只要该根是 review-aware（存在 reviews/ 目录），缺报告就是“缺项”，拒绝。
        review_aware = (gate_root / "reviews").is_dir() or bool(review_checks.document_policy_findings(gate_root, "prd", at))
        if review_value is not None:
            verdict = review_checks.gates(
                gate_root, report=review_value, artifact=artifact,
                owner=owner, due=due, now=at,
            )["registration"]
            registration = verdict
            if verdict["debt"]:
                try:
                    debt = review_debt.add_rows(gate_root, verdict["debt"])
                except ValueError as exc:
                    raise RegistrationRefused(
                        verdict["findings"] + [{
                            "code": "E_REVIEW_DEBT_SHAPE", "severity": "block",
                            "path": "/debt", "message": f"债务条目写不进共享表：{exc}",
                        }],
                        [],
                    ) from exc
            if verdict["verdict"] == "fail":
                raise RegistrationRefused(verdict["findings"], debt)
        elif review_aware:
            raise RegistrationRefused([{
                "code": "E_FIELD_MISSING", "severity": "block", "path": "/review",
                "message": (
                    "review-aware 根里没有本次对象的评审记录：缺项只能登记为债，"
                    "不得注册（AC-156/c4）"
                ),
            }], [])
        else:
            # 纯 T05 直签调用面（没有 reviews/ 目录）：没有可核评审事实，保持旧路径；
            # 但**只要**共享债表有未清 P0/P1 或形状问题，仍必须拒绝。
            table = review_checks.gates(gate_root)["registration"]
            registration = table
            blocking = [
                item for item in table["findings"]
                if item["code"] in ("E_MILESTONE_NOT_READY", "E_REVIEW_DEBT_SHAPE")
            ]
            if blocking:
                raise RegistrationRefused(blocking, [])

    updated = dict(block)
    confirmation: dict[str, Any] = {"by": by, "at": at, "digest": digest}
    if authorization is not None:
        confirmation["authorization"] = authorization
    updated["confirmation"] = confirmation
    new_text = _replace_machine_block(text, updated)
    new_block, new_findings = parse_document(new_text)
    if new_block is None or new_findings:
        raise ValueError("写入后的机器块不可解析；拒绝落盘")
    if prd_hash(new_block) != prd_hash(block):
        raise ValueError("写 confirmation 改变了 prd_hash；拒绝落盘")

    temp = target.with_name(target.name + ".tmp")
    temp.write_bytes(new_text.encode("utf-8"))
    os.replace(temp, target)
    return {
        "ok": True,
        "already": False,
        "digest": digest,
        "prd_hash": prd_hash(new_block),
        "prd_id": new_block.get("prd_id"),
        "revision": new_block.get("revision"),
        "wrote": True,
        "superseded": superseded,
        "registration": registration,
        "debt": debt,
    }


def check_registry(
    block: dict[str, Any],
    entries: Iterable[dict[str, Any]],
    findings: list[dict[str, str]],
    *,
    ledger_events: Iterable[dict[str, Any]] | None = None,
    artifact_dir: str | Path | None = None,
) -> None:
    """版本唯一性与一致性：同版本不许改写，首版必须是 1。"""
    prd_id = block.get("prd_id")
    revision = block.get("revision")
    if not isinstance(prd_id, str) or not is_int(revision):
        return
    mine = [
        entry
        for entry in entries
        if isinstance(entry, dict) and entry.get("prd_id") == prd_id
    ]
    versions = [entry["revision"] for entry in mine if is_int(entry.get("revision"))]
    ledger = _ledger_index(ledger_events, prd_id)

    if not versions:
        _check_first(prd_id, revision, ledger, findings)
        return

    stored = next(
        (entry for entry in mine if entry.get("revision") == revision), None
    )
    if stored is not None:
        if stored.get("prd_hash") != prd_hash(block):
            add(
                findings,
                "E_REVISION_REWRITTEN",
                "/revision",
                f"{prd_id} rev{revision} 已登记，但机器块内容哈希不同；同版本不许改写",
            )
            return
        _check_registered_pair(prd_id, revision, stored, ledger, artifact_dir, findings)
        return

    _check_next_revision(prd_id, revision, versions, ledger, findings)


def _check_first(
    prd_id: str,
    revision: int,
    ledger: dict[int, dict[str, Any]] | None,
    findings: list[dict[str, str]],
) -> None:
    if ledger is not None and revision in ledger:
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "账本已注册该版本，但 registry 缺条目；跑 prd register 重建索引",
        )
    elif revision != 1:
        add(
            findings,
            "E_REVISION_NOT_MONOTONIC",
            "/revision",
            "首次注册必须是 revision 1",
        )


def _check_next_revision(
    prd_id: str,
    revision: int,
    versions: list[int],
    ledger: dict[int, dict[str, Any]] | None,
    findings: list[dict[str, str]],
) -> None:
    if ledger is not None and revision in ledger:
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "账本已注册该版本，但 registry 缺条目；跑 prd register 重建索引",
        )
        return
    known = versions + (list(ledger) if ledger else [])
    max_revision = max(known)
    if revision != max_revision + 1:
        add(
            findings,
            "E_REVISION_NOT_MONOTONIC",
            "/revision",
            f"revision 必须是 {max_revision + 1}（已知最大版本 {max_revision}）",
        )


def _ledger_index(
    events: Iterable[dict[str, Any]] | None, prd_id: str
) -> dict[int, dict[str, Any]] | None:
    if events is None:
        return None
    index: dict[int, dict[str, Any]] = {}
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "prd.registered":
            continue
        body = event.get("payload")
        if not isinstance(body, dict) or body.get("prd_id") != prd_id:
            continue
        revision = body.get("revision")
        if is_int(revision):
            index[revision] = body
    return index


def _check_registered_pair(
    prd_id: str,
    revision: int,
    entry: dict[str, Any],
    ledger: dict[int, dict[str, Any]] | None,
    artifact_dir: str | Path | None,
    findings: list[dict[str, str]],
) -> None:
    if ledger is not None:
        _check_ledger_pair(revision, entry, ledger, findings)
    if artifact_dir is not None:
        _check_artifact(prd_id, revision, entry, Path(artifact_dir), findings)


def _check_ledger_pair(
    revision: int,
    entry: dict[str, Any],
    ledger: dict[int, dict[str, Any]],
    findings: list[dict[str, str]],
) -> None:
    body = ledger.get(revision)
    if body is None:
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "registry 已登记，但账本没有对应的 prd.registered 事件",
        )
    elif (
        body.get("prd_hash") != entry.get("prd_hash")
        or body.get("digest") != entry.get("digest")
    ):
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            "registry 与账本事件的 prd_hash / digest 不一致",
        )


def _check_artifact(
    prd_id: str,
    revision: int,
    entry: dict[str, Any],
    artifact_dir: Path,
    findings: list[dict[str, str]],
) -> None:
    path = artifact_dir / f"{prd_id}.rev{revision}.json"
    if not path.exists():
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            f"注册产物 {path.name} 缺失；跑 prd register 重建",
        )
        return
    try:
        artifact = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            f"注册产物 {path.name} 不是合法 JSON",
        )
        return
    if (
        artifact.get("prd_hash") != entry.get("prd_hash")
        or artifact.get("digest") != entry.get("digest")
    ):
        add(
            findings,
            "E_REGISTRY_MISMATCH",
            "/revision",
            f"注册产物 {path.name} 与 registry 的 prd_hash / digest 不一致",
        )
