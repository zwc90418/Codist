#!/usr/bin/env python3
"""A8：主链五阶段“能力覆盖”收据的只读检查器。

只做四件事，全部从**文件 / 账本现算**：

1. 逐条跑阶段门禁（需求讨论 / PRD / ARCH / 里程碑 / 图纸 / 账本收口），
   记录 exit、首行与末行；
2. 从 PRD 机器块与 13 张已注册图纸的机器块算 REQ / AC 覆盖，未覆盖的按
   ``docs/plan.milestones.json`` 的里程碑归属分组；
3. 把 ``docs/closure/M4.json`` 与账本最新 ``milestone.closed`` 事件对账，
   并用投影里的 evidence 重算摘要（账本事件本身只带 ``evidence_digest``）；
4. 用“跑前 / 跑后”的受保护路径快照 + 账本事件数 + A8 以外的 git status
   证明自己的只读性。

默认不重跑 ``closure check --milestone M4``（约 4 分钟），也不跑
``drawing check --stage full``（会写产物 / 账本）；两者都写进收据的“未验”。

退出码：0 = 全部通过；3 = 有任一条判定为假（逐条打印原因）。

用法::

    py -3 dispatch/M4/A8/coverage_check.py
    py -3 dispatch/M4/A8/coverage_check.py --with-closure
    py -3 dispatch/M4/A8/coverage_check.py --json dispatch/M4/A8/coverage.json --logs dispatch/M4/A8/logs

``--json`` / ``--logs`` 只允许落在 ``dispatch/M4/A8/`` 内：检查器自己也是只读的，
不能因为一个参数就把收据写进账本或已注册产物。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

SCHEMA = "codist/coverage@1"
CLOSURE_MILESTONE = "M4"

#: 只读性快照覆盖的路径（全部是“已注册产物 / 账本”，不含 dispatch/M4/A8）。
GUARDED_PATHS = (
    "prd",
    "drawings",
    "arch",
    "reviews",
    "docs/plan.milestones.json",
    "docs/closure",
    "ledger",
)

#: A8 允许写盘的区域；其余路径出现 diff 就算只读性失败。
WRITE_AREA = "dispatch/M4/A8"

#: 阶段 → 该阶段的代表测试模块前缀（只用于收据里的“覆盖证据”列，不参与判定）。
STAGE_TEST_PREFIXES: dict[str, tuple[str, ...]] = {
    "需求讨论": ("test_sources", "test_claims", "test_anchor", "test_hidden_requirements"),
    "PRD": ("test_prd", "test_duplicate_req", "test_revision_rewritten"),
    "ARCH": ("test_arch", "test_impact", "test_req_architecture_fit"),
    "里程碑": ("test_milestone", "test_plan", "test_milestones"),
    "图纸": (
        "test_drawing",
        "test_multi_drawing",
        "test_artifact",
        "test_deliverable_trace",
        "test_code_capability_trace",
    ),
    "账本/收口": (
        "test_ledger",
        "test_closure",
        "test_review_debt",
        "test_review_placeholder",
        "test_event_payload_shapes",
    ),
}

#: 阶段 → 账本事件类型（“该阶段真的写过机器产物”的证据；计数来自账本）。
STAGE_LEDGER_TYPES: dict[str, tuple[str, ...]] = {
    "需求讨论": ("prd.registered",),
    "PRD": ("prd.registered",),
    "ARCH": ("arch.registered",),
    "里程碑": ("milestones.confirmed",),
    "图纸": ("drawing.validated",),
    "账本/收口": ("milestone.closed",),
}

REQUIRED_LEDGER_TYPES = (
    "prd.registered",
    "arch.registered",
    "milestones.confirmed",
    "drawing.validated",
    "milestone.closed",
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_text(path: Path, text: str) -> None:
    """原子写：先写同目录临时文件再 ``os.replace``。

    这样即使目标名已被替换成指向账本的符号链接 / 硬链接，也只会替换目录项，
    不会沿着链接写进受保护文件；临时文件由 ``mkstemp`` 新建，避免预置链接。
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _write_json(path: Path, value: Any) -> None:
    _write_text(path, json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _log_label(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# --------------------------------------------------------------------------- #
# git（只读）
# --------------------------------------------------------------------------- #


def _git(root: Path, args: list[str]) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def _git_head(root: Path) -> dict[str, Any]:
    return {
        "head": _git(root, ["rev-parse", "--short", "HEAD"]),
        "branch": _git(root, ["branch", "--show-current"]),
    }


def _status_guarded(root: Path) -> str | None:
    return _git(root, ["status", "--porcelain", "--", *GUARDED_PATHS])


def _hardlink_to_guarded(root: Path, candidate: Path) -> str | None:
    """若 ``candidate`` 与某个受保护文件是同一 inode（硬链接），返回那个相对路径。

    ``Path.resolve()`` 挡不住硬链接：A8 内一个指向账本文件的硬链接仍会通过路径判断。
    """
    try:
        if not candidate.exists() or not candidate.is_file():
            return None
        target = candidate.stat()
    except OSError:
        return None
    for rel in GUARDED_PATHS:
        path = root / rel
        if path.is_file():
            candidates = [path]
        elif path.is_dir():
            candidates = [child for child in path.rglob("*") if child.is_file()]
        else:
            candidates = []
        for guarded in candidates:
            try:
                info = guarded.stat()
            except OSError:
                continue
            if info.st_ino == target.st_ino and info.st_dev == target.st_dev:
                return guarded.relative_to(root).as_posix()
    return None


def _status_outside_a8(root: Path) -> str | None:
    return _git(root, ["status", "--porcelain", "--", ".", f":(exclude){WRITE_AREA}"])


# --------------------------------------------------------------------------- #
# 只读快照
# --------------------------------------------------------------------------- #


def _snapshot(root: Path) -> dict[str, Any]:
    files: dict[str, str] = {}
    for rel in GUARDED_PATHS:
        path = root / rel
        if path.is_file():
            files[rel] = _sha256_file(path)
        elif path.is_dir():
            for child in sorted(path.rglob("*")):
                if child.is_file():
                    files[child.relative_to(root).as_posix()] = _sha256_file(child)
    digest = _sha256_text(
        json.dumps(files, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    )
    return {"file_count": len(files), "digest": digest, "files": files}


# --------------------------------------------------------------------------- #
# 阶段门禁
# --------------------------------------------------------------------------- #


def _gate_slug(index: int, name: str) -> str:
    cleaned = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in name)
    cleaned = "-".join(part for part in cleaned.split("-") if part)
    return f"gate-{index:02d}-{cleaned}"


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _run_gate(
    root: Path,
    *,
    index: int,
    stage: str,
    name: str,
    module_args: list[str],
    timeout: float,
    env: dict[str, str],
    logs_dir: Path,
) -> dict[str, Any]:
    argv = ["{python}", "-m", *module_args]
    shown = " ".join(argv)
    timed_out = False
    try:
        proc = subprocess.run(
            [sys.executable, "-m", *module_args],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env=env,
        )
        exit_code: int | None = proc.returncode
        stdout, stderr = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = None
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (
            (exc.stderr if isinstance(exc.stderr, str) else "")
            + f"\n[timeout after {timeout}s]"
        )
    except OSError as exc:
        timed_out = False
        exit_code = None
        stdout = ""
        stderr = f"[spawn failed] {exc}"
    combined = _lines(stdout) + _lines(stderr)
    record = {
        "index": index,
        "stage": stage,
        "name": name,
        "cmd": shown,
        "exit": exit_code,
        "ok": exit_code == 0 and not timed_out,
        "timed_out": timed_out,
        "first_line": combined[0] if combined else "",
        "last_line": combined[-1] if combined else "",
        "stdout_sha256": _sha256_text(stdout),
        "stderr_sha256": _sha256_text(stderr),
        "log": _log_label(root, logs_dir / f"{_gate_slug(index, name)}.txt"),
        "optional": False,
    }
    record["_stdout"] = stdout
    record["_stderr"] = stderr
    return record


def _gate_log_text(record: dict[str, Any]) -> str:
    return (
        f"cmd: {record['cmd']}\n"
        f"exit: {record['exit']}\n"
        f"timed_out: {record['timed_out']}\n"
        f"--- stdout ---\n{record['_stdout']}"
        f"{'' if record['_stdout'].endswith(chr(10)) or not record['_stdout'] else chr(10)}"
        f"--- stderr ---\n{record['_stderr']}"
        f"{'' if record['_stderr'].endswith(chr(10)) or not record['_stderr'] else chr(10)}"
    )


def _public_gate(record: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if not key.startswith("_")}


def _plan_equivalent(root: Path) -> dict[str, Any]:
    """``codist.plan --check`` 的只读等价：同一 ``derive`` / ``render``，不拿账本锁。

    只在一个场景下作为**回退**：``codist.plan --check`` 因 ``ledger/.lock`` 的
    ``O_RDWR`` 打开被拒（只读文件系统）而失败。此时不跳过门禁、不吞错误：
    原始 exit / 输出照记，再用同一派生函数重算一次并与 ``docs/PROGRESS.md`` 比对。
    """
    result: dict[str, Any] = {
        "kind": "plan_equivalent_no_lock",
        "ok": False,
        "detail": "",
    }
    try:
        from codist.plan_model import derive
        from codist.plan_render import render

        text = render(derive(root))
        target = root / "docs" / "PROGRESS.md"
        if not target.is_file():
            result["detail"] = "E_PROGRESS_MISSING: docs/PROGRESS.md 不存在"
            return result
        if target.read_text(encoding="utf-8") != text:
            result["detail"] = "E_PROGRESS_STALE: docs/PROGRESS.md 与派生结果不一致"
            return result
        result["ok"] = True
        result["detail"] = "docs/PROGRESS.md 与派生结果一致（无锁只读等价）"
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        result["detail"] = f"{type(exc).__name__}: {exc}"
    return result


# --------------------------------------------------------------------------- #
# 覆盖计数
# --------------------------------------------------------------------------- #


def _drawing_current(registry: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    current: dict[str, dict[str, Any]] = {}
    for entry in registry:
        drawing_id = entry["drawing_id"]
        if drawing_id not in current or entry["revision"] > current[drawing_id]["revision"]:
            current[drawing_id] = entry
    return current


def _collect_drawings(
    root: Path,
    current: dict[str, dict[str, Any]],
    parse_drawing: Any,
    drawing_hash_fn: Any,
) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    problems: list[str] = []
    for drawing_id in sorted(current):
        registered = current[drawing_id]
        rel = f"drawings/{drawing_id}.md"
        path = root / rel
        piece: dict[str, Any] = {
            "drawing_id": drawing_id,
            "registered_revision": registered["revision"],
            "registered_hash": registered["drawing_hash"],
            "md": rel,
        }
        if not path.is_file():
            piece.update({"match": False, "req_refs": [], "ac_refs": [], "milestone": None})
            problems.append(f"{rel} 不存在")
            entries.append(piece)
            continue
        try:
            block, findings = parse_drawing(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            piece.update({"match": False, "req_refs": [], "ac_refs": [], "milestone": None})
            problems.append(f"{rel} 读不了：{exc}")
            entries.append(piece)
            continue
        if block is None or findings:
            piece.update({"match": False, "req_refs": [], "ac_refs": [], "milestone": None})
            problems.append(f"{rel} 机器块解析失败：{findings[:1]}")
            entries.append(piece)
            continue
        try:
            actual_hash = drawing_hash_fn(block)
        except (TypeError, ValueError, KeyError) as exc:
            actual_hash = ""
            problems.append(f"{rel} 算不出 drawing_hash：{exc}")
        scope = block.get("scope") if isinstance(block.get("scope"), dict) else {}
        req_refs = sorted({item for item in scope.get("req_refs") or [] if isinstance(item, str)})
        ac_refs = sorted({item for item in scope.get("ac_refs") or [] if isinstance(item, str)})
        match = (
            block.get("drawing_id") == drawing_id
            and block.get("revision") == registered["revision"]
            and actual_hash == registered["drawing_hash"]
        )
        if not match:
            problems.append(
                f"{rel} 与注册 revision/hash 不一致：md rev={block.get('revision')} "
                f"hash={actual_hash[:12]} vs 注册 rev={registered['revision']} "
                f"hash={registered['drawing_hash'][:12]}"
            )
        piece.update(
            {
                "md_revision": block.get("revision"),
                "md_hash": actual_hash,
                "milestone": block.get("milestone"),
                "match": match,
                "req_refs": req_refs,
                "ac_refs": ac_refs,
            }
        )
        entries.append(piece)
    return {
        "registered_count": len(current),
        "integrity_ok": not problems,
        "problems": problems,
        "entries": entries,
    }


def _milestone_of_req(plan: dict[str, Any], req_id: str) -> str:
    return (plan.get("requirement_milestone") or {}).get(req_id) or "unassigned"


def _ac_parents(prd: dict[str, Any]) -> dict[str, list[str]]:
    parents: dict[str, list[str]] = {}
    for requirement in prd.get("requirements") or []:
        if not isinstance(requirement, dict):
            continue
        req_id = requirement.get("req_id")
        for ac_id in requirement.get("acceptance") or []:
            if isinstance(ac_id, str) and isinstance(req_id, str):
                parents.setdefault(ac_id, []).append(req_id)
    return parents


def _group_uncovered(
    ids: list[str], milestone_for: Any
) -> tuple[dict[str, int], dict[str, list[str]], list[str]]:
    grouped: dict[str, list[str]] = {}
    unassigned: list[str] = []
    for item in ids:
        milestones = milestone_for(item)
        key = "+".join(milestones) if milestones else "unassigned"
        if not milestones:
            unassigned.append(item)
        grouped.setdefault(key, []).append(item)
    counts = {key: len(value) for key, value in sorted(grouped.items())}
    return counts, grouped, unassigned


def _milestone_sort_key(key: str) -> list[tuple[int, Any]]:
    parts: list[tuple[int, Any]] = []
    for token in key.split("+"):
        if token.startswith("M") and token[1:].isdigit():
            parts.append((0, int(token[1:])))
        else:
            parts.append((1, token))
    return parts


def _distribution(
    ids: list[str], covered: set[str], milestone_for: Any
) -> dict[str, dict[str, int]]:
    buckets: dict[str, dict[str, int]] = {}
    for item in ids:
        milestones = milestone_for(item)
        key = "+".join(milestones) if milestones else "unassigned"
        bucket = buckets.setdefault(key, {"total": 0, "covered": 0, "uncovered": 0})
        bucket["total"] += 1
        if item in covered:
            bucket["covered"] += 1
        else:
            bucket["uncovered"] += 1
    return {key: buckets[key] for key in sorted(buckets, key=_milestone_sort_key)}


# --------------------------------------------------------------------------- #
# 账本 / 收口 / 评审
# --------------------------------------------------------------------------- #


def _ledger_summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    counts = Counter(event.get("type") for event in events if isinstance(event.get("type"), str))
    max_seq = max((event.get("seq") for event in events if isinstance(event.get("seq"), int)),
                  default=0)
    closed = sorted(
        {
            (event.get("payload") or {}).get("milestone_id")
            for event in events
            if event.get("type") == "milestone.closed"
            and isinstance((event.get("payload") or {}).get("milestone_id"), str)
        }
    )
    required = {name: counts.get(name, 0) for name in REQUIRED_LEDGER_TYPES}
    return {
        "event_count": len(events),
        "max_seq": max_seq,
        "counts": dict(sorted(counts.items())),
        "closed_milestones": closed,
        "required": required,
        "all_required_present": all(value > 0 for value in required.values()),
    }


def _closure_reconcile(
    root: Path,
    events: list[dict[str, Any]],
    closure_model: Any,
) -> dict[str, Any]:
    path = root / "docs" / "closure" / f"{CLOSURE_MILESTONE}.json"
    result: dict[str, Any] = {
        "milestone": CLOSURE_MILESTONE,
        "projection": f"docs/closure/{CLOSURE_MILESTONE}.json",
        "ok": False,
        "checks": {},
        "problems": [],
    }
    if not path.is_file():
        result["problems"].append(f"缺 {result['projection']}")
        return result
    try:
        doc = _read_json(path)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        result["problems"].append(f"{result['projection']} 读不了：{exc}")
        return result

    closes = [
        event
        for event in events
        if event.get("type") == "milestone.closed"
        and (event.get("payload") or {}).get("milestone_id") == CLOSURE_MILESTONE
    ]
    latest = max(closes, key=lambda event: event.get("seq", -1)) if closes else None
    evidence = doc.get("evidence") if isinstance(doc.get("evidence"), list) else []
    computed_evidence = closure_model.evidence_digest(evidence)
    computed_content = closure_model.content_digest(evidence)

    checks: dict[str, Any] = {
        "schema": doc.get("schema") == "codist/closure@1",
        "status_closed": doc.get("status") == "closed",
        "milestone": doc.get("milestone") == CLOSURE_MILESTONE,
        "event_present": latest is not None,
        "ledger_seq_matches_event": False,
        "evidence_digest_matches_event": False,
        "projection_evidence_digest_is_derived": computed_evidence == doc.get("evidence_digest"),
        "projection_content_digest_is_derived": computed_content == doc.get("content_digest"),
        "at_matches_event": False,
        "by_matches_event": False,
    }
    payload = (latest or {}).get("payload") or {}
    if latest is not None:
        checks["ledger_seq_matches_event"] = doc.get("ledger_seq") == latest.get("seq")
        checks["evidence_digest_matches_event"] = (
            doc.get("evidence_digest") == payload.get("evidence_digest")
        )
        checks["at_matches_event"] = doc.get("at") == latest.get("at")
        actor = latest.get("actor") or {}
        checks["by_matches_event"] = doc.get("by") == actor.get("id")
    result["checks"] = checks
    result.update(
        {
            "ledger_event_seq": latest.get("seq") if latest else None,
            "ledger_event_at": latest.get("at") if latest else None,
            "event_payload_fields": sorted(payload),
            "event_evidence_digest": payload.get("evidence_digest"),
            "projection_ledger_seq": doc.get("ledger_seq"),
            "projection_evidence_digest": doc.get("evidence_digest"),
            "recomputed_evidence_digest": computed_evidence,
            "projection_content_digest": doc.get("content_digest"),
            "recomputed_content_digest": computed_content,
            "evidence_entries": len(evidence),
            "is_last_ledger_event": latest is not None
            and latest.get("seq") == max(
                (event.get("seq") for event in events if isinstance(event.get("seq"), int)),
                default=-1,
            ),
            "counts": doc.get("counts"),
        }
    )
    for key, value in checks.items():
        if not value:
            result["problems"].append(f"closure 对账失败：{key}")
    result["ok"] = not result["problems"]
    return result


def _review_summary(root: Path, review_debt: Any) -> dict[str, Any]:
    placeholders = sorted(
        path.name for path in (root / "reviews").glob("*.placeholder.json")
    )
    debt_path = root / "reviews" / "REVIEW-DEBT.json"
    items: list[dict[str, Any]] = []
    debt_read_error = None
    try:
        document = _read_json(debt_path)
        if isinstance(document.get("items"), list):
            items = [item for item in document["items"] if isinstance(item, dict)]
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        debt_read_error = str(exc)
    by_status = Counter(item.get("status") for item in items if isinstance(item.get("status"), str))
    try:
        outstanding = len(review_debt.outstanding(root))
    except (OSError, RuntimeError, ValueError):
        outstanding = None
    return {
        "placeholder_count": len(placeholders),
        "placeholder_files": placeholders,
        "debt_items": len(items),
        "debt_outstanding": outstanding,
        "debt_by_status": dict(sorted(by_status.items())),
        "debt_read_error": debt_read_error,
        "reviewed": False,
        "note": "评审在本轮只有占位/债务，不构成“已评审”；机器化评审归 M5。",
    }


def _stage_evidence(root: Path, ledger_counts: dict[str, int]) -> dict[str, Any]:
    test_files = sorted(path.stem for path in (root / "tests").glob("test_*.py"))
    evidence: dict[str, Any] = {}
    for stage, prefixes in STAGE_TEST_PREFIXES.items():
        modules = [name for name in test_files if name.startswith(prefixes)]
        evidence[stage] = {
            "test_modules": modules,
            "test_module_count": len(modules),
            "ledger_types": {
                name: ledger_counts.get(name, 0) for name in STAGE_LEDGER_TYPES[stage]
            },
        }
    return evidence


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #


def _build_plan(root: Path) -> list[dict[str, Any]]:
    registry = _read_json(root / "drawings" / "REGISTRY.json").get("entries") or []
    current = _drawing_current(registry)
    plan: list[dict[str, Any]] = [
        {"stage": "需求讨论", "name": "sources check", "args": ["codist.sources", "check"]},
        {
            "stage": "需求讨论",
            "name": "sources check --prd prd/PRD-0001.md",
            "args": ["codist.sources", "check", "--prd", "prd/PRD-0001.md"],
        },
        {
            "stage": "需求讨论",
            "name": "claims check --strict",
            "args": ["codist.claims", "check", "--strict"],
        },
        {
            "stage": "PRD",
            "name": "prd check prd/PRD-0001.md",
            "args": ["codist.prd", "check", "prd/PRD-0001.md"],
        },
        {"stage": "PRD", "name": "prd_revision scan", "args": ["codist.prd_revision", "scan"]},
        {
            "stage": "ARCH",
            "name": "arch check arch/ARCH-0001.md",
            "args": ["codist.arch", "check", "arch/ARCH-0001.md"],
        },
        {"stage": "ARCH", "name": "impact status", "args": ["codist.impact", "status"]},
        {"stage": "里程碑", "name": "milestones check", "args": ["codist.milestones", "check"]},
        {"stage": "里程碑", "name": "plan --check", "args": ["codist.plan", "--check"]},
    ]
    for drawing_id in sorted(current):
        plan.append(
            {
                "stage": "图纸",
                "name": f"drawing check --stage list {drawing_id}",
                "args": [
                    "codist.drawing",
                    "check",
                    "--stage",
                    "list",
                    f"drawings/{drawing_id}.md",
                ],
            }
        )
    plan.extend(
        [
            {
                "stage": "图纸",
                "name": "drawing registry rebuild --check",
                "args": ["codist.drawing", "registry", "rebuild", "--check"],
            },
            {"stage": "账本/收口", "name": "ledger verify --full",
             "args": ["codist.ledger", "verify", "--full"]},
            {"stage": "账本/收口", "name": "review_debt check",
             "args": ["codist.review_debt", "check"]},
        ]
    )
    return plan


def _output_targets(
    json_path: Path, logs_dir: Path, gate_plan: list[dict[str, Any]], with_closure: bool
) -> list[Path]:
    """本次运行会写到的**全部**文件（含日志子文件），供写入前逐个校验。"""
    targets = [
        json_path,
        logs_dir / "coverage.json",
        logs_dir / "snapshot-before.json",
        logs_dir / "snapshot-after.json",
        logs_dir / "coverage.txt",
    ]
    for index, spec in enumerate(gate_plan, start=1):
        targets.append(logs_dir / f"{_gate_slug(index, spec['name'])}.txt")
    if with_closure:
        optional_name = f"closure check --milestone {CLOSURE_MILESTONE} (optional)"
        targets.append(logs_dir / f"{_gate_slug(len(gate_plan) + 1, optional_name)}.txt")
    return targets


def _print_line(text: str, sink: list[str]) -> None:
    sink.append(text)
    print(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="coverage_check.py",
        description="A8 全链能力覆盖收据（只读检查器）",
    )
    parser.add_argument(
        "--root",
        default=str(Path(__file__).resolve().parents[3]),
        help="仓库根（默认从脚本位置推导）",
    )
    parser.add_argument(
        "--json",
        default=None,
        help="coverage.json 输出路径（默认 <root>/dispatch/M4/A8/coverage.json；只允许 A8 内）",
    )
    parser.add_argument(
        "--logs",
        default=None,
        help="日志目录（默认 <root>/dispatch/M4/A8/logs；只允许 A8 内）",
    )
    parser.add_argument(
        "--with-closure",
        action="store_true",
        help="额外真跑 closure check --milestone M4（约 4 分钟，只读）",
    )
    parser.add_argument("--no-write", action="store_true", help="只打印，不写任何文件")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    json_path = Path(args.json) if args.json else root / WRITE_AREA / "coverage.json"
    logs_dir = Path(args.logs) if args.logs else root / WRITE_AREA / "logs"
    if not json_path.is_absolute():
        json_path = root / json_path
    if not logs_dir.is_absolute():
        logs_dir = root / logs_dir

    # 只读边界：收据只能写进 A8。--json/--logs 若指向账本或已注册产物，
    # 这里直接拒绝（resolve 后判断，挡住 `..` 与符号链接逃逸）。
    write_area = (root / WRITE_AREA).resolve()

    def _inside_write_area(candidate: Path, label: str) -> str | None:
        resolved = candidate.resolve()
        if resolved != write_area and write_area not in resolved.parents:
            return (
                f"E_OUTPUT_PATH: {label} 只能指向 {WRITE_AREA}/ 内，"
                f"拒绝写出到 {candidate}"
            )
        if label == "--logs" and resolved.exists() and not resolved.is_dir():
            return f"E_OUTPUT_PATH: --logs 必须是目录：{candidate}"
        if label == "--json" and resolved.exists() and resolved.is_dir():
            return f"E_OUTPUT_PATH: --json 必须是文件路径：{candidate}"
        return None

    for label, candidate in (("--json", json_path), ("--logs", logs_dir)):
        problem = _inside_write_area(candidate, label)
        if problem is not None:
            print(problem, file=sys.stderr)
            return 3

    try:
        gate_plan = _build_plan(root)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"E_INPUT: 读不了 drawings/REGISTRY.json：{exc}", file=sys.stderr)
        return 3

    # 写入前枚举本次会写到的每个文件：父目录 / 文件本身都不能通过 `..`、符号链接
    # 或硬链接逃出 A8。日志子文件（coverage.json、gate-*.txt、snapshot-*.json）
    # 与主 JSON 一视同仁，避免“目录检查通过、子文件是指向账本的链接”。
    for target in _output_targets(json_path, logs_dir, gate_plan, args.with_closure):
        problem = _inside_write_area(target, "输出文件")
        if problem is not None:
            print(problem, file=sys.stderr)
            return 3
        if target.exists() and target.is_dir():
            print(f"E_OUTPUT_PATH: 输出文件位置被目录占用：{target}", file=sys.stderr)
            return 3
        same_inode = _hardlink_to_guarded(root, target)
        if same_inode is not None:
            print(
                f"E_OUTPUT_PATH: 输出文件 {target} 与受保护文件 {same_inode} "
                f"是同一 inode（硬链接），拒绝写出",
                file=sys.stderr,
            )
            return 3

    sys.path.insert(0, str(root / "src"))
    try:
        from codist import closure_model, drawing_parse, drawing_schema
        from codist import ledger_store, prd_parse, review_debt
    except ImportError as exc:  # pragma: no cover - 环境缺 src 时才会走到
        print(f"E_IMPORT: 无法从 {root / 'src'} 导入 codist 模块：{exc}", file=sys.stderr)
        return 3

    out: list[str] = []
    repo = _git_head(root)
    _print_line(f"A8 全链覆盖收据检查（只读）   HEAD={repo['head']} branch={repo['branch']}", out)

    # 跑前快照
    before = _snapshot(root)
    before_events = ledger_store.events(root)
    before_status = _status_guarded(root)
    before_outside = _status_outside_a8(root)

    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "src") + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONHASHSEED"] = "0"

    gates: list[dict[str, Any]] = []
    for index, spec in enumerate(gate_plan, start=1):
        record = _run_gate(
            root,
            index=index,
            stage=spec["stage"],
            name=spec["name"],
            module_args=spec["args"],
            timeout=300,
            env=env,
            logs_dir=logs_dir,
        )
        if spec["name"] == "plan --check" and not record["ok"]:
            combined = (record.get("_stdout") or "") + (record.get("_stderr") or "")
            # 只读文件系统上 codist.plan 的共享读锁会 O_RDWR 失败；不跳过门禁，
            # 用同一 derive/render 的只读等价重算并记录原始失败。
            if "PermissionError" in combined and ".lock" in combined:
                fallback = _plan_equivalent(root)
                record["fallback"] = fallback
                record["degraded"] = True
                record["degraded_reason"] = (
                    "只读工作区：codist.plan --check 无法以 O_RDWR 打开共享锁 "
                    "ledger/.lock；改用同一 derive/render 的只读等价检查（无锁、无写）"
                )
                record["ok"] = fallback["ok"]
        gates.append(record)

    # 可选：真跑 closure（很慢，默认不做）
    closure_run: dict[str, Any] | None = None
    if args.with_closure:
        record = _run_gate(
            root,
            index=len(gates) + 1,
            stage="账本/收口",
            name=f"closure check --milestone {CLOSURE_MILESTONE} (optional)",
            module_args=[
                "codist.closure",
                "check",
                "--milestone",
                CLOSURE_MILESTONE,
                "--json",
            ],
            timeout=900,
            env=env,
            logs_dir=logs_dir,
        )
        record["optional"] = True
        raw = record.get("_stdout") or ""
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = None
        closure_run = {
            "exit": record["exit"],
            "ok": record["ok"],
            "parsed": parsed is not None,
            "digest": (parsed or {}).get("digest"),
            "content_digest": (parsed or {}).get("content_digest"),
            "event_digest_matches": (parsed or {}).get("event_digest_matches"),
            "gaps": len((parsed or {}).get("gaps") or []),
            "counts": (parsed or {}).get("counts"),
        }
        gates.append(record)

    # 跑后快照（在写任何收据之前）
    after = _snapshot(root)
    after_events = ledger_store.events(root)
    after_status = _status_guarded(root)
    after_outside = _status_outside_a8(root)

    # 覆盖计数
    prd_path = root / "prd" / "PRD-0001.md"
    try:
        prd_block, prd_findings = prd_parse.parse_document(prd_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        print(f"E_INPUT: 读不了 {prd_path}：{exc}", file=sys.stderr)
        return 3
    if prd_block is None or prd_findings:
        print(f"E_INPUT: PRD 机器块解析失败：{prd_findings[:1]}", file=sys.stderr)
        return 3

    req_ids = [
        item["req_id"]
        for item in prd_block.get("requirements") or []
        if isinstance(item, dict) and isinstance(item.get("req_id"), str)
    ]
    ac_ids = [
        item["ac_id"]
        for item in prd_block.get("acceptance") or []
        if isinstance(item, dict) and isinstance(item.get("ac_id"), str)
    ]
    req_set, ac_set = set(req_ids), set(ac_ids)

    registry = _read_json(root / "drawings" / "REGISTRY.json").get("entries") or []
    current = _drawing_current(registry)
    drawings = _collect_drawings(root, current, drawing_parse.parse_document,
                                 drawing_schema.drawing_hash)

    covered_req: set[str] = set()
    covered_ac: set[str] = set()
    for entry in drawings["entries"]:
        covered_req.update(entry["req_refs"])
        covered_ac.update(entry["ac_refs"])
    unknown_req = sorted(covered_req - req_set)
    unknown_ac = sorted(covered_ac - ac_set)
    covered_req &= req_set
    covered_ac &= ac_set
    uncovered_req = [req_id for req_id in req_ids if req_id not in covered_req]
    uncovered_ac = [ac_id for ac_id in ac_ids if ac_id not in covered_ac]

    plan = _read_json(root / "docs" / "plan.milestones.json")
    plan_ids = [item["id"] for item in plan.get("milestones") or [] if isinstance(item.get("id"), str)]
    ledger = _ledger_summary(after_events)
    planned = [milestone for milestone in plan_ids
               if milestone not in set(ledger["closed_milestones"])]

    def req_milestones(req_id: str) -> list[str]:
        milestone = _milestone_of_req(plan, req_id)
        return [] if milestone == "unassigned" else [milestone]

    parents = _ac_parents(prd_block)

    def ac_milestones(ac_id: str) -> list[str]:
        found = sorted({_milestone_of_req(plan, req_id) for req_id in parents.get(ac_id, [])})
        return [item for item in found if item != "unassigned"]

    req_group_counts, req_groups, req_unassigned = _group_uncovered(uncovered_req, req_milestones)
    ac_group_counts, ac_groups, ac_unassigned = _group_uncovered(uncovered_ac, ac_milestones)

    planned_set = set(planned)
    outside_plan = sorted(
        {
            key
            for key in list(req_group_counts) + list(ac_group_counts)
            if key != "unassigned" and not set(key.split("+")) <= planned_set
        }
    )
    coverage_self_consistent = {
        "req": len(covered_req) + len(uncovered_req) == len(req_ids)
        and not (covered_req & set(uncovered_req)),
        "ac": len(covered_ac) + len(uncovered_ac) == len(ac_ids)
        and not (covered_ac & set(uncovered_ac)),
        "req_ids_unique": len(req_ids) == len(req_set),
        "ac_ids_unique": len(ac_ids) == len(ac_set),
        "refs_within_prd": not unknown_req and not unknown_ac,
    }

    # 收口对账
    closure = _closure_reconcile(root, after_events, closure_model)
    review = _review_summary(root, review_debt)

    # 只读性
    before_max = max(
        (event.get("seq") for event in before_events if isinstance(event.get("seq"), int)),
        default=0,
    )
    after_max = max(
        (event.get("seq") for event in after_events if isinstance(event.get("seq"), int)),
        default=0,
    )
    git_status_available = all(
        value is not None
        for value in (before_status, after_status, before_outside, after_outside)
    )
    read_only = {
        "guarded_paths": list(GUARDED_PATHS),
        "before": {
            "guarded_files": before["file_count"],
            "guarded_digest": before["digest"],
            "ledger_events": len(before_events),
            "ledger_max_seq": before_max,
            "git_status_guarded": before_status,
            "git_status_outside_a8": before_outside,
        },
        "after": {
            "guarded_files": after["file_count"],
            "guarded_digest": after["digest"],
            "ledger_events": len(after_events),
            "ledger_max_seq": after_max,
            "git_status_guarded": after_status,
            "git_status_outside_a8": after_outside,
        },
        "git_status_available": git_status_available,
        "unchanged": (
            before["digest"] == after["digest"]
            and len(before_events) == len(after_events)
            and before_max == after_max
            and git_status_available
            and before_status == after_status
            and before_outside == after_outside
        ),
    }

    # 先把日志类输出写完（不含 coverage.json），再取第三份受保护路径快照：
    # 证明“写收据”本身也没有沿链接改到账本 / 已注册产物。
    if not args.no_write:
        logs_dir.mkdir(parents=True, exist_ok=True)
        for gate in gates:
            _write_text(logs_dir / Path(gate["log"]).name, _gate_log_text(gate))
        _write_json(logs_dir / "snapshot-before.json", before)
        _write_json(logs_dir / "snapshot-after.json", after)
        after_write = _snapshot(root)
        read_only["after_write"] = {
            "guarded_files": after_write["file_count"],
            "guarded_digest": after_write["digest"],
        }
        read_only["unchanged"] = (
            read_only["unchanged"] and after_write["digest"] == before["digest"]
        )

    # 判定
    reasons: list[str] = []
    for gate in gates:
        if not gate["ok"]:
            reasons.append(
                f"门禁 {gate['stage']}/{gate['name']} exit={gate['exit']}"
                f"{'（超时）' if gate.get('timed_out') else ''}"
            )
    if not drawings["integrity_ok"]:
        reasons.extend(f"图纸完整性：{problem}" for problem in drawings["problems"])
    if not all(coverage_self_consistent.values()):
        reasons.append(f"覆盖计数不自洽：{coverage_self_consistent}")
    if outside_plan:
        reasons.append(f"未覆盖项落在未计划里程碑：{outside_plan}")
    if req_unassigned or ac_unassigned:
        reasons.append(f"未覆盖项没有里程碑归属：REQ={req_unassigned} AC={ac_unassigned}")
    if not ledger["all_required_present"]:
        reasons.append(f"账本缺关键事件类型：{ledger['required']}")
    if not closure["ok"]:
        reasons.extend(closure["problems"])
    if not read_only["unchanged"]:
        reasons.append("只读性失败：受保护路径或账本在跑前跑后发生了变化")
    if closure_run is not None:
        if not closure_run["ok"]:
            reasons.append(f"closure 重跑 exit={closure_run['exit']}")
        elif not closure_run["event_digest_matches"]:
            reasons.append("closure 重跑摘要与历史事件不一致")

    checks = {
        "gates_all_ok": all(gate["ok"] for gate in gates),
        "gates_all_exit_zero": all(gate["exit"] == 0 for gate in gates),
        "drawings_integrity": drawings["integrity_ok"],
        "coverage_self_consistent": all(coverage_self_consistent.values()),
        "uncovered_planned": not outside_plan and not req_unassigned and not ac_unassigned,
        "ledger_required_types": ledger["all_required_present"],
        "closure_matches_ledger": closure["ok"],
        "read_only": read_only["unchanged"],
    }
    ok = not reasons

    document: dict[str, Any] = {
        "schema": SCHEMA,
        "generated_at": _now_iso(),
        "repo": {"root_label": ".", **repo},
        "scope": {
            "proves": [
                "能力覆盖：五阶段各有入口命令、离线测试与账本机器产物",
                "需求覆盖计数：REQ/AC 总数、已注册图纸认领数、未覆盖分组",
                "收口对账：docs/closure/M4.json 与账本最新 milestone.closed 事件一致",
                "只读性：受保护路径与账本跑前跑后不变",
            ],
            "does_not_prove": [
                "agent 评审已做（M5 才做；本轮只有占位/债务）",
                "6 条作者体验项已做（M6 才做）",
                "closure 在本次重跑过（默认不跑，见 not_verified）",
                "未覆盖的 REQ/AC 已实现（它们属于 M5/M6 计划，不是缺口）",
            ],
        },
        "gates": {
            "total": len(gates),
            "passed": sum(1 for gate in gates if gate["ok"]),
            "exit_zero": all(gate["exit"] == 0 for gate in gates),
            "degraded": sum(1 for gate in gates if gate.get("degraded")),
            "items": [_public_gate(gate) for gate in gates],
        },
        "coverage": {
            "prd": {
                "path": "prd/PRD-0001.md",
                "prd_id": prd_block.get("prd_id"),
                "revision": prd_block.get("revision"),
                "req_total": len(req_ids),
                "ac_total": len(ac_ids),
            },
            "drawings": drawings,
            "req": {
                "total": len(req_ids),
                "covered": len(covered_req),
                "uncovered": len(uncovered_req),
                "uncovered_ids": uncovered_req,
                "uncovered_by_milestone": req_group_counts,
                "groups": req_groups,
                "by_milestone": _distribution(req_ids, covered_req, req_milestones),
                "unknown_refs": unknown_req,
            },
            "ac": {
                "total": len(ac_ids),
                "covered": len(covered_ac),
                "uncovered": len(uncovered_ac),
                "uncovered_ids": uncovered_ac,
                "uncovered_by_milestone": ac_group_counts,
                "groups": ac_groups,
                "by_milestone": _distribution(ac_ids, covered_ac, ac_milestones),
                "parents": {ac_id: parents.get(ac_id, []) for ac_id in uncovered_ac},
            },
            "closed_milestones": ledger["closed_milestones"],
            "planned_milestones": planned,
            "self_consistent": coverage_self_consistent,
        },
        "ledger": {"path": "ledger/current.jsonl", **ledger},
        "closure": closure,
        "review": review,
        "stage_evidence": _stage_evidence(root, ledger["counts"]),
        "read_only": read_only,
        "verdict": {"ok": ok, "exit": 0 if ok else 3, "checks": checks, "reasons": reasons},
        "not_verified": [],
        "outputs": {"json": json_path.relative_to(root).as_posix()
                    if json_path.is_relative_to(root) else str(json_path),
                    "logs": logs_dir.relative_to(root).as_posix()
                    if logs_dir.is_relative_to(root) else str(logs_dir)},
    }

    not_verified = [
        "closure check --milestone M4 未重跑（默认口径，约 4 分钟）：收口一致性改为"
        "对账 docs/closure/M4.json 与账本最新 milestone.closed 事件，并用投影里的 "
        "evidence 重算 evidence_digest / content_digest。",
        "drawing check --stage full 会要求签名并写产物/账本，本轮不跑；改用 "
        "check --stage list（不写盘）+ registry rebuild --check 代替。",
        "agent 评审机器（review.jsonl / 17 码 / p0–p3 / accepted）不在本轮，归 M5。",
        "6 条作者体验项（prd confirm / register --json / 作弊开关惯例 / 任务断言不写死"
        "版本 / DRAWING 样例 / L1.5）归 M6，本轮不验。",
        "本脚本不跑全量 unittest；全量结果另见 logs/full-tests.txt（若已生成）。",
    ]
    if closure_run is not None:
        not_verified[0] = (
            "closure check --milestone M4 已用 --with-closure 重跑一次（结果见 "
            "gates / closure.run）；默认判定仍不依赖它。"
        )
        document["closure"]["run"] = closure_run
    document["not_verified"] = not_verified

    _print_line("", out)
    stage_order = ["需求讨论", "PRD", "ARCH", "里程碑", "图纸", "账本/收口"]
    for stage in stage_order:
        stage_gates = [gate for gate in gates if gate["stage"] == stage]
        passed = sum(1 for gate in stage_gates if gate["ok"])
        _print_line(
            f"  门禁 {stage}: {passed}/{len(stage_gates)} 通过"
            f"（{', '.join(gate['name'] for gate in stage_gates[:3])}"
            f"{'…' if len(stage_gates) > 3 else ''}）",
            out,
        )
    degraded = [gate for gate in gates if gate.get("degraded")]
    if degraded:
        _print_line(
            f"  注意：{len(degraded)} 条门禁在只读工作区走只读等价回退："
            + ", ".join(gate["name"] for gate in degraded),
            out,
        )
    _print_line("", out)
    _print_line(
        f"  REQ {len(req_ids)} = 已覆盖 {len(covered_req)} + 未覆盖 {len(uncovered_req)}"
        f" {req_group_counts}",
        out,
    )
    _print_line(
        f"  AC  {len(ac_ids)} = 已覆盖 {len(covered_ac)} + 未覆盖 {len(uncovered_ac)}"
        f" {ac_group_counts}",
        out,
    )
    _print_line(
        f"  图纸 {drawings['registered_count']} 张：md 与注册 revision/hash "
        f"{'全部一致' if drawings['integrity_ok'] else '有不一致'}",
        out,
    )
    _print_line(
        f"  账本 {ledger['event_count']} 事件，max seq {ledger['max_seq']}；"
        f"关键类型 {ledger['required']}",
        out,
    )
    _print_line(
        f"  收口 M4：投影 seq={closure.get('projection_ledger_seq')} vs 账本最新 "
        f"seq={closure.get('ledger_event_seq')}；"
        f"evidence_digest {'一致' if closure['checks'].get('evidence_digest_matches_event') else '不一致'}；"
        f"content_digest 重算 {'一致' if closure['checks'].get('projection_content_digest_is_derived') else '不一致'}",
        out,
    )
    _print_line(
        f"  评审：placeholder {review['placeholder_count']} 个 / 债务 "
        f"{review['debt_items']} 条（未清 {review['debt_outstanding']}）——不是已评审",
        out,
    )
    _print_line(
        f"  只读：受保护文件 {before['file_count']} 个、账本 {len(before_events)} → "
        f"{len(after_events)} 事件、A8 以外 git status "
        f"{'一致' if read_only['unchanged'] else '有变化'}",
        out,
    )
    _print_line("", out)
    if ok:
        _print_line("判定：PASS（exit 0）", out)
    else:
        _print_line(f"判定：FAIL（exit 3，{len(reasons)} 条）", out)
        for reason in reasons:
            _print_line(f"  - {reason}", out)

    if not args.no_write:
        json_path.parent.mkdir(parents=True, exist_ok=True)
        _write_json(json_path, document)
        # logs/ 里留同一份结构化结果，便于复核（gate 日志与快照已在判定前写好）
        _write_json(logs_dir / "coverage.json", document)
        _write_text(logs_dir / "coverage.txt", "\n".join(out) + "\n")

    return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
