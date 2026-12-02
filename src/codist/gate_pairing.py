"""红绿配对单元与编写期负例阻断（DRW-0058/T02 D-08，REQ-195 A3+A4）。

domain 层纯函数：不读盘、不写事件、不取墙钟、不依赖 service/io/cli。
- A3 ``pair_red_green``：配对键 = 已钉图纸版本/哈希 + 完整任务坐标 + 同一窄断言命令，
  ``intent`` 为红/绿互补角色；修前红须由既有派发收据证明（复用 ``worker_receipt._verify_red_evidence``
  判据），``red_refs`` 不能单独当失败收据；带 ``expect_code`` 永久负例不得翻绿；同一红证据与绿步不可复用。
- A4 ``check_authoring_negatives``：对 ``@7+`` 新候选在 ``list/full`` 阶段阻断孤立/宽套件 ``intent=red``
  与 W-08 型号伪永久 ``wiring[].negative``（``E_STEP_INTENT``）；已注册 revision 与 ``@1–@6`` 只读兼容。
"""

from __future__ import annotations

import re
import shlex
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from . import closure_policy
from .declarations import schema_version
from .drawing_schema import (
    add, arch_of, drawing_hash as compute_drawing_hash,
    is_dict, is_int, is_str, items, nonempty, tasks_of,
)

E_MILESTONE_NOT_READY, E_STEP_INTENT = "E_MILESTONE_NOT_READY", "E_STEP_INTENT"
_SHELL_META = ("&&", "||", ";", "|", "`", "$(", "\n", "\r", ">", "<")
_PYTHON_BIN = re.compile(r"(?:python(?:\d+(?:\.\d+)*)?|py)(?:\.exe)?\Z", re.IGNORECASE)
_PY_VALUE_FLAGS = frozenset({"-X", "-W"})
_PY_BOOL_FLAGS = frozenset({"-u", "-B", "-I", "-O", "-OO", "-E", "-s", "-S", "-v", "-q", "-b", "-bb", "-d"})
_UT_SAFE = frozenset({"-v", "--verbose", "-q", "--quiet", "-b", "--buffer", "-f", "--failfast", "-c", "--catch", "--locals"})
_UT_FILTER = frozenset({"-k", "-p", "--pattern", "-s", "--start-directory", "-t", "--top-level-directory"})
_INLINE_SUITE_RE = re.compile(r"\b(?:unittest|pytest|discover|nose)\b", re.IGNORECASE)
_TEST_FILE_RE = re.compile(r"(?:^|[/\\])tests[/\\].*\.py\Z", re.IGNORECASE)
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def _text(value: Any) -> str: return value.strip() if isinstance(value, str) else ""
def _is_int(value: Any) -> bool: return type(value) is int
def _is_hex64(value: Any) -> bool: return type(value) is str and _HEX64.fullmatch(value) is not None
def _safe_seg(value: Any) -> str | None:
    s = _text(value)
    return s if s and s not in (".", "..") and "/" not in s and "\\" not in s else None
def _gap(subject: str, detail: str) -> dict[str, Any]:
    return {"level": "L1", "gap": True, "code": E_MILESTONE_NOT_READY, "subject": subject, "detail": detail}


def _strip_comment(command: str) -> str:
    text = command
    for marker in (" # ", "\t#", " #"):
        if (idx := text.find(marker)) != -1: text = text[:idx]
    return "" if text.startswith("#") else text.strip()


def _tokenize(command: Any) -> list[str] | None:
    if not isinstance(command, str): return None
    code = _strip_comment(command)
    if not code or any(meta in code for meta in _SHELL_META): return None
    try: tokens = shlex.split(code)
    except ValueError: return None
    return tokens or None


def _norm_cmd(command: Any) -> str:
    if (tokens := _tokenize(command)) is not None: return " ".join(tokens)
    return " ".join(_strip_comment(command).split()) if isinstance(command, str) else ""


