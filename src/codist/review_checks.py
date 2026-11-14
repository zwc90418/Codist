"""评审输入绑定、coverage 与 stale（REQ-129 / AC-154，DRW-0016/T09）。

**一处判定**（``review_checks#bind_inputs``）：报告声明的 ``input`` 只是**被复核的
声明**。本模块做三件事，缺一即拒：

1. **绑定字节**：``input.artifact`` 的 ``{kind,id,rev}`` 必须能在
   :mod:`codist.review_store` 里读到**已注册产物**，且 ``sha256`` / ``bytes_len``
   与当前注册字节一致；上游 ``input.pins`` 的 ``(kind,id,rev,hash)`` 必须是
   **当前**那一版；``input.rubric`` 与 ``input.materials``（材料清单哈希）必须写全。
   只绑路径不绑字节不算绑定。
2. **stale 是结论作废**：任一哈希与当前注册版本不符 → ``stale=True`` 且按
   ``E_REVIEW_RECORD_STALE``（``severity=block``）拒——**不得降级成 warning**。
3. **coverage 对 scope 逐项核**：``scope`` 的锚点 / REQ / AC / task 必须被报告
   ``coverage`` 覆盖；不用报告自己的 coverage 自证，缺 ``scope`` 直接拒（fail-closed）。

返回形状固定为::

    {"ok": bool, "stale": bool, "code": str, "findings": [...],
     "input": {...} | None, "coverage": {...} | None}

``ok`` 只在「无 findings 且不 stale」时为真。函数是纯读（不写盘、不取墙钟），
可被 ``review.py`` / ``dispatch.py`` / ``prd_registration.py`` / ``closure.py``
直接 import；CLI 层不得再写第二份判定。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from . import review_schema, review_store
from .canonical import sha256_hex

#: 本模块会返回的拒绝码（都在既有码表里登记）。
CODES = frozenset({
    "E_FIELD_MISSING",
    "E_FIELD_OUT_OF_RANGE",
    "E_REVIEW_RECORD_STALE",
    "E_TYPE_MISMATCH",
})
#: 材料 label 的“可落盘复核”后缀：材料哈希必须绑到能重新读出的字节。
_PATH_SUFFIXES = (".md", ".json", ".txt", ".yaml", ".yml")


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    """stale/缺项一律 ``severity=block``：没有 warning 出口。"""
    if code not in CODES:
        raise ValueError(f"review_checks 不许返回未登记的码：{code}")
    return review_schema.finding(code, path, message)


def _scope_view(scope: Any) -> tuple[dict[str, list[str]] | None, list[dict[str, str]]]:
    """把 ``scope`` 读成四个面；坏项拒，不能静默缩小覆盖范围。"""
    if not isinstance(scope, Mapping):
        return None, [_finding(
            "E_FIELD_MISSING", "/scope",
            "缺 scope（锚点/REQ/AC/task）：coverage 无从逐项核对；"
            "不拿报告里的 coverage 自证覆盖",
        )]
    view: dict[str, list[str]] = {}
    problems: list[dict[str, str]] = []
    for field in review_schema.COVERAGE_FIELDS:
        if field not in scope:
            view[field] = []
            continue
        items = scope[field]
        if items is None or not isinstance(items, list):
            problems.append(_finding(
                "E_TYPE_MISMATCH", f"/scope/{field}",
                f"scope.{field} 必须是字符串数组（显式 null 不是空范围，没有也写 []）",
            ))
            view[field] = []
            continue
        bad = [
            item for item in items
            if not isinstance(item, str) or not item.strip()
        ]
        if bad:
            problems.append(_finding(
                "E_TYPE_MISMATCH", f"/scope/{field}",
                f"scope.{field} 含非字符串/空项 {bad!r}：不可核范围不能静默丢弃",
            ))
        view[field] = [
            item for item in items if isinstance(item, str) and item.strip()
        ]
    return view, problems


def _coverage_view(value: Any) -> dict[str, list[str]]:
    coverage = value if isinstance(value, Mapping) else {}
    return {
        field: [
            item for item in (coverage.get(field) or []) if isinstance(item, str)
        ]
        for field in review_schema.COVERAGE_FIELDS
    }


def _stale(findings: list[dict[str, str]], path: str, message: str) -> None:
    findings.append(_finding("E_REVIEW_RECORD_STALE", path, message))


def _check_artifact(
    root: str | Path, artifact: Any, findings: list[dict[str, str]]
) -> dict[str, Any] | None:
    """制品字节绑定：读已注册产物，核 sha256 与 bytes_len。"""
    if not isinstance(artifact, Mapping):
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/artifact",
            "input.artifact 必须是 {kind,id,rev,label,sha256,bytes_len,path}",
        ))
        return None
    required = ("kind", "id", "rev", "sha256", "bytes_len")
    missing = [key for key in required if key not in artifact]
    if missing:
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/artifact",
            f"input.artifact 缺 {missing}：没有字节哈希的报告不得进入放行路径（AC-154/c1）",
        ))
        return None
    try:
        current = review_store.read_registered(
            root, artifact["kind"], artifact["id"], artifact["rev"],
        )
    except review_store.StoreError as exc:
        _stale(
            findings, exc.path,
            f"{exc.detail}；读不到已注册字节就判不了是否 stale，结论作废",
        )
        return None
    if current["sha256"] != artifact["sha256"]:
        _stale(
            findings, "/input/artifact/sha256",
            f"评审后制品字节改了：报告绑定 sha256={artifact['sha256']}，"
            f"当前 {current['label']} 是 {current['sha256']}；结论作废、必须重审（AC-154/c2）",
        )
    elif current["bytes_len"] != artifact["bytes_len"]:
        _stale(
            findings, "/input/artifact/bytes_len",
            f"报告绑定 bytes_len={artifact['bytes_len']}，当前 {current['label']} 是 "
            f"{current['bytes_len']}：同哈希不同长度不成立，按 stale 处理",
        )
    return current


def _check_pins(
    root: str | Path, pins: Any, findings: list[dict[str, str]]
) -> None:
    """上游 pin 必须是**当前**已注册的那一版：内容哈希与 rev 都要对得上。

    pin 的 ``hash`` 是 ``prd_hash`` / ``arch_hash`` / ``drawing_hash`` 这类**内容
    哈希**，不是快照文件的字节 sha256（PRD 快照是带 ``machine`` 的封套、ARCH 快照
    是 markdown）。内容哈希由 :func:`review_store.registered_content_hash` 从已注册
    字节重算，并与注册表值交叉核对。
    """
    if not isinstance(pins, list):
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/pins",
            "input.pins 必须是数组（没有上游也要写 []）",
        ))
        return
    for index, pin in enumerate(pins):
        path = f"/input/pins/{index}"
        if not isinstance(pin, Mapping):
            findings.append(_finding("E_TYPE_MISMATCH", path, "每条 pin 必须是对象"))
            continue
        missing = [key for key in ("kind", "id", "rev", "hash") if key not in pin]
        if missing:
            findings.append(_finding(
                "E_FIELD_MISSING", path,
                f"pin 缺 {missing}：上游绑定必须是 (kind,id,rev,hash)",
            ))
            continue
        latest = review_store.latest_revision(root, pin["kind"], pin["id"])
        if latest is None:
            _stale(
                findings, path,
                f"pin 指向的 {pin['kind']} {pin['id']} 没有已注册版本："
                "上游事实不存在，评审输入不成立",
            )
            continue
        if pin["rev"] != latest:
            _stale(
                findings, path,
                f"pin 钉的是 {pin['id']} rev{pin['rev']}，当前注册版本是 rev{latest}："
                "上游已升版，结论作废（AC-154/c2）",
            )
            continue
        try:
            content_hash = review_store.registered_content_hash(
                root, pin["kind"], pin["id"], pin["rev"],
            )
        except review_store.StoreError as exc:
            _stale(
                findings, path,
                f"{exc.detail}：上游内容哈希无从复核，结论作废",
            )
            continue
        if content_hash != pin["hash"]:
            _stale(
                findings, path,
                f"pin.hash={pin['hash']} 与当前 {pin['kind']} {pin['id']} "
                f"rev{pin['rev']} 的内容哈希 {content_hash} 不符：上游内容变了，结论作废",
            )


def _is_path_label(label: str) -> bool:
    """材料 label 必须是仓库相对路径（能重新读出字节）；逻辑名不算绑定。"""
    if not isinstance(label, str) or not label.strip():
        return False
    if "/" in label or "\\" in label:
        return True
    return label.endswith(_PATH_SUFFIXES)


def _check_artifact_content(
    root: str | Path, artifact: Mapping[str, Any], findings: list[dict[str, str]]
) -> None:
    """被评制品的内容也要从注册事实复核：**不能**用当前文件字节自证。

    否则“改快照 → 同步改报告里的字节哈希 → 删掉被改坏的上游 pin”就能绕过 stale：
    必需 pin 集合是从当前文件读的，必须先把当前文件钉回注册内容。
    """
    try:
        review_store.registered_content_hash(
            root, artifact["kind"], artifact["id"], artifact["rev"],
        )
    except review_store.StoreError as exc:
        _stale(
            findings, "/input/artifact",
            f"已注册内容哈希复核失败：{exc.detail}；当前文件不能自证是注册内容",
        )


def _required_pins(
    root: str | Path, artifact: Mapping[str, Any], findings: list[dict[str, str]]
) -> list[dict[str, Any]]:
    """从**已注册制品内容**取它声明的完整上游 pin 集合。

    评审报告的 ``pins`` 只是声明；真正的上游集合由已注册产物自己带（图纸的
    ``prd`` + ``architecture.arch``、ARCH 的 ``prd``、里程碑计划的 ``prd``/``arch``）。
    删掉报告里的 pin 不能绕过 stale：这里先取权威 pin，再要求报告的 ``pins``
    里有同一条。
    """
    try:
        return review_store.registered_upstream_pins(
            root, artifact["kind"], artifact["id"], artifact["rev"],
        )
    except (review_store.StoreError, KeyError) as exc:
        detail = getattr(exc, "detail", str(exc))
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/pins",
            f"读不出已注册制品的上游 pin（{detail}）：输入绑定不成立",
        ))
        return []


def _required_pin_missing(
    required: Mapping[str, Any], pins: Any,
    findings: list[dict[str, str]],
) -> None:
    declared = {
        (pin.get("kind"), pin.get("id"), pin.get("rev"), pin.get("hash"))
        for pin in (pins if isinstance(pins, list) else [])
        if isinstance(pin, Mapping)
    }
    key = (required["kind"], required["id"], required["rev"], required["hash"])
    if key not in declared:
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/pins",
            f"上游 pin 缺失或被改：已注册制品声明的 {required['id']} "
            f"rev{required['rev']}（{required['hash']}）不在报告的 pins 里；"
            "删 pin 不能绕过上游 stale（AC-154/c2）",
        ))


def _check_materials(
    root: str | Path, materials: Any, findings: list[dict[str, str]]
) -> None:
    """材料清单哈希：每个 label 都必须是仓库相对路径，重新读字节核对。"""
    if not isinstance(materials, Mapping) or not materials:
        findings.append(_finding(
            "E_FIELD_MISSING", "/input/materials",
            "input.materials 必须是非空对象（材料清单 label→sha256）",
        ))
        return
    root_path = Path(root)
    for label in sorted(materials):
        expected = materials[label]
        if not _is_path_label(label):
            findings.append(_finding(
                "E_FIELD_MISSING", f"/input/materials/{label}",
                f"材料 label {label!r} 不是仓库相对路径：材料哈希必须绑到能复核的字节，"
                "只写逻辑名不算绑定",
            ))
            continue
        relative = label.replace("\\", "/")
        if relative.startswith("/") or ":" in relative or ".." in relative.split("/"):
            _stale(
                findings, f"/input/materials/{label}",
                f"材料 {label!r} 不是仓库相对 POSIX 路径：材料哈希必须绑到可复核的文件",
            )
            continue
        try:
            data = (root_path / relative).read_bytes()
        except OSError as exc:
            _stale(
                findings, f"/input/materials/{label}",
                f"材料 {label} 读不到（{exc}）：清单里有、盘上没有，输入不成立",
            )
            continue
        digest = sha256_hex(data)
        if digest != expected:
            _stale(
                findings, f"/input/materials/{label}",
                f"材料 {label} 的 sha256={digest} 与报告绑定的 {expected} 不符："
                "材料清单在评审后改过，结论作废",
            )


def _check_coverage(
    scope: dict[str, list[str]], coverage: dict[str, list[str]],
    findings: list[dict[str, str]],
) -> None:
    """对 ``scope`` 逐项核 coverage；缺一项就拒（不用报告自证）。"""
    for field in review_schema.COVERAGE_FIELDS:
        covered = set(coverage.get(field) or [])
        for item in sorted(set(scope.get(field) or [])):
            if item not in covered:
                findings.append(_finding(
                    "E_FIELD_MISSING", f"/coverage/{field}",
                    f"scope 的 {item} 没有被 coverage 覆盖：必须逐项覆盖"
                    "锚点 / REQ / AC / task（AC-154/c3）",
                ))


def bind_inputs(root: str | Path, report: Any, scope: Any = None) -> dict[str, Any]:
    """绑定输入、判 stale、核 coverage；返回固定结构（不抛异常给调用方）。

    ``scope`` 必须给出（``{anchors, req_refs, ac_refs, tasks}``）：没有 scope 就
    无从逐项核对，按 fail-closed 拒——**不允许**拿报告里的 coverage 自证。
    """
    findings: list[dict[str, str]] = []
    stale = False
    result: dict[str, Any] = {
        "ok": False, "stale": False, "code": "", "findings": findings,
        "input": None, "coverage": None,
    }
    # ① 报告必须是 @2，且自己先过一遍同一份上限/形状（@1 在这里就被拒）。
    problems, _canonical = review_schema.validate_report(report)
    if problems:
        findings.extend(problems)
        result["code"] = findings[0]["code"]
        return result
    assert isinstance(report, dict)
    scope_view, scope_problems = _scope_view(scope)
    if scope_problems:
        findings.extend(scope_problems)
        result["code"] = findings[0]["code"]
        return result
    assert scope_view is not None
    if not any(scope_view.values()):
        findings.append(_finding(
            "E_FIELD_MISSING", "/scope",
            "scope 四个面全空：coverage 无从逐项核对；"
            "不拿报告里的 coverage 自证覆盖",
        ))
        result["code"] = findings[0]["code"]
        return result
    # ② 绑定字节 + stale + 上游 pin 完整性 + 材料。
    input_value = report["input"]
    if input_value["rubric"] != review_schema.RUBRIC:
        findings.append(_finding(
            "E_FIELD_OUT_OF_RANGE", "/input/rubric",
            f"rubric 版本必须是 {review_schema.RUBRIC}，实际 {input_value['rubric']!r}："
            "rubric 也是输入，不能只信报告声明",
        ))
    current = _check_artifact(root, input_value["artifact"], findings)
    if current is not None:
        _check_artifact_content(root, input_value["artifact"], findings)
    for required in _required_pins(root, input_value["artifact"], findings):
        _required_pin_missing(required, input_value["pins"], findings)
    _check_pins(root, input_value["pins"], findings)
    _check_materials(root, input_value["materials"], findings)
    # ③ coverage 对 scope 逐项核。
    coverage = _coverage_view(report["coverage"])
    _check_coverage(scope_view, coverage, findings)
    stale = any(item["code"] == "E_REVIEW_RECORD_STALE" for item in findings)
    result.update({
        "ok": not findings and not stale,
        "stale": stale,
        "code": findings[0]["code"] if findings else "",
        "input": report["input"],
        "coverage": coverage,
    })
    return result
