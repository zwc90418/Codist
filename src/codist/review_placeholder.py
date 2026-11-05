"""评审占位 `codist/placeholder@1` 与注册门 helper（REQ-100 / AC-122）。

制品注册时若尚未评审，必须落一条**可枚举**的占位记录：

    reviews/<artifact_id>.rev<rev>.placeholder.json
    {schema: "codist/placeholder@1",
     artifact: {kind, id, rev, hash},
     reason, target_milestone, prompt, created_by, at}

注册门只判「**占位或评审记录**二者之一存在且形状合法」，**不判评审质量**：

- 占位：本模块 :func:`validate_placeholder`；
- 评审记录：``reviews/<artifact_id>.rev<rev>.review.json``（M1–M3 已有这个形状，
  ``artifact{kind,id,rev,hash}`` 必须与本次注册一致；不符即 ``E_REVIEW_RECORD_STALE``，
  不能拿旧版本的评审记录冒充本版本的）。

提示词是**固定模板**（:data:`PROMPT_TEMPLATE`）：``show`` 打到 stdout 返回当前会话，
``wake`` 额外写一条 ``kind=review`` / ``affects_current=true`` 的 note 唤醒督导。
**不新增 DSH 发送、不新开 DSH 会话。**
"""

from __future__ import annotations

import argparse
import json
import sys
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


def require_record(
    root: str | Path,
    *,
    kind: str,
    artifact_id: str,
    revision: int,
    digest: str,
) -> list[dict[str, str]]:
    """注册门 helper：占位或评审记录二者之一必须存在且指向本次注册。"""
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
    review = load_review(root, artifact_id, revision)
    if review is not None:
        artifact = review.get("artifact")
        if not isinstance(artifact, dict):
            return [finding("E_REVIEW_RECORD_STALE", "/artifact",
                            f"{review_file.name} 缺 artifact{{kind,id,rev,hash}}，不能当评审结论")]
        mismatch = [key for key in sorted(ARTIFACT_KEYS) if artifact.get(key) != expect.get(key)]
        if mismatch:
            return [finding(
                "E_REVIEW_RECORD_STALE", "/artifact",
                f"{review_file.name} 的 {mismatch} 与本次注册不一致；补本版本的评审或占位",
            )]
        return []
    if review_file.exists():
        return [finding("E_REVIEW_RECORD_STALE", "/artifact",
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

