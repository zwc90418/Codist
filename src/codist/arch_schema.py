"""ARCH 机器块：结构与标识校验（REQ-82/85 的最小实现）。

只做声明面：块在哪、必填键齐不齐、标识是否合法。语义（映射、证据、驱动）
由 ``arch_model`` / ``arch_evidence`` / ``arch_drivers`` 各自判。

schema 版本（``codist/arch@2``）：

- ``@2`` 是当前可注册版本：``prd`` 必填，形状 ``{id,rev,hash}``；
  hash 必须是 ``prd/REGISTRY.json`` 里同一 ``(id, rev)`` 登记的 ``prd_hash``，
  且该 rev 必须是该 PRD 已登记的最新版本（由 :func:`check_prd` 判；本模块不读盘，
  registry 条目由 ``arch_evidence`` 读入后传入）。
- ``@1`` 只读兼容：历史块经 :func:`validate_read` 读，不报 schema 错；
  不得用于新注册 —— ``arch check`` / ``arch register`` 走 :func:`validate`，
  对 ``@1`` 报 ``E_ARCH_SCHEMA``。
- 其余版本（含 ``@3``）一律拒绝。
"""

from __future__ import annotations

import json
import re
from typing import Any

from .canonical import content_hash

SCHEMA = "codist/arch@2"
#: 只读兼容的历史 schema；只给 :func:`validate_read`，不允许新注册。
LEGACY_SCHEMAS = frozenset({"codist/arch@1"})
BLOCK = re.compile(r"```codist-arch\s*\n(.*?)\n```", re.S)
BASE_REQUIRED = ("schema", "arch_id", "revision", "title", "components", "layers", "modules",
                 "drivers", "adrs")
REQUIRED = BASE_REQUIRED + ("prd",)
ID = re.compile(r"ARCH-\d{4}")
PRD_ID = re.compile(r"PRD-\d{4}")
HASH = re.compile(r"[0-9a-f]{64}")
PRD_KEYS = ("id", "rev", "hash")


def finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def parse(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    matches = BLOCK.findall(text)
    if not matches:
        return None, [finding("E_ARCH_BLOCK_MISSING", "/", "没有 codist-arch 机器块")]
    if len(matches) > 1:
        return None, [finding("E_ARCH_BLOCK_DUPLICATE", "/", "机器块只能有一个")]
    try:
        block = json.loads(matches[0])
    except json.JSONDecodeError as exc:
        return None, [finding("E_ARCH_BLOCK_JSON", "/", f"机器块不是合法 JSON：{exc.msg}")]
    if not isinstance(block, dict):
        return None, [finding("E_ARCH_BLOCK_JSON", "/", "机器块必须是对象")]
    return block, []


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def check_prd_shape(block: dict[str, Any]) -> list[dict[str, str]]:
    """``@2`` 的 ``prd`` 形状：恰好 ``{id,rev,hash}``。"""
    findings: list[dict[str, str]] = []
    prd = block.get("prd")
    if not isinstance(prd, dict):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd", "prd 必须是 {id,rev,hash} 对象"))
        return findings
    extra = sorted(set(prd) - set(PRD_KEYS))
    if extra:
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd", f"prd 只允许 id/rev/hash，多了 {extra}"))
    for key in PRD_KEYS:
        if key not in prd:
            findings.append(finding("E_ARCH_PRD_SHAPE", f"/prd/{key}", f"prd 缺少 {key}"))
    prd_id = prd.get("id")
    if "id" in prd and (not isinstance(prd_id, str) or not PRD_ID.fullmatch(prd_id)):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd/id", "prd.id 必须是 PRD-0001 形式"))
    rev = prd.get("rev")
    if "rev" in prd and (not _is_int(rev) or rev < 1):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd/rev", "prd.rev 必须是正整数"))
    digest = prd.get("hash")
    if "hash" in prd and (not isinstance(digest, str) or not HASH.fullmatch(digest)):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd/hash", "prd.hash 必须是 64 位小写十六进制"))
    return findings


def content_digest(block: dict[str, Any]) -> str:
    """ARCH 内容 hash：``sha256(canonical(块去掉 confirmation))``（与图纸同一口径）。"""
    return content_hash({key: value for key, value in block.items() if key != "confirmation"})


def validate(block: dict[str, Any], *, allow_legacy: bool = False) -> list[dict[str, str]]:
    """当前 schema 的注册/检查校验；``allow_legacy`` 只给只读入口用。"""
    findings: list[dict[str, str]] = []
    schema = block.get("schema")
    for key in BASE_REQUIRED:
        if key not in block:
            findings.append(finding("E_ARCH_FIELD_MISSING", f"/{key}", f"缺少字段 {key}"))
    if schema == SCHEMA:
        if "prd" not in block:
            findings.append(finding("E_ARCH_FIELD_MISSING", "/prd", "缺少字段 prd"))
        else:
            findings.extend(check_prd_shape(block))
    elif schema in LEGACY_SCHEMAS:
        if allow_legacy:
            # 只读兼容：老块没有 prd，不按 @2 追加必填；其余结构仍校验。
            pass
        else:
            findings.append(finding(
                "E_ARCH_SCHEMA", "/schema",
                f"新注册必须 {SCHEMA}；{schema} 只能经 validate_read 只读",
            ))
    else:
        findings.append(finding("E_ARCH_SCHEMA", "/schema",
                                f"schema 必须是 {SCHEMA}（{sorted(LEGACY_SCHEMAS)} 只读兼容）"))
    arch_id = block.get("arch_id")
    if not isinstance(arch_id, str) or not ID.fullmatch(arch_id):
        findings.append(finding("E_ARCH_ID", "/arch_id", "arch_id 必须是 ARCH-0001 形式"))
    revision = block.get("revision")
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        findings.append(finding("E_ARCH_REVISION", "/revision", "revision 必须是正整数"))
    for key in ("components", "layers", "modules", "drivers", "adrs"):
        if key in block and not isinstance(block[key], list):
            findings.append(finding("E_ARCH_TYPE", f"/{key}", f"{key} 必须是数组"))
    return findings


def validate_read(block: dict[str, Any]) -> list[dict[str, str]]:
    """只读入口：接受 ``@1``/``@2``，不把历史 schema 当错；不校验 prd 版本。"""
    return validate(block, allow_legacy=True)


def check_prd(block: dict[str, Any], entries: list[dict[str, Any]]) -> list[dict[str, str]]:
    """按 registry 条目核对 ``prd`` pin：存在、hash 相等、且是已登记的最新 rev。"""
    if block.get("schema") != SCHEMA:
        return []
    prd = block.get("prd")
    if not isinstance(prd, dict) or check_prd_shape(block):
        return []
    prd_id = prd["id"]
    revision = prd["rev"]
    mine = [entry for entry in entries if isinstance(entry, dict)
            and entry.get("prd_id") == prd_id and _is_int(entry.get("revision"))]
    matched = [entry for entry in mine if entry.get("revision") == revision]
    if not matched:
        return [finding("E_ARCH_PRD_UNKNOWN", "/prd/id",
                        f"prd/REGISTRY.json 没有 {prd_id} rev{revision} 的登记")]
    findings: list[dict[str, str]] = []
    if matched[0].get("prd_hash") != prd["hash"]:
        findings.append(finding(
            "E_ARCH_PRD_HASH", "/prd/hash",
            f"{prd_id} rev{revision} 登记的 prd_hash 是 {matched[0].get('prd_hash')}，与 pin 不符",
        ))
    latest = max(entry["revision"] for entry in mine)
    if revision < latest:
        findings.append(finding(
            "E_ARCH_PRD_NOT_LATEST", "/prd/rev",
            f"{prd_id} 已登记到 rev{latest}；pin 必须钉最新（当前 pin rev{revision}）",
        ))
    return findings