def _parse_python_entry(tokens: list[str]) -> tuple[str, list[str]] | None:
    if not tokens: return None
    base = tokens[0].replace("\\", "/").rsplit("/", 1)[-1]
    if tokens[0] != "{python}" and _PYTHON_BIN.fullmatch(base) is None: return None
    idx = 1
    while idx < len(tokens):
        tok = tokens[idx]
        if tok == "-m": return (f"-m:{tokens[idx + 1]}", tokens[idx + 2:]) if idx + 1 < len(tokens) else ("bare", [])
        if tok.startswith("-m") and len(tok) > 2: return (f"-m:{tok[2:]}", tokens[idx + 1:])
        if tok == "-c": return ("-c", tokens[idx + 1:]) if idx + 1 < len(tokens) else ("bare", [])
        if tok.startswith("-c") and len(tok) > 2: return ("-c", [tok[2:], *tokens[idx + 1:]])
        if tok in _PY_VALUE_FLAGS: idx += 2; continue
        if (tok.startswith(("-X", "-W")) and len(tok) > 2) or tok in _PY_BOOL_FLAGS: idx += 1; continue
        if tok.startswith("-"): return ("unknown_flag", tokens[idx:])
        return ("script", tokens[idx:])
    return ("bare", [])


def _is_exact_unittest_method(target: str) -> bool:
    if not target or "/" in target or "\\" in target or target.endswith(".py"): return False
    parts = target.split(".")
    if any(not p.isidentifier() for p in parts) or len(parts) < (4 if parts[0] == "tests" else 3): return False
    method, cls = parts[-1], parts[-2].lstrip("_")
    return method.startswith("test_") and len(method) > 5 and bool(cls) and cls[0].isupper()


def _is_exact_pytest_method(target: str) -> bool:
    if "::" not in target: return False
    head = target.rsplit("::", 1)[-1].split("[", 1)[0]
    return head.startswith("test_") and len(head) > 5 and head.isidentifier()


def is_test_runner_command(command: Any) -> bool:
    """判断命令是否调用测试运行器（unittest / pytest / tests 脚本 / 包装 suite 的 -c）。"""
    if not (tokens := _tokenize(command)): return False
    if (entry := _parse_python_entry(tokens)) is not None:
        kind, rest = entry
        if kind in ("-m:unittest", "-m:pytest"): return True
        if kind == "-c": return bool(rest) and _INLINE_SUITE_RE.search(rest[0]) is not None
        return kind == "script" and bool(rest) and _TEST_FILE_RE.search(rest[0]) is not None
    return tokens[0].replace("\\", "/").rsplit("/", 1)[-1].lower() in ("pytest", "pytest.exe", "unittest")


def _narrow_unittest_key(rest: list[str]) -> str | None:
    targets, idx = [], 0
    while idx < len(rest):
        tok = rest[idx]
        if tok == "discover" or tok in _UT_FILTER or any(tok.startswith(f + "=") for f in _UT_FILTER): return None
        if len(tok) > 2 and tok[:2] in ("-k", "-p", "-s", "-t"): return None
        if tok == "--durations": idx += 2; continue
        if tok.startswith("--durations=") or tok in _UT_SAFE: idx += 1; continue
        if tok.startswith("-"): return None
        targets.append(tok); idx += 1
    return f"unittest:{targets[0]}" if len(targets) == 1 and _is_exact_unittest_method(targets[0]) else None


_PT_SAFE = frozenset({"-q", "--quiet", "-v", "--verbose", "-s", "-x", "--exitfirst", "--no-header"})


def _narrow_pytest_key(rest: list[str]) -> str | None:
    targets = []
    for tok in rest:
        if tok in _PT_SAFE or tok.startswith("--tb="): continue
        if tok.startswith("-"): return None
        targets.append(tok)
    return f"pytest:{targets[0]}" if len(targets) == 1 and _is_exact_pytest_method(targets[0]) else None


def narrow_assertion_key(command: Any) -> str | None:
    """提取单一窄断言身份键；宽套件/模块/类/discover/多目标/过滤器/组合命令一律返回 ``None``。"""
    if not (tokens := _tokenize(command)): return None
    if (entry := _parse_python_entry(tokens)) is not None:
        kind, rest = entry
        if kind == "-m:unittest": return _narrow_unittest_key(rest)
        if kind == "-m:pytest": return _narrow_pytest_key(rest)
        if kind == "-c": return None if (not rest or _INLINE_SUITE_RE.search(rest[0])) else f"cmd:{' '.join(tokens)}"
        if kind == "script": return None if (not rest or _TEST_FILE_RE.search(rest[0])) else f"cmd:{' '.join(tokens)}"
        return None if kind in ("bare", "unknown_flag") else f"cmd:{' '.join(tokens)}"
    if tokens[0].replace("\\", "/").rsplit("/", 1)[-1].lower() in ("pytest", "pytest.exe"):
        return _narrow_pytest_key(tokens[1:])
    return f"cmd:{' '.join(tokens)}"


