"""评审占位 `codist/placeholder@1` 与注册门 helper（REQ-100 / AC-122 / REQ-108 / AC-132）。

制品注册时若尚未评审，必须落一条**可枚举**的占位记录：

    reviews/<artifact_id>.rev<rev>.placeholder.json
    {schema: "codist/placeholder@1",
     artifact: {kind, id, rev, hash},
     reason, target_milestone, prompt, created_by, at}

注册门判「**占位或评审记录**二者之一存在且可核」：

- 占位（**未评审 → 登记为债务**的路径）：本模块 :func:`validate_placeholder`；
- 评审记录：``reviews/<artifact_id>.rev<rev>.review.json``。``artifact{kind,id,rev,hash}``
  必须与本次注册一致（不符即 ``E_REVIEW_RECORD_STALE``），**且**必须含四项可核事实
  （REQ-108 / AC-132）::

      conclusion   pass | pass-with-notes | fail
      reviewer     身份（id/by）**且**有独立性声明
      at           带时区的 ISO-8601 评审时点
      scope        被评对象的 REQ/AC 范围摘要（非空对象或字符串）

  四项可写在记录顶层，也可写在 ``review`` 子对象里（历史记录把结论/时点/范围放在
  ``review`` 下）；缺任一项 → ``E_REVIEW_RECORD_INCOMPLETE``，``at`` 不带时区 →
  ``E_REVIEW_TIMESTAMP``。**只有 ``conclusion == "pass"`` 的记录可作放行依据**；
  ``pass-with-notes`` / ``fail`` 只能登记为债务（``E_REVIEW_NOT_PASSING``），不得放行
  （REQ-108 的原文是「结论不是 pass 的记录不得作为放行依据」）。

判据只有这一份：PRD / ARCH / 图纸 / 里程碑四个注册门都走 :func:`require_record`。

提示词是**固定模板**（:data:`PROMPT_TEMPLATE`）：``show`` 打到 stdout 返回当前会话，
``wake`` 额外写一条 ``kind=review`` / ``affects_current=true`` 的 note 唤醒督导。
**不新增 DSH 发送、不新开 DSH 会话。**
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from . import note as note_module

SCHEMA = "codist/placeholder@1"
DIR = "reviews"
#: 制品类型闭集（与 ledger 的 object.kind 口径一致）。
KINDS = ("prd", "arch", "milestones", "drawing")
LABELS = {"prd": "PRD", "arch": "ARCH", "milestones": "里程碑计划", "drawing": "图纸"}
CREATORS = frozenset({"operator", "supervisor"})
PLACEHOLDER_KEYS = frozenset(
    {"schema", "artifact", "reason", "target_milestone", "prompt", "created_by", "at"}
)
ARTIFACT_KEYS = frozenset({"kind", "id", "rev", "hash"})
#: 评审结论闭集（REQ-108 rev30）：pass 与 pass-with-notes 可放行；
#: pass-with-notes 只允许在没有任何未关闭 P0/P1 时放行，P2/P3 记收口债。
CONCLUSIONS = ("pass", "pass-with-notes", "fail")
RELEASING_CONCLUSIONS = frozenset({"pass", "pass-with-notes"})
#: 四项可核事实（REQ-108 / AC-132）。
REVIEW_FACTS = ("conclusion", "reviewer", "at", "scope")
#: 独立性声明可接受的取值键（身份之后还要声明“我不站在作者一边”）。
INDEPENDENCE_KEYS = ("independence_declared", "independent")
#: ``scope`` 里认作“被评对象的 REQ/AC 范围摘要”的键。
SCOPE_KEYS = frozenset(
    {"requirements", "acceptance", "req_refs", "ac_refs", "artifacts", "summary", "refs"}
)
PROMPT_TEMPLATE = (
    "此处待开发：{label} {artifact_id} rev{rev} 尚未评审。当前为占位，需要一次人工评审，"
    "由督导组织；评审结论落 reviews/{artifact_id}.rev{rev}.review.json，或在后续里程碑"
    "由机器化评审替代。"
)


def finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def prompt_for(kind: str, artifact_id: str, revision: int) -> str:
    """固定提示词；``kind`` 决定标签，其余按制品标识替换。"""
    label = LABELS.get(kind, kind)
    return PROMPT_TEMPLATE.format(label=label, artifact_id=artifact_id, rev=revision)


def placeholder_path(root: str | Path, artifact_id: str, revision: int) -> Path:
    return Path(root) / DIR / f"{artifact_id}.rev{revision}.placeholder.json"


def review_path(root: str | Path, artifact_id: str, revision: int) -> Path:
    return Path(root) / DIR / f"{artifact_id}.rev{revision}.review.json"


def artifact_hash(kind: str, block: dict[str, Any]) -> str:
    """制品的注册 hash：与各自注册门同一口径（arch 去 confirmation / drawing 同 / prd 去 confirmation）。"""
    if kind == "arch":
        from .arch_schema import content_digest
        return content_digest(block)
    if kind == "drawing":
        from .drawing_schema import drawing_hash
        return drawing_hash(block)
    if kind == "milestones":
        from .canonical import content_hash
        return content_hash(block)
    from .canonical import prd_hash
    return prd_hash(block)


def make_placeholder(
    kind: str,
    artifact_id: str,
    revision: int,
    digest: str,
    *,
    reason: str,
    target_milestone: str,
    created_by: str,
    at: str,
) -> dict[str, Any]:
    """构造一条占位（提示词由模板派生，不许手写）。"""
    return {
        "schema": SCHEMA,
        "artifact": {"kind": kind, "id": artifact_id, "rev": revision, "hash": digest},
        "reason": reason,
        "target_milestone": target_milestone,
        "prompt": prompt_for(kind, artifact_id, revision),
        "created_by": created_by,
        "at": at,
    }


def validate_placeholder(
    data: Any, *, expect: dict[str, Any] | None = None
) -> list[dict[str, str]]:
    """占位的形状校验；``expect`` 给出本次注册的 ``{kind,id,rev,hash}``。"""
    findings: list[dict[str, str]] = []
    if not isinstance(data, dict):
        return [finding("E_PLACEHOLDER_SHAPE", "/", "占位必须是 JSON 对象")]
    missing = sorted(PLACEHOLDER_KEYS - set(data))
    extra = sorted(set(data) - PLACEHOLDER_KEYS)
    if missing or extra:
        findings.append(finding("E_PLACEHOLDER_SHAPE", "/",
                                f"占位字段不匹配：缺 {missing}，多 {extra}"))
    if data.get("schema") != SCHEMA:
        findings.append(finding("E_PLACEHOLDER_SHAPE", "/schema",
                                f"schema 必须是 {SCHEMA}"))
    artifact = data.get("artifact")
    if not isinstance(artifact, dict):
        findings.append(finding("E_PLACEHOLDER_SHAPE", "/artifact",
                                "artifact 必须是 {kind,id,rev,hash}"))
    else:
        if set(artifact) != ARTIFACT_KEYS:
            findings.append(finding("E_PLACEHOLDER_SHAPE", "/artifact",
                                    f"artifact 只允许 {sorted(ARTIFACT_KEYS)}"))
        kind = artifact.get("kind")
        if not isinstance(kind, str) or kind not in KINDS:
            findings.append(finding("E_PLACEHOLDER_SHAPE", "/artifact/kind",
                                    f"kind 必须是 {list(KINDS)} 之一"))
        revision = artifact.get("rev")
        if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
            findings.append(finding("E_PLACEHOLDER_SHAPE", "/artifact/rev",
                                    "rev 必须是正整数"))
        digest = artifact.get("hash")
        if not isinstance(digest, str) or len(digest) != 64 or any(
            char not in "0123456789abcdef" for char in digest
        ):
            findings.append(finding("E_PLACEHOLDER_SHAPE", "/artifact/hash",
                                    "hash 必须是 64 位小写十六进制"))
        if expect:
            for key in sorted(ARTIFACT_KEYS):
                if expect.get(key) != artifact.get(key):
                    findings.append(finding(
                        "E_PLACEHOLDER_SHAPE", f"/artifact/{key}",
                        f"占位指向 {key}={artifact.get(key)!r}，本次注册是 {expect.get(key)!r}",
                    ))
    for key in ("reason", "target_milestone"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            findings.append(finding("E_PLACEHOLDER_SHAPE", f"/{key}", f"{key} 必须是非空字符串"))
    created_by = data.get("created_by")
    if not isinstance(created_by, str) or created_by not in CREATORS:
        findings.append(finding("E_PLACEHOLDER_CREATOR", "/created_by",
                                f"created_by 必须是 {sorted(CREATORS)} 之一"))
    if isinstance(artifact, dict) and isinstance(artifact.get("kind"), str):
        expected_prompt = prompt_for(artifact["kind"], str(artifact.get("id")),
                                     artifact.get("rev") if isinstance(artifact.get("rev"), int) else 0)
        if data.get("prompt") != expected_prompt:
            findings.append(finding(
                "E_PLACEHOLDER_SHAPE", "/prompt",
                "prompt 必须逐字节等于固定模板（用 make_placeholder 生成，不要手写）",
            ))
    if not isinstance(data.get("at"), str) or not data["at"].strip():
        findings.append(finding("E_PLACEHOLDER_SHAPE", "/at", "at 必须是非空字符串"))
    return findings


def load_placeholder(root: str | Path, artifact_id: str, revision: int) -> dict[str, Any] | None:
    path = placeholder_path(root, artifact_id, revision)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


def load_review(root: str | Path, artifact_id: str, revision: int) -> dict[str, Any] | None:
    path = review_path(root, artifact_id, revision)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


def review_facts(data: Any) -> dict[str, Any]:
    """把四项事实从记录顶层或 ``review`` 子对象里取出来（顶层优先，缺了再看子对象）。"""
    if not isinstance(data, dict):
        return {}
    nested = data.get("review")
    facts: dict[str, Any] = {}
    for key in REVIEW_FACTS:
        if key in data:
            facts[key] = data[key]
        elif isinstance(nested, dict) and key in nested:
            facts[key] = nested[key]
    return facts


def _timezone_stamp(value: Any) -> str | None:
    """`at` 可解析且带时区时返回空串，否则返回原因（没有时区就无法与注册时刻比较）。"""
    if not isinstance(value, str) or not value.strip():
        return "at 必须是非空的 ISO-8601 时点"
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return f"at={value!r} 不是可解析的 ISO-8601 时点"
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return f"at={value!r} 不带时区：没有时区就无法与注册时刻比较，判不了即拒"
    return ""


def reviewer_problem(value: Any) -> str:
    """``reviewer`` 必须是“身份 + 独立性声明”，只写一个名字不算可核。"""
    if isinstance(value, str):
        return "reviewer 只写了名字，缺独立性声明（身份与独立性是两项事实）"
    if not isinstance(value, dict):
        return "reviewer 必须是含身份与独立性声明的对象"
    identity = next(
        (value.get(key) for key in ("id", "by", "name")
         if isinstance(value.get(key), str) and value.get(key).strip()),
        None,
    )
    if identity is None:
        return "reviewer 缺身份（id / by 必须有一个非空字符串）"
    declared = any(value.get(key) is True for key in INDEPENDENCE_KEYS)
    role = value.get("role")
    if not declared and not (isinstance(role, str) and "independent" in role.lower()):
        return "reviewer 缺独立性声明（independence_declared: true 或 role: independent-reviewer）"
    return ""


def scope_problem(value: Any) -> str:
    """``scope`` 是被评对象的 REQ/AC 范围摘要：空对象/空串都不算。"""
    if isinstance(value, str):
        return "" if value.strip() else "scope 不能是空字符串"
    if not isinstance(value, dict):
        return "scope 必须是对象（REQ/AC 范围摘要）或非空字符串"
    if not value:
        return "scope 是空对象：必须写清被评对象的 REQ/AC 范围"
    for key in SCOPE_KEYS:
        item = value.get(key)
        if isinstance(item, str) and item.strip():
            return ""
        if isinstance(item, (list, tuple)) and item:
            return ""
    return f"scope 至少要有一项非空的 {sorted(SCOPE_KEYS)}（或通用摘要）"


def validate_review_record(
    data: Any, *, expect: dict[str, Any] | None = None
) -> list[dict[str, str]]:
    """评审记录的可核性判定（REQ-108 / AC-132）；空列表表示可作放行依据。

    ``expect`` 给出本次注册的 ``{kind,id,rev,hash}``：不一致即 ``E_REVIEW_RECORD_STALE``。
    断言面是退出码/拒绝码，不依赖文案：三个码分别是
    ``E_REVIEW_RECORD_INCOMPLETE``（四项不全）/ ``E_REVIEW_TIMESTAMP``（时点判不了）/
    ``E_REVIEW_NOT_PASSING``（结论不是 pass，只能登记为债务）。
    """
    findings: list[dict[str, str]] = []
    if not isinstance(data, dict):
        return [finding("E_REVIEW_RECORD_INCOMPLETE", "/", "评审记录必须是 JSON 对象")]
    schema = data.get("schema")
    if not isinstance(schema, str) or "review" not in schema:
        findings.append(finding(
            "E_REVIEW_RECORD_INCOMPLETE", "/schema",
            f"schema 必须是评审记录（*review@1），实际 {schema!r}",
        ))
    artifact = data.get("artifact")
    if not isinstance(artifact, dict) or set(artifact) != ARTIFACT_KEYS:
        findings.append(finding(
            "E_REVIEW_RECORD_INCOMPLETE", "/artifact",
            f"artifact 必须恰好是 {sorted(ARTIFACT_KEYS)}",
        ))
    elif expect:
        mismatch = [key for key in sorted(ARTIFACT_KEYS) if artifact.get(key) != expect.get(key)]
        if mismatch:
            findings.append(finding(
                "E_REVIEW_RECORD_STALE", "/artifact",
                f"记录指向的 {mismatch} 与本次注册不一致；补本版本的评审或占位",
            ))
    facts = review_facts(data)
    missing = [key for key in REVIEW_FACTS if key not in facts]
    if missing:
        findings.append(finding(
            "E_REVIEW_RECORD_INCOMPLETE", "/",
            f"评审记录缺 {missing}：四项（conclusion/reviewer/at/scope）缺一不可核，不能放行",
        ))
    conclusion = facts.get("conclusion")
    if "conclusion" in facts and conclusion not in CONCLUSIONS:
        findings.append(finding(
            "E_REVIEW_RECORD_INCOMPLETE", "/conclusion",
            f"conclusion 必须是 {list(CONCLUSIONS)} 之一，实际 {conclusion!r}",
        ))
    if "reviewer" in facts:
        problem = reviewer_problem(facts["reviewer"])
        if problem:
            findings.append(finding("E_REVIEW_RECORD_INCOMPLETE", "/reviewer", problem))
    if "at" in facts:
        problem = _timezone_stamp(facts["at"])
        if problem:
            findings.append(finding("E_REVIEW_TIMESTAMP", "/at", problem))
    if "scope" in facts:
        problem = scope_problem(facts["scope"])
        if problem:
            findings.append(finding("E_REVIEW_RECORD_INCOMPLETE", "/scope", problem))
    if not findings and conclusion not in RELEASING_CONCLUSIONS:
        findings.append(finding(
            "E_REVIEW_NOT_PASSING", "/conclusion",
            f"conclusion={conclusion!r}：只有 pass 可作放行依据，"
            "这份记录只能登记为债务（review.debt_row 可生成债务条目）",
        ))
    elif not findings and conclusion == "pass-with-notes":
        blocking = _open_blocking_issue(data)
        if blocking is not None:
            findings.append(finding(
                "E_REVIEW_NOT_PASSING", "/conclusion",
                f"pass-with-notes 仍有未关闭的 {blocking.get('severity')}"
                f"（{blocking.get('id')}）；P0/P1 未清不得放行，P2/P3 才能记收口债",
            ))
    return findings


def _open_blocking_issue(data: Any) -> dict[str, Any] | None:
    """``pass-with-notes`` 的放行条件：没有任何未关闭的 P0/P1（REQ-108 rev30）。"""
    issues = data.get("issues") if isinstance(data, dict) else None
    for item in issues if isinstance(issues, list) else []:
        if not isinstance(item, dict):
            continue
        if item.get("severity") in ("p0", "p1") and item.get("status") not in (
            "resolved", "closed", "waived",
        ):
            return item
    return None


def is_releasing(data: Any, *, expect: dict[str, Any] | None = None) -> bool:
    """这份评审记录能否作为放行依据（四项齐全且结论为 pass）。"""
    return not validate_review_record(data, expect=expect)


def debt_row(
    kind: str,
    artifact_id: str,
    revision: int,
    digest: str,
    *,
    conclusion: str,
    reviewer: str,
    at: str,
    owner: str,
    due: str,
    target_milestone: str,
    reason: str = "",
) -> dict[str, Any]:
    """把一份不可放行的评审记录落成 ``codist/review-debt@1`` 条目（形状同 review_debt）。"""
    note = reason.strip() or (
        f"评审结论是 {conclusion}（reviewer={reviewer}, at={at}）；"
        "记录不得作为放行依据，只能登记为债务"
    )
    return {
        "artifact": {"kind": kind, "id": artifact_id, "rev": revision, "hash": digest},
        "status": "reviewed",
        "owner": owner,
        "due": due,
        "target_milestone": target_milestone,
        "reason": note,
    }


def require_record(
    root: str | Path,
    *,
    kind: str,
    artifact_id: str,
    revision: int,
    digest: str,
    review_snapshot: tuple[bool, Any] | None = None,
) -> list[dict[str, str]]:
    """注册门 helper：占位或**可核的**评审记录二者之一必须存在且指向本次注册。

    占位 = 未评审，登记为债务后放行（REQ-100 的既有口径）；评审记录要放行必须四项齐全
    且 ``conclusion == "pass"``（REQ-108 / AC-132）。两者都没有、或记录不可核，一律拒。
    """
    expect = {"kind": kind, "id": artifact_id, "rev": revision, "hash": digest}
    placeholder_file = placeholder_path(root, artifact_id, revision)
    review_file = review_path(root, artifact_id, revision)
    placeholder = load_placeholder(root, artifact_id, revision)
    if placeholder is not None:
        findings = validate_placeholder(placeholder, expect=expect)
        if not findings:
            return []
        return findings
    if placeholder_file.exists():
        return [finding("E_PLACEHOLDER_SHAPE", "/",
                        f"{placeholder_file.name} 不是合法 JSON 对象")]
    review_present, review = review_snapshot or (review_file.exists(), load_review(root, artifact_id, revision))
    if review is not None: return validate_review_record(review, expect=expect)
    if review_present:
        return [finding("E_REVIEW_RECORD_INCOMPLETE", "/",
                        f"{review_file.name} 不是合法 JSON 对象，不能当评审结论")]
    return [finding(
        "E_PLACEHOLDER_MISSING", "/",
        f"{artifact_id} rev{revision} 既没有占位（{placeholder_file.name}）"
        f"也没有评审记录（{review_file.name}）：注册前必须落一条",
    )]


def write_placeholder(root: str | Path, data: dict[str, Any]) -> Path:
    """原子写占位（UTF-8 + LF，键排序）。"""
    artifact = data["artifact"]
    path = placeholder_path(root, artifact["id"], artifact["rev"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")
    return path


def wake(
    root: str | Path,
    *,
    kind: str,
    artifact_id: str,
    revision: int,
    at: str,
    note_id: str | None = None,
) -> tuple[str, Path]:
    """把提示词写进一条 ``kind=review`` 的 note（唤醒当前会话），返回 ``(prompt, note 路径)``。"""
    prompt = prompt_for(kind, artifact_id, revision)
    identifier = note_id or note_module.new_note_id(at)
    note = note_module.Note(identifier, at, "review", True, prompt)
    return prompt, note_module.post(root, note)


def _artifact_from_file(path: Path) -> tuple[str, str, int] | None:
    """从制品文件认出 ``(kind,id,rev)``；只支持 arch（其余制品走占位文件路径）。"""
    from .arch_schema import parse as parse_arch

    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    block, findings = parse_arch(text)
    if block is None or findings:
        return None
    arch_id, revision = block.get("arch_id"), block.get("revision")
    if not isinstance(arch_id, str) or not isinstance(revision, int):
        return None
    return ("arch", arch_id, revision)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.review_placeholder",
                                     description="评审占位（placeholder@1）")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("show", "check", "wake"):
        command = sub.add_parser(name)
        command.add_argument("file", help="占位文件，或带 codist-arch 机器块的制品文件")
        command.add_argument("--root", default=".")
        command.add_argument("--at", default="", help="wake 用的注入时钟（ISO-8601，带时区）")
        command.add_argument("--note-id", default="")
        command.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    path = Path(args.file)
    if not path.exists():
        print(f"E_INPUT: 找不到文件：{path}", file=sys.stderr)
        return 3

    findings: list[dict[str, str]] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError):
        data = None
    if isinstance(data, dict) and data.get("schema") == SCHEMA:
        findings = validate_placeholder(data, expect=None)
        artifact = data.get("artifact") if isinstance(data.get("artifact"), dict) else {}
        kind = str(artifact.get("kind", ""))
        artifact_id = str(artifact.get("id", ""))
        revision = artifact.get("rev") if isinstance(artifact.get("rev"), int) else 0
        prompt = data.get("prompt") if isinstance(data.get("prompt"), str) else ""
    else:
        identity = _artifact_from_file(path)
        if identity is None:
            print("E_INPUT: 既不是占位（placeholder@1），也不是带 codist-arch 机器块的制品",
                  file=sys.stderr)
            return 3
        kind, artifact_id, revision = identity
        prompt = prompt_for(kind, artifact_id, revision)

    if args.command == "check":
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            findings = findings or [finding(
                "E_PLACEHOLDER_MISSING", "/",
                "这是制品不是占位：check 只校验 reviews/<id>.rev<n>.placeholder.json")]
        if args.json:
            print(json.dumps(findings, ensure_ascii=False, indent=2))
        else:
            for item in findings:
                print(f"{item['code']} {item['path']}: {item['message']}")
        return 0 if not findings else 2
    if args.command == "show":
        print(prompt)
        return 0 if not findings else 2
    if not args.at:
        print("E_INPUT: wake 需要 --at（注入时钟，ISO-8601 带时区）", file=sys.stderr)
        return 3
    prompt, note_path = wake(
        args.root,
        kind=kind,
        artifact_id=artifact_id,
        revision=revision,
        at=args.at,
        note_id=args.note_id or None,
    )
    print(prompt)
    print(f"已唤醒：{note_path.name}（kind=review, affects_current=true）")
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