def pairing_key(drawing_id: Any, drawing_rev: Any, drawing_hash: Any, task_id: Any, cmd: Any) -> tuple[str, int, str, str, str] | None:
    """构造 A3 配对键：已钉图纸版本/哈希 + 完整任务坐标 + 同一窄断言命令（不含 intent）。"""
    drw, tid = _text(drawing_id), _text(task_id)
    if not drw or not tid or not _is_int(drawing_rev) or drawing_rev < 1 or not _is_hex64(drawing_hash): return None
    if "/" in tid:
        owner, _, bare = tid.partition("/")
        if owner != drw or not bare or "/" in bare: return None
        coord = tid
    else: coord = f"{drw}/{tid}"
    return (drw, drawing_rev, drawing_hash, coord, narrow) if (narrow := narrow_assertion_key(cmd)) is not None else None


def red_items_of(task: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """提取任务证据中非永久负例的修前红探针项。"""
    return [i for i in (task.get("evidence") or ()) if isinstance(i, Mapping) and not _text(i.get("expect_code"))
            and (i.get("intent") == "red" or (_is_int(i.get("expect_exit")) and i["expect_exit"] != 0))]


def receipt_candidates(events: Sequence[Mapping[str, Any]], target: str, basis: Mapping[str, Any] | None) -> tuple[list[str], str | None]:
    """按已验证派发事件与任务坐标产出候选收据相对路径（先 run/workers 再 dispatch/<target>）。"""
    did = _text(basis.get("dispatch_id")) if isinstance(basis, Mapping) else ""
    req = next((p for e in reversed(events) if isinstance(e, Mapping) and e.get("type") == "dispatch.requested"
                and isinstance(p := e.get("payload"), Mapping) and p.get("target") == target
                and (not did or p.get("dispatch_id") == did)), None)
    rels: list[str] = []
    if isinstance(req, Mapping) and isinstance(runner := req.get("runner"), Mapping) and (run_id := _safe_seg(runner.get("run_id"))):
        rels.append(f"run/workers/{run_id}/receipt.json")
    if "/" in target and all(_safe_seg(part) for part in target.split("/", 1)):
        rels.append(f"dispatch/{target}/receipt.json")
    return rels, (_text(req.get("dispatch_id")) if isinstance(req, Mapping) else None) or None


def receipt_gate_candidates(receipt: Mapping[str, Any], item: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """从 worker receipt 中筛出与红步骤同命令、同非零退出码的候选门记录。"""
    cmd, expect = item.get("cmd"), item.get("expect_exit")
    return [g for g in (receipt.get("gates") or ()) if isinstance(g, Mapping)
            and g.get("cmd") == cmd and _is_int(g.get("exit_code")) and g["exit_code"] == expect]


def resolved_dispatch_id(receipt: Mapping[str, Any], req_did: str | None, basis: Mapping[str, Any] | None, target: str) -> str:
    """确定收据归属的 dispatch_id（显式字段优先，不拿 basis 掩盖收据自带冲突 ID）。"""
    if own := _text(receipt.get("dispatch_id")): return own
    if req_did: return req_did
    if isinstance(basis, Mapping) and (bdid := _text(basis.get("dispatch_id"))): return bdid
    return f"dispatch:{target}"


def red_evidence_record(
    *, task: Mapping[str, Any], item: Mapping[str, Any], dispatch_id: str,
    receipt_sha256: str, actual_exit: int, output_sha256: str, evidence_path: str,
    before_impl: bool = True, verified: bool = True,
) -> dict[str, Any]:
    """构造标准化的已核验修前红证据记录（纯数据投影，无 I/O）。"""
    drawing, task_id = _text(task.get("drawing")), _text(task.get("task"))
    return {
        "drawing_id": drawing, "drawing_rev": task.get("drawing_rev"), "drawing_hash": task.get("drawing_hash"),
        "task": f"{drawing}/{task_id}", "gate_id": _text(item.get("id")), "dispatch_id": _text(dispatch_id),
        "receipt_sha256": receipt_sha256, "cmd": _text(item.get("cmd")), "expect_exit": item.get("expect_exit"),
        "actual_exit": actual_exit, "output_sha256": output_sha256, "evidence_path": _text(evidence_path),
        "before_impl": before_impl, "verified": verified,
    }


def verify_red_receipt(
    record: Any, *, drawing_id: str, drawing_rev: int, drawing_hash: str,
    task_label: str, gate_id: str, cmd: str, expect_exit: int, basis: Mapping[str, Any] | None = None,
) -> tuple[tuple[str, str, str, str] | None, str | None]:
    """按 ``worker_receipt._verify_red_evidence`` 同口径核验修前红收据；返回唯一消费键或拒绝原因。"""
    if not isinstance(record, Mapping):
        return None, "缺少既有派发收据证明修前红（red_refs 只是步骤引用，不能用修后复跑倒推修前失败）"
    if record.get("verified") is not True: return None, "修前红证据未通过收据核验"
    if record.get("before_impl") is not True: return None, "修前红证据不是修前记录（不早于实现文件）"
    if (record.get("drawing_id") != drawing_id or record.get("drawing_rev") != drawing_rev
            or record.get("drawing_hash") != drawing_hash or record.get("task") != task_label
            or record.get("gate_id") != gate_id):
        return None, "修前红收据的图纸版本/哈希、任务坐标或步骤 ID 不匹配"
    if _norm_cmd(record.get("cmd")) != _norm_cmd(cmd) or narrow_assertion_key(record.get("cmd")) is None:
        return None, "修前红收据命令与本步窄断言不一致"
    if (not _is_int(record.get("expect_exit")) or record["expect_exit"] != expect_exit
            or not _is_int(record.get("actual_exit")) or record["actual_exit"] != expect_exit or expect_exit == 0):
        return None, "修前红收据缺少匹配的非零实际退出码"
    did, ev_path, out_sha, rec_sha = _text(record.get("dispatch_id")), _text(record.get("evidence_path")), record.get("output_sha256"), record.get("receipt_sha256")
    if not did or not ev_path or not _is_hex64(out_sha) or not _is_hex64(rec_sha):
        return None, "修前红收据缺少派发 ID、输出路径或 64 位摘要"
    if basis is not None:
        if not isinstance(basis, Mapping) or closure_policy.acceptance_basis_violations(dict(basis)):
            return None, "task.accepted.basis 畸形，无法绑定修前红收据"
        if (basis["drawing_rev"] != drawing_rev or basis["drawing_hash"] != drawing_hash
                or basis["dispatch_id"] != did or basis["receipt_sha256"] != rec_sha or gate_id not in basis["red_refs"]):
            return None, "修前红收据与 task.accepted.basis 钉住的版本/哈希/派发/收据摘要或 red_refs 不一致"
    return (did, rec_sha, ev_path, out_sha), None


def _clean_green_result(res: Any, *, require_digest: bool = False) -> bool:
    if not isinstance(res, Mapping) or not _is_int(res.get("actual_exit")) or res["actual_exit"] != 0: return False
    if res.get("assertions_compromised") or res.get("isolation_violation") or res.get("self_skipped"): return False
    digest = res.get("output_sha256")
    return _is_hex64(digest) if require_digest else (digest is None or _is_hex64(digest))


def pair_red_green(
    item: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]], *,
    task: Mapping[str, Any], subject: str, actual: int,
    basis: Mapping[str, Any] | None = None, task_results: Mapping[str, Any] | None = None,
    red_evidence: Mapping[str, Any] | None = None,
    consumed_red: set[tuple[str, str, str, str]] | None = None,
    consumed_green: set[tuple[str, str]] | None = None,
    allow_legacy_unannotated: bool = False,
) -> dict[str, Any]:
    """A3 红绿配对单一权威：同任务、同窄断言的已核验修前红 + 干净修后绿。"""
    expect = item.get("expect_exit")
    if expected_code := _text(item.get("expect_code")):
        return _gap(subject, f"{subject} 声明了 expect_code={expected_code!r}，但实际退出 {actual}（无拒绝码）；永久负例不得翻绿")
    if not _is_int(actual) or actual != 0 or not isinstance(task_results, Mapping) or not _clean_green_result(task_results.get(subject)):
        return _gap(subject, f"{subject} 缺少干净的修后退出 0 记录（或结果受损），不能按红绿配对放行")
    cmd = _text(item.get("cmd"))
    if (narrow := narrow_assertion_key(cmd)) is None:
        return _gap(subject, f"{subject} 的命令不是单一窄断言（禁止宽套件/模块/类/discover/多目标/过滤器冒充配对）")
    drawing_id, task_id, ev_id = _text(task.get("drawing")), _text(task.get("task")), _text(item.get("id"))
    label = f"{drawing_id}/{task_id}"
    if not drawing_id or not task_id or not ev_id or subject != f"{label}/{ev_id}":
        return _gap(subject, f"{subject} 与任务坐标 {label}/{ev_id} 不一致（禁止跨任务/跨图配对）")
    schema_ver = schema_version(task.get("schema"))
    record = red_evidence.get(subject) if isinstance(red_evidence, Mapping) else None
    legacy_compat = allow_legacy_unannotated and schema_ver is not None and schema_ver < 7 and item.get("intent") is None and basis is None and record is None
    used_red = consumed_red if consumed_red is not None else set()
    used_green = consumed_green if consumed_green is not None else set()
    pkey, red_token = None, None
    if not legacy_compat:
        if (pkey := pairing_key(drawing_id, task.get("drawing_rev"), task.get("drawing_hash"), task_id, cmd)) is None:
            return _gap(subject, f"{subject} 缺少已钉图纸版本/哈希或完整任务坐标，无法构成配对键")
        if item.get("intent") != "red":
            return _gap(subject, f"{subject} 的 intent={item.get('intent')!r}，修前红步必须显式标为 intent=red")
        red_token, err = verify_red_receipt(record, drawing_id=drawing_id, drawing_rev=pkey[1], drawing_hash=pkey[2],
                                            task_label=label, gate_id=ev_id, cmd=cmd, expect_exit=expect, basis=basis)
        if err is not None or red_token is None: return _gap(subject, f"{subject} {err}")
        if red_token in used_red: return _gap(subject, f"{subject} 试图重复消费同一修前红证据（同一红证据不得构成多个红绿对）")
    norm_red, matched_id = _norm_cmd(cmd), None
    fail_reason = f"{subject} 实际退出 {actual}，期望 {expect}；本任务缺少同窄断言且 intent=green 的干净绿步骤配对"
    for other in evidence:
        if other is item or not isinstance(other, Mapping) or _text(other.get("expect_code")) or other.get("expect_exit") != 0: continue
        if narrow_assertion_key(other.get("cmd")) != narrow or _norm_cmd(other.get("cmd")) != norm_red: continue
        other_intent = other.get("intent")
        if not legacy_compat and other_intent != "green":
            fail_reason = f"{subject} 的同断言配对步 {other.get('id')} 必须显式标为 intent=green（实际 {other_intent!r}）"; continue
        if legacy_compat and other_intent not in (None, "green"): continue
        if not (pid := _text(other.get("id"))): continue
        if (label, pid) in used_green:
            fail_reason = f"{subject} 的绿步骤 {pid} 已被其他红绿对消费，不得重复配对"; continue
        if not _clean_green_result(task_results.get(f"{label}/{pid}"), require_digest=not legacy_compat):
            fail_reason = f"{subject} 的配对绿步骤 {pid} 缺少干净且可定位（含 64 位输出摘要）的退出 0 记录"; continue
        matched_id = pid; break
    if matched_id is None: return _gap(subject, fail_reason)
    if red_token is not None: used_red.add(red_token)
    used_green.add((label, matched_id))
    result: dict[str, Any] = {
        "level": "L1", "gap": False, "red_control_flipped": True, "subject": subject,
        "expect": expect, "actual": actual, "pair_id": matched_id, "policy_id": closure_policy.CURRENT_POLICY_ID,
        "detail": f"红绿配对通过：修前红({ev_id}, expect={expect}) + 修后绿({matched_id}, actual={actual})",
    }
    if pkey is not None: result["pairing_key"] = list(pkey)
    if red_token is not None: result["red_evidence_sha256"] = red_token[3]
    return result


def _is_registered_revision(block: Mapping[str, Any], ledger_events: Iterable[Mapping[str, Any]] | None,
                            registry_entries: Iterable[Mapping[str, Any]] | None) -> bool:
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not is_str(drawing_id) or not is_int(revision): return False
    try: digest = compute_drawing_hash(dict(block))
    except (TypeError, ValueError, KeyError): return False
    if ledger_events is not None:
        return any(
            is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
            and (p.get("drawing_id"), p.get("revision"), p.get("drawing_hash")) == (drawing_id, revision, digest)
            for ev in ledger_events
        )
    return any(is_dict(e) and (e.get("drawing_id"), e.get("revision"), e.get("drawing_hash")) == (drawing_id, revision, digest) for e in (registry_entries or ()))


def check_authoring_negatives(
    block: dict[str, Any], findings: list[dict[str, str]], *,
    version: int | None = None, task_versions: Sequence[int | None] | None = None,
    ledger_events: Iterable[Mapping[str, Any]] | None = None,
    registry_entries: Iterable[Mapping[str, Any]] | None = None,
) -> None:
    """A4 编写期负例阻断：对 ``@7+`` 新候选阻断孤立/宽套件 ``intent=red`` 与 W-08 型号 ``wiring[].negative``。"""
    resolved = version if version is not None else schema_version(block.get("schema"))
    if resolved is None or resolved < 7 or _is_registered_revision(block, ledger_events, registry_entries):
        return
    red_probe_cmds: set[str] = set()
    for pos, task in enumerate(tasks_of(block)):
        task_ver = task_versions[pos] if task_versions is not None else resolved
        if task_ver is None or task_ver < 7: continue
        steps = items(task.get("steps"))
        done_when = task.get("done_when") if is_dict(task.get("done_when")) else {}
        raw_ev = done_when.get("evidence")
        done_ids = {ref for ref in raw_ev if is_str(ref)} if isinstance(raw_ev, list) else set()
        used_greens: set[int] = set()
        for off, step in enumerate(steps):
            run = step.get("run") if is_dict(step) else None
            if not is_dict(run) or step.get("intent") != "red" or nonempty(run.get("expect_code")): continue
            cmd = run.get("cmd")
            if nonempty(cmd): red_probe_cmds.add(_norm_cmd(cmd))
            if (narrow := narrow_assertion_key(cmd)) is None:
                add(findings, E_STEP_INTENT, f"/tasks/{pos}/steps/{off}/run/cmd",
                    "intent=red 修前红探针必须使用单一窄断言命令，不得用宽套件/模块/类/discover/过滤器充当红探针")
                continue
            norm_red, pair_off = _norm_cmd(cmd), None
            for g_off, g_step in enumerate(steps):
                if g_off == off or g_off in used_greens or not is_dict(g_step) or g_step.get("intent") != "green": continue
                g_run = g_step.get("run")
                if not is_dict(g_run) or g_run.get("expect_exit") != 0 or nonempty(g_run.get("expect_code")): continue
                if narrow_assertion_key(g_run.get("cmd")) != narrow or _norm_cmd(g_run.get("cmd")) != norm_red: continue
                if g_run.get("id") not in done_ids: continue
                pair_off = g_off; break
            if pair_off is None:
                add(findings, E_STEP_INTENT, f"/tasks/{pos}/steps/{off}/run",
                    "intent=red（无 expect_code）缺少同任务、同窄断言且进入 done_when.evidence 的 intent=green 配对步骤")
            else: used_greens.add(pair_off)
    for idx, edge in enumerate(items(arch_of(block).get("wiring"))):
        negative = edge.get("negative")
        if not is_dict(negative) or not nonempty(neg_cmd := negative.get("cmd")): continue
        code, neg_exit = _strip_comment(neg_cmd), negative.get("expect_exit")
        if is_test_runner_command(code):
            if is_int(neg_exit) and neg_exit != 0:
                add(findings, E_STEP_INTENT, f"/architecture/wiring/{idx}/negative",
                    "wiring[].negative 用测试命令作永久负例时 expect_exit 必须为 0（由用例断言内层拒绝码），不得把修前会红、修好即绿的红探针当永久负例")
            elif narrow_assertion_key(code) is None:
                add(findings, E_STEP_INTENT, f"/architecture/wiring/{idx}/negative/cmd",
                    "wiring[].negative 不得用宽套件/模块/类/discover/过滤器充当永久负例（W-08 型号）；必须指到单一精确测试方法或固定坏输入 CLI")
        elif _norm_cmd(code) in red_probe_cmds:
            add(findings, E_STEP_INTENT, f"/architecture/wiring/{idx}/negative/cmd",
                "wiring[].negative 不得把本图修前红探针（intent=red 无 expect_code）当永久负例")
