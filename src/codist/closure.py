"""收口入口（DRW-0003/T02 D-02）：判据在账本锁外，只有 append 在锁内。

``check`` 只判不写（全绿 0 / 有缺口 2 / 用法输入错 3）；``confirm`` 先跑同一份
判据，有缺口退 2 且不写，全绿才在锁内 append 一条 ``milestone.closed``。已存在事件按
``milestone_id`` 幂等退 0 并输出“已收口”，不改写历史 digest（``check --json`` 的 ``event_digest_matches`` 报告漂移）。

证据复跑（含子命令自己取锁）都在锁外；会改写工作树或真账本布局的复跑命令
（``ledger rotate`` 无 ``--root``、带 ``--write`` 的生成物命令）在仓库副本上执行，
证据里记 ``isolated: true``，真仓库不被证据弄脏。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Collection
from datetime import date, datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import (
    alignment, arch_impact, arch_model, arch_schema, checklist, clock, closure_model, closure_policy, closure_red_receipt, debt_due,
    drawing_parse, drawing_prd, drawing_schema, evidence_waiver, gate_adjudication, gate_pairing, ledger_core, ledger_codes, ledger_shapes, ledger_store, ownership,
    plan_inputs, prd_consistency, ratchet_inputs, review_debt, run_debt, teaching, test_isolation,
    waiver_manifest, waiver_receipt_model, waiver_snapshot,
)
from .canonical import canonical_bytes, content_hash, sha256_hex
from .drawing_codes import DRAWING_CODES
from .entry_authority import FORWARD

EVIDENCE_TIMEOUT = 300
SUITE_TIMEOUT = 1800

def _evidence_timeout(argv: Sequence[str]) -> int:
    """整仓套件命令用 ``SUITE_TIMEOUT``；其余证据命令用 ``EVIDENCE_TIMEOUT``。

    认两种整仓命令：``python -m unittest discover ...`` 与裸 ``python -m unittest``
    （后者在本仓等价于 discover：它跑当前目录下发现到的全部用例）。其他形式
    仍按 ``EVIDENCE_TIMEOUT`` 判超时。
    """
    if (len(argv) < 3 or argv[0] != sys.executable
            or argv[1] != "-m" or argv[2] != "unittest"):
        return EVIDENCE_TIMEOUT
    if len(argv) == 3:
        return SUITE_TIMEOUT
    return SUITE_TIMEOUT if argv[3] == "discover" else EVIDENCE_TIMEOUT
CLOSURE_SCHEMA = "codist/closure@2"
PLAN_PATH = "docs/plan.milestones.json"
PROJECTION_NOTE = "事件级收口：事件是权威，本文件是投影。"
ACTOR = {"role": "validator", "id": "codist.closure"}

class InputError(Exception):
    """输入不可用（不是判据缺口）：CLI 以 3 退出。"""

    ALLOWED = frozenset({
        "E_BLOCK_MISSING", "E_BLOCK_NOT_JSON", "E_TYPE_MISMATCH", "E_REGISTRY_MISMATCH",
        "E_MILESTONE_UNKNOWN", "E_LEDGER_MISSING", "E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH",
    })

    def __init__(self, code: str, detail: str) -> None:
        if code not in self.ALLOWED:
            raise ValueError(f"未登记的输入错误码：{code}")
        self.code, self.detail = code, detail
        super().__init__(detail)

class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)

def _read_json(path: Path, label: str) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError("E_BLOCK_MISSING", f"读不到 {label}") from exc
    except (OSError, UnicodeError) as exc:
        raise InputError("E_BLOCK_MISSING", f"{label} 无法读取") from exc
    except ValueError as exc:
        raise InputError("E_BLOCK_NOT_JSON", f"{label} 不是合法 JSON") from exc

def _load_plan(root: Path) -> dict[str, Any]:
    data = _read_json(root / "docs" / "plan.milestones.json", PLAN_PATH)
    if not isinstance(data, dict):
        raise InputError("E_TYPE_MISMATCH", f"{PLAN_PATH} 必须是 JSON 对象")
    return data

def _load_prd(root: Path) -> dict[str, Any]:
    try:
        return plan_inputs.load_prd(root)
    except (OSError, UnicodeError, ValueError) as exc:
        raise InputError("E_BLOCK_MISSING", "prd/ 下没有可读的 codist-prd 机器块") from exc

def _load_blocks(root: Path) -> list[dict[str, Any]]:
    try:
        return ownership.registered_blocks(root)
    except RuntimeError as exc:
        raise InputError("E_REGISTRY_MISMATCH", "drawings/REGISTRY.json 不可用") from exc

def _projection_path(root: Path, milestone: str) -> Path:
    return root / "docs" / "closure" / f"{milestone}.json"

def _load_projection(root: Path, milestone: str) -> dict[str, Any]:
    path = _projection_path(root, milestone)
    if not path.is_file():
        return {}
    data = _read_json(path, f"docs/closure/{milestone}.json")
    if not isinstance(data, dict):
        raise InputError("E_TYPE_MISMATCH", f"docs/closure/{milestone}.json 必须是对象")
    return data


def _deferred(previous: Mapping[str, Any]) -> dict[str, list[Any]]:
    return {"ac_deferred": previous.get("ac_deferred") or [],
            "deferred": previous.get("deferred") or []}


def _events(root: Path) -> list[dict[str, Any]]:
    try:
        return ledger_store.Ledger(root).verified_events()
    except ledger_core.LedgerError as exc:
        raise InputError(exc.code, exc.detail) from exc


def _closed_event(events: Sequence[Mapping[str, Any]], milestone: str) -> dict[str, Any] | None:
    """该里程碑**最新**一条 ``milestone.closed``（append-only：旧事件保留为历史）。"""
    for event in reversed(events):
        payload = event.get("payload") or {}
        if event.get("type") == "milestone.closed" and payload.get("milestone_id") == milestone:
            return dict(event)
    return None


def _drawing_summary(events: Sequence[Mapping[str, Any]], drawing_ids: Collection[str] | None = None) -> dict[str, Any]:
    """Report the current close per drawing, using only the verified event snapshot."""
    closed: dict[str, Mapping[str, Any]] = {}
    for event in events:
        if event["type"] not in {"drawing.closed", "drawing.reopened"}:
            continue
        drawing_id = event["payload"]["drawing_id"]
        if drawing_ids is not None and drawing_id not in drawing_ids:
            continue
        if event["type"] == "drawing.reopened":
            closed.pop(drawing_id, None)
        else:
            closed[drawing_id] = event
    by_basis = {kind: 0 for kind in sorted(ledger_shapes.DRAWING_CLOSE_BASIS_FIELDS)}
    verified, closed_with_waiver = [], []
    for drawing_id, event in sorted(closed.items()):
        payload = event["payload"]
        basis = payload.get("basis", {"kind": "accepted_task"})
        kind = basis["kind"]
        by_basis[kind] += 1
        row = {"drawing_id": drawing_id, "revision": payload["revision"],
               "close_seq": event["seq"], "basis": basis}
        (verified if kind == "accepted_task" else closed_with_waiver).append(row)
    return {"counts": {"by_basis": by_basis, "verified": len(verified),
                       "closed_with_waiver": len(closed_with_waiver)},
            "verified": verified, "closed_with_waiver": closed_with_waiver}


def _scope(plan: Mapping[str, Any], milestone: str) -> list[str]:
    mapping = plan.get("requirement_milestone")
    if not isinstance(mapping, Mapping):
        raise InputError("E_TYPE_MISMATCH", f"{PLAN_PATH} 缺少 requirement_milestone")
    raw = plan.get("milestones")
    if raw is not None and not isinstance(raw, list):
        raise InputError("E_TYPE_MISMATCH", f"{PLAN_PATH} 的 milestones 必须是数组")
    reqs = sorted(r for r, assigned in mapping.items()
                  if isinstance(r, str) and assigned == milestone)
    known = {item.get("id") for item in (raw or [])
             if isinstance(item, Mapping)}
    if not reqs and milestone not in known:
        raise InputError("E_MILESTONE_UNKNOWN",
                         f"里程碑 {milestone} 不在 {PLAN_PATH} 的已确认划分里")
    return reqs


def _l1_inputs(root: Path, milestone: str, prd: Mapping[str, Any], blocks: Sequence[Mapping[str, Any]],
               deferred: Mapping[str, Any], req_ids: Sequence[str], *, today: date, manual_at: datetime | None = None) -> dict[str, Any]:
    tasks = gate_pairing.project_l1_tasks(blocks, milestone, drawing_schema.drawing_hash)
    prd_acs = {i.get("ac_id"): i for i in prd.get("acceptance") or () if isinstance(i, Mapping) and isinstance(i.get("ac_id"), str)}
    deferred_acs, acs = closure_model.deferred_index(deferred, "ac_deferred", "ac_id"), []
    for ac_id in closure_model.milestone_acs(prd, req_ids)[1]:
        verify = v if isinstance(v := (prd_acs.get(ac_id) or {}).get("verify"), Mapping) else {}
        entry = deferred_acs.get(ac_id)
        item: dict[str, Any] = {"ac_id": ac_id, "kind": verify.get("kind"), "deferred": entry is not None}
        if entry is not None: item.update({k: entry.get(k) for k in ("owner", "due_milestone", "destination")})
        elif item["kind"] == "command": item.update({k: verify.get(k) for k in ("cmd", "expect_exit", "expect_code")})
        elif item["kind"] == "cases":
            item["setup"] = [s for s in (verify.get("setup") or ()) if isinstance(s, str)] if isinstance(verify.get("setup"), list) else []
            item["cases"] = [{k: c.get(k) for k in ("id", "cmd", "expect_exit", "expect_code")} for c in (verify.get("cases") if isinstance(verify.get("cases"), list) else ()) if isinstance(c, Mapping)]
        elif item["kind"] == "manual":
            item["manual_status"] = checklist.manual_status(root, ac_id, milestone, today=today) if manual_at is None else (
                "verified" if _manual_acs_verified(root, (ac_id,), milestone, manual_at, today) else "unverified")
        elif item["kind"] == "file": item.update({"path": verify.get("path"), "contains": verify.get("contains")})
        acs.append(item)
    return {"milestone": milestone, "tasks": tasks, "acs": acs}

def _argv(cmd: Any) -> list[str] | None:
    if not isinstance(cmd, str) or not cmd.strip():
        return None
    tokens = cmd.split()
    if tokens and tokens[0] == "{python}":
        tokens[0] = sys.executable
    return tokens or None


def _is_closure_run(argv: Sequence[str]) -> bool:
    """Identify actual closure CLI invocation from argv."""
    for index, token in enumerate(argv[:-1]):
        if token == "-m" and argv[index + 1] == "codist.closure":
            return True
    return False


_DRAWING_MUTATORS = frozenset({"amend", "close", "reopen"})

_WRITE_COMMANDS: frozenset[tuple[str, str]] = frozenset({
    ("codist", "init"), ("codist.__main__", "init"), ("codist.prd", "confirm"),
    ("codist.prd", "register"), ("codist.arch", "register"), ("codist.arch", "rebuild"),
    ("codist.milestones", "confirm"), ("codist.closure", "confirm"), ("codist.sources", "init"),
    ("codist.ledger", "recover"), ("codist.drawing", "registry"), ("codist.review", "run"),
    ("codist.review", "request"), ("codist.review", "tick"), ("codist.review", "argue"),
    ("codist.review", "waive"), ("codist.flow", "dispatch"), ("codist.flow", "note"),
    ("codist.review_placeholder", "wake"),
})

_WRITE_ONLY_WITH_FLAGS: Mapping[tuple[str, str], frozenset[str]] = {("codist.claims", "init"): frozenset({"--write"})}
_WRITE_UNLESS_FLAGS: Mapping[str, frozenset[str]] = {"codist.plan": frozenset({"--check", "--stdout"})}

_READ_ONLY_FORMS: Mapping[tuple[str, str], frozenset[str]] = {
    ("codist.arch", "rebuild"): frozenset({"--dry-run"}),
    ("codist.drawing", "registry"): frozenset({"--check"}),
}


def _command_key(argv: Sequence[str]) -> tuple[str, str]:
    """Normalize a Python module invocation to its canonical module and subcommand."""
    if len(argv) < 3:
        return "", ""
    module = argv[2]
    offset = 3
    if module in ("codist", "codist.__main__"):
        forwarded = FORWARD.get(argv[3] if len(argv) > 3 else "")
        if forwarded is not None:
            module = forwarded[0]
            offset = 4
    return module, _positional_command(module, argv, offset)


_VALUE_OPTIONS: Mapping[str, frozenset[str]] = {
    "codist.sources": frozenset({"--root", "--project", "--prd", "--baseline"}),
    "codist.milestones": frozenset({"--root", "--prd", "--now"}),
}


def _flag_match(token: str, option: str) -> bool:
    """``token`` 是否是 ``option`` 的 argparse 前缀写法（如 ``--w`` for ``--write``）。

    argparse 默认接受**无歧义前缀**；只做前缀匹配，判不清时按命中处理（宁可多隔离
    一次，也不让写命令漏网）。``--`` 开头的取值 token（``--root=x``）由调用方另判。
    """
    if token == option:
        return True
    if not token.startswith("--"):
        return False
    return len(token) >= 3 and option.startswith(token)


def _flag_present(argv: Sequence[str], option: str) -> bool:
    """``option``（含 argparse 缩写形态、``=`` 形态）是否出现在 argv 里。"""
    for token in argv:
        name = token.split("=", 1)[0]
        if _flag_match(name, option):
            return True
    return False


def _option_value(argv: Sequence[str], option: str) -> str | None:
    """取 ``option`` 的最后一个值（支持 ``--opt v`` / ``--opt=v`` / ``--op=v``）。"""
    value: str | None = None
    for index, token in enumerate(argv):
        name, has_value, inline = token.partition("=")
        if not _flag_match(name, option):
            continue
        if has_value:
            value = inline
        elif index + 1 < len(argv):
            value = argv[index + 1]
    return value


def _positional_command(module: str, argv: Sequence[str], offset: int) -> str:
    """取模块后的第一个位置参数；仅对 :data:`_VALUE_OPTIONS` 里的模块跳选项取值。"""
    if offset >= len(argv):
        return ""
    value_options = _VALUE_OPTIONS.get(module)
    if value_options is None:
        return argv[offset]
    index = offset
    while index < len(argv):
        token = argv[index]
        if token.startswith("-"):
            name = token.split("=", 1)[0]
            takes_value = any(_flag_match(name, item) for item in value_options)
            index += 2 if takes_value and "=" not in token else 1
            continue
        return token
    return ""


def _is_write_command(argv: Sequence[str]) -> bool:
    """``(模块, 子命令)`` 是否落在写命令白名单里（只读形态不算）。"""
    key = _command_key(argv)
    if key in _WRITE_ONLY_WITH_FLAGS:
        return any(_flag_present(argv, flag) for flag in _WRITE_ONLY_WITH_FLAGS[key])
    if key in _WRITE_COMMANDS:
        read_only = _READ_ONLY_FORMS.get(key)
        return read_only is None or not any(
            _flag_present(argv, flag) for flag in read_only)
    always_write = _WRITE_UNLESS_FLAGS.get(key[0])
    if always_write is not None:
        return not any(_flag_present(argv, flag) for flag in always_write)
    return False


def _root_argument(argv: Sequence[str]) -> str | None:
    """Extract the last --root argument, matching argparse."""
    return _option_value(argv, "--root")


def _resolve_root_argument(value: str, base: Path) -> Path:
    """Resolve --root relative to the evidence working directory."""
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate.resolve()


def _under_fixtures(path: str, base: Path) -> bool:
    """Resolve the requested root and check that it is strictly under tests/fixtures."""
    try:
        candidate = _resolve_root_argument(path, base)
        fixtures = (base / "tests" / "fixtures").resolve()
        candidate_key = os.path.normcase(str(candidate))
        fixtures_key = os.path.normcase(str(fixtures))
        if candidate_key == fixtures_key:
            return False
        return os.path.commonpath([candidate_key, fixtures_key]) == fixtures_key
    except (OSError, ValueError, RuntimeError):
        return False


def _is_self_closure_run(argv: Sequence[str], base: Path) -> bool:
    """Skip only closure commands aimed at the same root; an unresolvable root fails closed."""
    if not _is_closure_run(argv) or ({"--help", "-h"} & set(argv)):
        return False
    value = _root_argument(argv)
    if value is None:
        return True
    try:
        target = _resolve_root_argument(value, base)
        own = Path(base).resolve()
    except (OSError, ValueError, RuntimeError):
        return True
    return os.path.normcase(str(target)) == os.path.normcase(str(own))


def _drawing_root_is_fixture(argv: Sequence[str], base: Path) -> bool:
    module, subcommand = _command_key(argv)
    if module != "codist.drawing" or subcommand not in _DRAWING_MUTATORS:
        return False
    value = _root_argument(argv)
    if value is None:
        return False
    return _under_fixtures(value, base)


def _needs_isolation(argv: Sequence[str], root: str | Path | None = None) -> bool:
    """Isolate known mutators; preserve the historical fixture rule for drawing mutators."""
    if len(argv) < 3 or argv[0] != sys.executable or argv[1] != "-m":
        return False
    if _flag_present(argv, "--help") or "-h" in argv:
        return False
    base = Path(root) if root is not None else Path.cwd()
    if _is_self_closure_run(argv, base):
        return False
    module, subcommand = _command_key(argv)
    if module == "codist.ledger" and subcommand == "rotate" and not _flag_present(
        argv, "--root"
    ):
        return True
    if _flag_present(argv, "--write"):
        return True
    if module == "codist.drawing" and subcommand in _DRAWING_MUTATORS:
        return _drawing_root_is_fixture(argv, base)
    return _is_write_command(argv)


def _drawing_check_writes(argv: Sequence[str]) -> bool:
    """Full drawing checks register; list checks are read-only."""
    module, subcommand = _command_key(argv)
    if module != "codist.drawing" or subcommand != "check":
        return False
    return _option_value(argv, "--stage") != "list"


def _needs_isolation_for_execution(
    argv: Sequence[str], root: str | Path | None = None
) -> bool:
    """Extend the public isolation predicate to full drawing checks."""
    if _flag_present(argv, "--help") or "-h" in argv:
        return False
    return _needs_isolation(argv, root) or _drawing_check_writes(argv)


def _map_path_token(token: str, root: Path, run_root: Path) -> str:
    """Remap absolute repository path arguments into the staged view."""
    try:
        candidate = Path(token)
        if not candidate.is_absolute():
            return token
        resolved = candidate.resolve()
        relative = resolved.relative_to(root.resolve())
        return str(run_root / relative)
    except (OSError, ValueError, RuntimeError):
        return token


def _remap_isolated_argv(
    argv: Sequence[str], root: Path, run_root: Path
) -> list[str]:
    """Map repository-local arguments to the isolated root."""
    result: list[str] = []
    for token in argv:
        if token.startswith("--") and "=" in token:
            name, value = token.split("=", 1)
            result.append(name + "=" + _map_path_token(value, root, run_root))
        else:
            result.append(_map_path_token(token, root, run_root))
    return result


def _isolated_root(root: Path, state: dict[str, Any]) -> Path:
    if state.get("root") is None:
        temporary = tempfile.TemporaryDirectory(prefix="codist-closure-")
        destination = Path(temporary.name) / "root"
        shutil.copytree(root, destination, ignore=shutil.ignore_patterns(
            ".git", "__pycache__", ".lock", ".tmp", "run"))
        state["temporary"], state["root"] = temporary, destination
    return state["root"]


def _env(root: Path) -> dict[str, str]:
    resolved = root.resolve()
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(PYTHONPATH=str(resolved / "src"), PYTHONIOENCODING="utf-8", PYTHONUTF8="1",
               GIT_OPTIONAL_LOCKS="0", GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(resolved.parent))
    return env


_TEMP_PATTERNS = (
    # 保持 seq 75 已冻结的摘要口径：Windows 路径一律换成 <path>（旧行为），
    # 另补 POSIX 临时目录（旧版漏了，codex P1-2）。
    re.compile(r"[A-Za-z]:[\\/][^\s\"']*"),
    re.compile(r"(?<![\w.])/(?:tmp|var/folders)/[^\s\"']*"),
)
# 只把已声明的易变元数据换成占位符；其余数字保留，用于 content_sha256（codex P1-2）。
_VOLATILE = (
    (re.compile(r"Ran \d+ tests? in [\d.]+s"), "Ran <n> tests in <t>s"),
    (re.compile(r"\b\d+ (事件|类|tests?|条)\b"), r"<n> \1"),
)


def _strip_temp(text: str, root: Path) -> str:
    for candidate in (str(root), str(root.resolve())):
        if candidate:
            text = text.replace(candidate, "<root>")
    for pattern in _TEMP_PATTERNS:
        text = pattern.sub("<tmp>", text)
    return text


def _lines(text: str) -> list[str]:
    result = []
    for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        stripped = line.strip()
        if stripped and set(stripped) <= set(".sFE"):
            line = "<progress>"
        result.append(line.rstrip())
    return result


def _normalize(text: str, root: Path) -> str:
    """稳定摘要：只保留命令/结果的结构，数字一律视为易变元数据。"""
    return "\n".join(re.sub(r"\d+", "#", line) for line in _lines(_strip_temp(text, root)))


def _normalize_content(text: str, root: Path) -> str:
    """内容摘要：只换掉已声明的易变元数据（耗时/用例数/事件数/临时路径），保留其他数字。"""
    text = _strip_temp(text, root)
    for pattern, replacement in _VOLATILE:
        text = pattern.sub(replacement, text)
    return "\n".join(_lines(text))


def _output_shas(stdout: bytes, stderr: bytes, root: Path) -> tuple[str, str]:
    text_out = stdout.decode("utf-8", "replace")
    text_err = stderr.decode("utf-8", "replace")
    stable = (_normalize(text_out, root) + "\n--stderr--\n" + _normalize(text_err, root))
    content = (_normalize_content(text_out, root)
               + "\n--stderr--\n" + _normalize_content(text_err, root))
    return sha256_hex(stable.encode("utf-8")), sha256_hex(content.encode("utf-8"))


def _command_receipt(out, err, root, actual_exit, isolated, *, guarded=False, cmd=None, exec_id=None):
    out.seek(0); err.seek(0)
    stdout, stderr = out.read(), err.read()
    stable, content = _output_shas(stdout, stderr, root)
    violation = actual_exit == test_isolation.DENIED_EXIT and (guarded or b"E_TEST_ISOLATION: fixed inputs" in stderr)
    return {"actual_exit": actual_exit, "isolated": isolated, "timeout": actual_exit is None, "exec_id": exec_id,
            "output_sha256": stable, "content_sha256": content, "isolation_violation": violation,
            "assertions_compromised": evidence_waiver.output_compromised(stdout, stderr),
            "runner_passed": gate_pairing.runner_output_passed(cmd, stdout, stderr),
            "actual_code": test_isolation.DENIED if violation else _stderr_code(stderr),
            "raw_output_sha256": sha256_hex(len(stdout).to_bytes(8, "big") + stdout + stderr)}


def _stderr_code(raw: bytes) -> str | None:
    """REQ-75：stderr 首行的拒绝码（``E_*`` / ``W_*``，冒号前）；没有就是 ``None``。"""
    line = (raw.decode("utf-8", "replace").replace("\r\n", "\n").split("\n") or [""])[0].strip()
    code, separator, _detail = line.partition(":")
    code = code.strip()
    if separator and code.startswith(("E_", "W_")):
        return code
    return None


_FIXED_PYTHON = r"""import json, os, runpy, sys
from pathlib import Path
args, root, runtime, refused = sys.argv[1:], Path.cwd().resolve(), Path(sys.base_prefix).resolve(), []
scratch = Path(os.environ['CODIST_WAIVER_SCRATCH']).resolve()
_raw_ws = json.loads(os.environ.get('CODIST_WAIVER_WS', '[]'))
ws_dirs = (*((root / p).resolve() for p in _raw_ws if p.endswith('/')), scratch)
ws_files = tuple((root / p).resolve() for p in _raw_ws if not p.endswith('/'))
locked = tuple((root / p).resolve() for p in json.loads(os.environ.get('CODIST_WAIVER_LOCKED', '[]')))
sys.path.insert(0, str(root / 'src'))
if (root / 'tests').is_dir() and not (root / 'tests/__init__.py').exists():
    import types; _t = types.ModuleType('tests'); _t.__path__ = [str(root / 'tests')]; sys.modules['tests'] = _t
_WR = ('os.remove', 'os.unlink', 'os.rename', 'os.replace', 'os.truncate', 'os.rmdir', 'os.mkdir', 'os.link', 'os.symlink')
def _in(p, bases): return any(p == b or p.is_relative_to(b) for b in bases)
def _can_write(p): return _in(p, ws_dirs) or any(p == f for f in ws_files)
def _hits_locked(ev, paths): return any(p == lp or p.is_relative_to(lp) or (ev != 'os.mkdir' and lp.is_relative_to(p)) for p in paths for lp in locked)
def audit(event, values):
    if event not in ('open', 'os.chdir', 'os.listdir', 'os.scandir', *_WR) or not isinstance(values[0], (str, bytes, os.PathLike)): return
    paths = [Path(os.fsdecode(values[0])).resolve()]
    if event in ('os.rename', 'os.replace', 'os.link', 'os.symlink') and len(values) > 1 and isinstance(values[1], (str, bytes, os.PathLike)): paths.append(Path(os.fsdecode(values[1])).resolve())
    if any(not _in(p, (root, runtime, scratch)) for p in paths): refused.append(paths[0]); raise PermissionError('undeclared fixed input')
    is_wr = event in _WR or (event == 'open' and ((isinstance(values[1], str) and any(c in values[1] for c in 'wax+')) or (len(values) > 2 and isinstance(values[2], int) and bool(values[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)))))
    if is_wr and (any(not _can_write(p) for p in paths) or _hits_locked(event, paths)): refused.append(paths[0]); raise PermissionError('immutable identity input')
sys.addaudithook(audit)
try:
    mode, *tail = args
    sys.argv = tail if mode == '-m' else [mode, *tail[1:]] if mode == '-c' else args
    if mode == '-m': runpy.run_module(tail[0], run_name='__main__', alter_sys=True)
    elif mode == '-c': exec(compile(tail[0], '<string>', 'exec'), {'__name__': '__main__'})
    else: runpy.run_path(mode, run_name='__main__')
finally:
    if refused: print('E_TEST_ISOLATION: fixed inputs', file=sys.stderr); raise SystemExit(42)
"""


def _is_close_unittest(argv: Sequence[str], state: Mapping[str, Any]) -> bool:
    # 收口证据跑在 staged 副本上，再把 unittest 证据二次包进隔离 bootstrap 是接线遗漏；AC-222/c2 由显式隔离测试自证。
    if not state.get("close_evidence") or state.get("waiver") or not argv or argv[0] != sys.executable:
        return False
    _flags, entry, unsupported = test_isolation._entrypoint(argv[1:])
    return not unsupported and entry[:2] == ["-m", "unittest"]


def _run_command(item: Mapping[str, Any], root: Path, state: dict[str, Any],
                 cache: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    cmd = item.get("cmd")
    key = cmd if isinstance(cmd, str) and cmd.strip() else None
    if cache is not None and key is not None and key in cache:
        return cache[key]
    argv = _argv(cmd)
    if argv is None:
        return {"actual_exit": None, "output_sha256": None, "actual_code": None,
                "content_sha256": None, "error": "命令为空"}
    if (source := state.get("source_root")) is not None: argv = _remap_isolated_argv(argv, source, root)
    if state.get("waiver") and (argv[0] != sys.executable or any(
            path.is_absolute() and not path.is_relative_to(root) or ".." in path.parts
            for arg in argv[1:] for path in (Path(arg.split("=", 1)[-1]),))):
        return {"actual_exit": None, "isolation_violation": True, "error": "命令输入不在宿主声明范围"}
    if _is_self_closure_run(argv, root):
        result = {"actual_exit": None, "isolated": False, "self_skipped": True,
                  "output_sha256": None, "actual_code": None, "content_sha256": None}
        if cache is not None and key is not None: cache[key] = result
        return result
    isolated = _needs_isolation_for_execution(argv, root)
    run_root = _isolated_root(root, state) if isolated else root
    if isolated: argv = _remap_isolated_argv(argv, root, run_root)
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            command = argv if _is_close_unittest(argv, state) else test_isolation.command(argv, root)
            guarded, env = command is not argv, _env(run_root)
            if state.get("waiver"):
                flags, entry, unsupported = test_isolation._entrypoint(command[1:])
                if unsupported or not entry: return {"actual_exit": None, "isolation_violation": True}
                scratch = state.get("scratch") or (run_root / ".waiver-tmp")
                scratch.mkdir(parents=True, exist_ok=True)
                env.update(TMP=str(scratch), TEMP=str(scratch), TMPDIR=str(scratch), HOME=str(scratch), USERPROFILE=str(scratch), PYTHONDONTWRITEBYTECODE="1",
                           CODIST_WAIVER_SCRATCH=str(scratch),
                           CODIST_WAIVER_WS=json.dumps(list(state.get("workspace") or waiver_manifest.DEFAULT_WORKSPACE)),
                           CODIST_WAIVER_LOCKED=json.dumps(list(state.get("locked") or ())))
                if guarded and entry[0] == str(test_isolation.SOURCE):
                    bootstrap = scratch / "src/codist/test_isolation.py"
                    bootstrap.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(test_isolation.SOURCE, bootstrap)
                    entry[0] = str(bootstrap)
                command = [sys.executable, *flags, "-c", _FIXED_PYTHON, *entry]
            done = subprocess.run(command, cwd=str(run_root), env=env, stdout=out, stderr=err,
                                  timeout=_evidence_timeout(argv), check=False)
            state["exec_seq"] = state.get("exec_seq", 0) + 1
            result = _command_receipt(out, err, run_root, done.returncode, isolated, guarded=guarded, cmd=cmd, exec_id=f"exec:{state['exec_seq']}")
        except subprocess.TimeoutExpired:
            result = _command_receipt(out, err, run_root, None, isolated, cmd=cmd)
        except OSError as exc:
            result = {"actual_exit": None, "output_sha256": None, "content_sha256": None,
                      "isolated": isolated, "error": str(exc), "actual_code": None}
    if cache is not None and key is not None:
        cache[key] = result
    return result


def _run_file(item: Mapping[str, Any], root: Path) -> dict[str, Any]:
    path, contains = item.get("path"), item.get("contains")
    if not isinstance(path, str) or not isinstance(contains, str):
        return {"actual": False, "actual_exit": None, "output_sha256": None}
    try:
        data = (root / path).read_bytes()
    except OSError:
        return {"actual": False, "actual_exit": 1, "output_sha256": None}
    actual = contains.encode("utf-8") in data
    return {"actual": actual, "actual_exit": 0 if actual else 1,
            "output_sha256": sha256_hex(data)}


def _run_cases(ac: Mapping[str, Any], root: Path, state: dict[str, Any]) -> dict[str, Any]:
    """Run setup in declaration order and stop on failure; case runs never share the command cache."""
    setup_results: list[dict[str, Any]] = []
    blocked, check = False, state.get("check_identity")
    for cmd in ac.get("setup") or []:
        result = _run_command({"cmd": cmd}, root, state)
        if check is not None: check()
        setup_results.append({"cmd": cmd, **result})
        if not closure_model.command_passed(result, 0, None, cmd=cmd): blocked = True; break
    case_results: dict[str, dict[str, Any]] = {}
    if not blocked:
        for case in ac.get("cases") or []:
            if isinstance(case_id := case.get("id"), str):
                case_results[case_id] = _run_command({"cmd": case.get("cmd")}, root, state)
                if check is not None: check()
    return {"setup": setup_results, "cases": case_results, "setup_failed": blocked}


def _run_evidence(inputs: Mapping[str, Any], root: Path, *, source_root: Path | None = None, check_identity: Any = None) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {"tasks": {}, "acs": {}}
    state: dict[str, Any] = {"temporary": None, "root": None, "source_root": source_root, "check_identity": check_identity, "close_evidence": True}
    cache: dict[str, dict[str, Any]] = {}
    try:
        for task in inputs["tasks"]:
            for item in task["evidence"]:
                results["tasks"][f"{task['drawing']}/{task['task']}/{item['id']}"] = _run_command(item, root, state, None if gate_pairing.needs_fresh_green_run(task, item) else cache)
                if check_identity is not None: check_identity()
        for ac in inputs["acs"]:
            if ac["deferred"]: continue
            if ac["kind"] == "command":
                results["acs"][ac["ac_id"]] = _run_command(ac, root, state, cache)
                if check_identity is not None: check_identity()
            elif ac["kind"] == "cases": results["acs"][ac["ac_id"]] = _run_cases(ac, root, state)
            elif ac["kind"] == "file": results["acs"][ac["ac_id"]] = _run_file(ac, root)
    finally:
        if state.get("temporary") is not None: state["temporary"].cleanup()
    return results


def check_debt_tables(
    root: Path,
    milestone: str,
    *,
    events: Sequence[Mapping[str, Any]],
    today: date,
    legacy_identities: Collection[debt_due.LegacyDueIdentity] | None = None,
) -> list[dict[str, Any]]:
    """M7B/REQ-156 & REQ-157：收口判三张 ARCH 侧双锚例外表、RUN-DEBT 与严格模块完备性。"""
    tables = plan_inputs.load_debt_tables(root)
    closed = debt_due.closed_milestones(events)
    gaps: list[dict[str, Any]] = []

    def add_gap(code: str, subject: str, detail: str) -> None:
        gaps.append({"level": "L0", "gap": True, "code": code, "subject": subject, "detail": detail})

    arch_block: dict[str, Any] | None = None
    arch_findings: list[dict[str, str]] = []
    if (root / "src" / "codist").is_dir():
        arch_block, arch_findings = plan_inputs.load_registered_arch(root)
        if arch_findings or arch_block is None:
            for item in arch_findings:
                add_gap(item["code"], item["path"], item["message"])
            if not arch_findings:
                add_gap("E_ARCH_SNAPSHOT_MISSING", "/arch", "存在 src/codist 但无已注册且可核验的 ARCH 快照")
        elif arch_block.get("schema") == arch_schema.SCHEMA:
            for item in arch_model.check_completeness(arch_block, root, allow_planned_on_disk=False):
                if item.get("severity") == "block":
                    add_gap(item["code"], item["path"], item["message"])
    arch_rev = arch_block.get("revision") if isinstance(arch_block, Mapping) and type(arch_block.get("revision")) is int else None

    for table_key, rel_path, shape_code, overdue_code in (
        ("layers", "arch/layers-allowlist.json", "E_ARCH_LAYER_IMPORT_INPUT", "E_ARCH_LAYER_IMPORT_OVERDUE"),
        ("clock", "arch/clock-allowlist.json", "E_ARCH_CLOCK_READ", "E_ARCH_CLOCK_READ"),
    ):
        table = tables[table_key]
        if table["error"]:
            add_gap(shape_code, rel_path, table["error"])
            continue
        for index, row in enumerate(table["rows"]):
            subject = f"{rel_path}#{index}"
            if not isinstance(row, Mapping) or "due" not in row:
                add_gap(shape_code, subject, f"{rel_path} 第 {index} 项缺少 due 字段")
                continue
            due, err = debt_due.parse_due(
                row["due"],
                path=f"{subject}/due",
                identity=debt_due.entry_identity(table_key, row),
                legacy_identities=legacy_identities,
            )
            if err is not None:
                code = err["code"] if err["code"] == "E_DEBT_DUE_BINDS_REV" else shape_code
                add_gap(code, subject, err["message"])
                continue
            assert due is not None
            if debt_due.anchors_milestone(due, milestone) or debt_due.is_overdue(due, closed, today, current_rev=arch_rev):
                add_gap(overdue_code, subject, debt_due.overdue_label(due, closed, today, closing_milestone=milestone))

    ratchet = tables["ratchet"]
    if ratchet["error"]:
        add_gap("E_ARCH_RATCHET", "arch/ratchet.json", ratchet["error"])
    else:
        for path_key, row in sorted(ratchet["rows"].items()):
            subject = f"arch/ratchet.json#{path_key}"
            if not isinstance(row, Mapping):
                add_gap("E_ARCH_RATCHET", subject, "棘轮条目必须是对象")
                continue
            if "path" in row and row["path"] != path_key:
                add_gap("E_ARCH_RATCHET", subject, "棘轮条目不允许行内 path 覆盖表键")
                continue
            if "due" not in row:
                continue
            due, err = debt_due.parse_due(
                row["due"],
                path=f"{subject}/due",
                identity=debt_due.entry_identity("ratchet", row, path_key=path_key),
                legacy_identities=legacy_identities,
            )
            if err is not None:
                code = err["code"] if err["code"] == "E_DEBT_DUE_BINDS_REV" else "E_ARCH_RATCHET"
                add_gap(code, subject, err["message"])
                continue
            assert due is not None
            if debt_due.anchors_milestone(due, milestone) or debt_due.is_overdue(due, closed, today, current_rev=arch_rev):
                add_gap("E_ARCH_RATCHET", subject, debt_due.overdue_label(due, closed, today, closing_milestone=milestone))

    debt = tables["run_debt"]
    if debt.malformed:
        for path_str, message in debt.malformed:
            add_gap("E_RUN_DEBT_MALFORMED", path_str, run_debt.malformed_message(path_str, message))
    elif debt.present and run_debt.is_expired(debt, today):
        if debt.items:
            for item in debt.items:
                add_gap("E_RUN_DEBT_EXPIRED", f"{item.drawing}/{item.task}/{item.run}",
                        run_debt.expired_message(item, debt))
        else:
            due_str = debt.due.isoformat() if debt.due is not None else "?"
            add_gap("E_RUN_DEBT_EXPIRED", "drawings/RUN-DEBT.json",
                    f"RUN-DEBT 已过期（due={due_str}，当前 {today.isoformat()}）")
    return gaps

def _ac_passed(ac_node: Mapping[str, Any], res: Mapping[str, Any] | None, *, root: Path, milestone: str, today: date | None) -> bool:
    v = ac_node.get("verify") if isinstance(ac_node.get("verify"), Mapping) else {}
    kind = v.get("kind")
    if kind == "manual":
        return today is not None and checklist.manual_status(root, str(ac_node.get("ac_id") or ""), milestone, today=today) == "passed"
    if not isinstance(res, Mapping) or res.get("self_skipped"):
        return False
    if kind == "command":
        return closure_model.command_passed(res, v.get("expect_exit"), v.get("expect_code"), cmd=v.get("cmd"))
    if kind == "file":
        return res.get("actual") is True
    cmap, cases = res.get("cases"), v.get("cases")
    return (kind == "cases" and not res.get("setup_failed") and isinstance(cmap, Mapping)
            and isinstance(cases, list) and bool(cases) and all(
                isinstance(case, Mapping) and isinstance(case_id := case.get("id"), str)
                and closure_model.command_passed(cmap.get(case_id), case.get("expect_exit"), case.get("expect_code"), cmd=case.get("cmd")) for case in cases))

def _retire_predicate_gap(base: Path, subj: str, block: Mapping[str, Any], item: Mapping[str, Any], prd: Mapping[str, Any], traces: Mapping[str, Any], prev_cache: dict[tuple[Any, Any], Any], events: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    kind = item["kind"]
    gap = lambda code, detail: {"level": "L1", "gap": True, "code": code, "subject": subj, "detail": detail}
    if kind == "additive_only":
        if isinstance(prd.get("revision"), int) and not isinstance(prd.get("revision"), bool) and prd["revision"] >= 2:
            key = (block.get("drawing_id"), block.get("revision"))
            if key not in prev_cache:
                prev_cache[key] = drawing_prd.previous_prd_block(block, prd, events, base / "prd")
            if prev_cache[key] is None:
                return gap("E_ALIGN_RETIRE_REQUIRED", "收口无法读取上一版 PRD，不能证明 additive_only")
            ok, reasons = alignment.is_additive_only(prev_cache[key], prd, traces.get("req_refs") or (), traces.get("ac_refs") or ())
            if not ok:
                return gap("E_ALIGN_RETIRE_REQUIRED", "收口复核 additive_only 失败：" + "；".join(reasons))
        return None
    rel = item["path"]
    try:
        raw = base / rel
        if not raw.parent.resolve().is_relative_to(base):
            return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
        is_link = raw.is_symlink()
        if kind == "absent_file" and is_link:
            return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}")
        target = raw.resolve()
        exists = is_link or target.exists()
    except (OSError, ValueError, RuntimeError) as exc:
        return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 路径无法解析 {rel}（{exc}）")
    if not target.is_relative_to(base):
        return gap("E_ALIGN_RETIRE_REQUIRED", f"retires 路径越界：{rel}")
    if kind == "absent_file":
        return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_file 未满足：文件仍存在 {rel}") if exists else None
    if not exists:
        return None
    if not target.is_file():
        return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 目标不是普通文件：{rel}")
    try:
        text = target.read_text(encoding="utf-8")
        if kind == "absent_symbol" and alignment.ast_has_symbol(text, item["symbol"]):
            return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_symbol 未满足：符号 {item['symbol']} 仍存在于 {rel}")
        if kind == "absent_literal" and item["literal"] in text:
            return gap("E_ALIGN_RETIRE_REQUIRED", f"absent_literal 未满足：字面量 {item['literal']!r} 仍存在于 {rel}")
    except (OSError, UnicodeError, SyntaxError) as exc:
        return gap("E_ALIGN_RETIRE_REQUIRED", f"{kind} 无法解析 {rel}（{exc}）")
    return None

def check_align_retires(
    root: Path, milestone: str, prd: Mapping[str, Any], blocks: Sequence[Mapping[str, Any]],
    ac_results: Mapping[str, Any], *, events: Sequence[Mapping[str, Any]] = (), strict: bool = True,
    deferred_acs: Mapping[str, Any] | None = None, today: date | None = None,
    fallback_results: dict[str, Any] | None = None, evidence_frozen: bool = False,
) -> list[dict[str, Any]]:
    """M7B T4 / REQ-155：收口时要求 ``kind:align`` 的目标 AC 实跑通过且全部 ``retires[]`` 成立。"""
    gaps, base = [], Path(root).resolve()
    prd_acs = {a["ac_id"]: a for a in (prd.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
    unreach = {i["ac_id"] for i in prd_consistency.unreachable_acs(prd, base)} if (strict and (base / "src").is_dir()) else set()
    state: dict[str, Any] = {"temporary": None, "root": None}
    prev_cache: dict[tuple[Any, Any], Any] = {}
    fallback = fallback_results if fallback_results is not None else {}
    try:
        for block in sorted(blocks, key=lambda b: str(b.get("drawing_id") or "")):
            if block.get("milestone") != milestone:
                continue
            did = str(block.get("drawing_id") or "")
            for task in block.get("tasks") or ():
                if not isinstance(task, Mapping) or task.get("kind") != "align":
                    continue
                subj = f"{did}/{task.get('task_id') or ''}"
                if rerrs := alignment.validate_retires(task, f"{subj}/retires"):
                    gaps.extend({"level": "L1", "gap": True, "code": e["code"], "subject": subj, "detail": e["message"]} for e in rerrs)
                    continue
                traces = task.get("traces") if isinstance(task.get("traces"), Mapping) else {}
                for item in (task.get("declarations") or {}).get("retires") or ():
                    if pgap := _retire_predicate_gap(base, subj, block, item, prd, traces, prev_cache, events):
                        gaps.append(pgap)
                for ac_id in sorted({a for a in (traces.get("ac_refs") or ()) if isinstance(a, str) and a}):
                    if deferred_acs and ac_id in deferred_acs:
                        gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 被延期，收口要求实跑通过"})
                        continue
                    node = prd_acs.get(ac_id)
                    if node is None or ac_id in unreach:
                        gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 缺失或不可达"})
                        continue
                    res = ac_results.get(ac_id)
                    if res is None:
                        res = fallback.get(ac_id)
                    if res is None and not evidence_frozen:
                        v = node.get("verify") if isinstance(node.get("verify"), Mapping) else {}
                        vk = v.get("kind")
                        res = _run_command(v, base, state) if vk == "command" else (_run_cases(v, base, state) if vk == "cases" else (_run_file(v, base) if vk == "file" else None))
                        fallback[ac_id] = res
                    if not _ac_passed(node, res, root=base, milestone=milestone, today=today):
                        gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 实跑未通过"})
    finally:
        if state.get("temporary") is not None:
            state["temporary"].cleanup()
    return gaps

read_repo_file = ledger_store._waiver_input_bytes
def _host_finding_hashes(root: Path, block: Mapping[str, Any] | None, code: Any, *, today: date | None, check_at: str | None) -> set[str]:
    if block is None or not isinstance(code, str): return set()
    if code == "E_RUN_DEBT_EXPIRED":
        debt = run_debt.load(root)
        if not debt.usable() or debt.malformed or run_debt.malformed_for_block(debt, block) or today is None or not run_debt.is_expired(debt, today): return set()
        return {h for item in debt.items if item.drawing == block.get("drawing_id") and item.rev == block.get("revision") for h in (
            closure_model.finding_hash({"level": "L0", "code": code, "subject": f"{item.drawing}/{item.task}/{item.run}", "detail": run_debt.expired_message(item, debt)}),
            sha256_hex(canonical_bytes({k: getattr(item, k) for k in run_debt.ITEM_KEYS} | {"due": debt.due.isoformat(), "owner": debt.owner})))}
    if code == "E_TEACHING_MISSING" and isinstance(block.get("milestone"), str):
        return {closure_model.finding_hash(g) for g in teaching.closure_gaps(root, block["milestone"], now=check_at) if g.get("code") == code}
    return waiver_receipt_model.review_debt_hashes(read_repo_file(root, review_debt.PATH.as_posix()), block, drawing_schema.drawing_hash(block)) if code == "E_REVIEW_DEBT_UNCONSUMED" else set()
def _manual_acs_verified(root: Path, ac_ids: Sequence[str], milestone: str, moment: datetime | None, day: date | None = None) -> bool:
    if moment is None: return False
    records, findings = checklist.load_manual(root, milestone)
    selected, verified = set(ac_ids), set()
    for offset, record in enumerate(records, 1):
        ac = record.get("ac_id")
        if not isinstance(ac, str) or ac not in selected:
            continue
        where = f"{checklist.manual_path(milestone)}:{offset}"
        if ac in verified or record.get("status") != "verified" or checklist._manual_issue(record, where, day or moment.date()):
            return False
        if not ledger_store.ledger_time_view.is_at_or_before(record.get("at"), moment):
            return False
        verified.add(ac)
    return not findings and verified == selected
def _waiver_source_map(block: Mapping[str, Any] | None, source: str | None) -> tuple[str | None, dict[str, str]]:
    primary = f"drawings/{block['drawing_id']}.md" if block else None
    return primary, ({primary: source} if (source is not None and primary is not None and source != primary) else {})
def _resolve_workspace(staged: Path, ws: Sequence[str], before: Mapping[str, str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    resolved_ws, extra_locked = set(), set()
    for raw in ws:
        target = staged / raw.rstrip("/")
        try:
            res = target.resolve()
            if not res.is_relative_to(staged) or (canon := res.relative_to(staged).as_posix()) == ".": continue
        except (OSError, ValueError): continue
        if res.is_file(): extra_locked.add(canon)
        else: resolved_ws.add(canon + ("/" if raw.endswith("/") else ""))
    ws_out = tuple(sorted(resolved_ws))
    return ws_out, tuple(sorted(set(waiver_snapshot.locked_in_writable(before, ws_out)) | extra_locked))
def waiver_assertions_sha256(root: Path, block: Mapping[str, Any] | None, prd_block: Mapping[str, Any] | None, events: Sequence[Mapping[str, Any]], payload: Mapping[str, Any], *, source: str | None = None) -> str:
    root_p, spec = Path(root).resolve(), waiver_receipt_model.rerun_spec(block, prd_block, payload)
    _, source_map = _waiver_source_map(block, source)
    snap = waiver_snapshot.identity_digest(ledger_store._waiver_tree(root_p, events, waiver=True), source_map)
    return waiver_manifest.assertions_digest(snap, spec["commands"], spec["file_checks"])
def run_waiver_rerun(root: Path, block: Mapping[str, Any] | None, prd_block: Mapping[str, Any] | None, events: Sequence[Mapping[str, Any]],
                     payload: Mapping[str, Any], *, source: str | None = None, check_at: str | None = None, today: date | None = None) -> tuple[bytes | None, waiver_receipt_model.HostRun]:
    model, root = waiver_receipt_model, Path(root).resolve()
    spec, refs = model.rerun_spec(block, prd_block, payload), model.successor_refs(block, events) if block else []
    primary, source_map = _waiver_source_map(block, source)
    review_path = evidence_waiver.review_report_path(events, payload)
    with tempfile.TemporaryDirectory(prefix="codist-waiver-") as directory:
        base_tmp = Path(directory).resolve(); staged, scratch = base_tmp / "tree", base_tmp / "scratch"
        staged.mkdir(); scratch.mkdir()
        try: root_files = ledger_store._waiver_tree(root, events, waiver=True, copy_to=staged)
        except OSError: root_files = {}
        staged_before = dict(root_files)
        for dst, src in sorted(source_map.items()):
            if (sraw := read_repo_file(staged, src)) is not None:
                t = staged / dst; t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(sraw)
                staged_before[dst] = sha256_hex(sraw)
        before = waiver_manifest.input_manifest(root_files, workspace=spec["workspace"], source_map=source_map)
        source_ok, fold = bool(root_files) and all(src in root_files for src in source_map.values()), os.name == "nt"
        ws, locked = _resolve_workspace(staged, before["workspace"], staged_before)
        mutated = [False]
        def check_id() -> None:
            if mutated[0]: return
            try:
                if waiver_snapshot.diff(staged_before, ledger_store._waiver_tree(staged, events, waiver=True), ws, fold_case=fold): mutated[0] = True
            except OSError: mutated[0] = True
        ledger = ledger_store.Ledger(staged); ledger.dir.mkdir(exist_ok=True); ledger.path.write_bytes(b"".join(canonical_bytes(e) + b"\n" for e in events))
        raw = read_repo_file(staged, primary) if primary else None
        fixed, errors = drawing_parse.parse_document_bytes(raw) if raw is not None else (None, [])
        fixed_prd, prd_errors = drawing_prd.read_prd_block(staged, fixed) if fixed else (None, [])
        intact = (source_ok and not errors and not prd_errors and fixed == block and fixed_prd == prd_block
                  and fixed_prd is not None and fixed["prd"]["hash"] == drawing_prd.prd_hash(fixed_prd))
        cmd_results, successors = {}, {}
        for _, did, _ in refs:
            target, errs = drawing_parse.parse_document_bytes(t_raw) if (t_raw := read_repo_file(staged, f"drawings/{did}.md")) is not None else (None, [])
            if target and not errs and target["drawing_id"] == did: successors[did] = (target, drawing_schema.drawing_hash(target))
        state = {"temporary": None, "root": None, "source_root": root, "waiver": True, "workspace": ws, "locked": locked, "scratch": scratch, "check_identity": check_id}
        try:
            for item in spec["commands"] if intact else ():
                if (key := item["id"]) in cmd_results: continue
                if (ac_id := key.split("/", 1)[0]) not in spec["case_groups"]: cmd_results[key] = _run_command(item, staged, state); check_id()
                else: cmd_results.update(model.case_receipts(ac_id, spec["commands"], _run_cases(spec["case_groups"][ac_id], staged, state)))
        finally:
            if state.get("temporary") is not None: state["temporary"].cleanup()
        file_results = {item["id"]: (raw is not None and item["contains"].encode() in raw) for item in spec["file_checks"] for raw in (read_repo_file(staged, item["path"]),)}
        eval_moment = evidence_waiver._iso_moment(check_at or ledger_store.utc_now_ms())
        eval_day = today or (eval_moment.date() if eval_moment else None)
        if spec["manual_acs"]: intact &= _manual_acs_verified(staged, spec["manual_acs"], block["milestone"], eval_moment, eval_day)
        finding_ok = payload.get("finding_hash") in _host_finding_hashes(staged, fixed, payload.get("finding_code"), today=eval_day, check_at=check_at)
        review_raw, debt_raw = (read_repo_file(root, review_path) if review_path else None), read_repo_file(staged, "reviews/P2-DEBT.json"); check_id()
    try: after_sha = waiver_snapshot.identity_digest(ledger_store._waiver_tree(root, events, waiver=True), source_map)
    except OSError: after_sha = ""
    receipt = model.build_rerun_receipt(payload, block=fixed, events=events, commands=spec["commands"], cmd_results=cmd_results, before_manifest=before,
        after_snapshot_digest=after_sha, assertions_sha256=waiver_manifest.assertions_digest(before["snapshot_digest"], spec["commands"], spec["file_checks"]),
        finding_verified=finding_ok, review_raw=review_raw, p2_debt_raw=debt_raw, ledger_ok=source_ok and not mutated[0], identity_mutated=mutated[0],
        file_checks=spec["file_checks"], file_results=file_results, successors=successors, inputs_complete=intact and spec["complete"])
    return review_raw, model.mint_host_run(before, canonical_bytes(receipt), eval_day=eval_day.isoformat() if eval_day else "")
def _unprotect_git_view(view: Path | None) -> None:
    if view is None or not view.exists(): return
    if os.name == "nt": subprocess.run(["icacls", str(view), "/remove:d", "*S-1-1-0", "/T", "/Q"], check=False, capture_output=True)
    for cur, _dirs, files in os.walk(view, topdown=True):
        for target, mode in ((cur, 0o700), *((os.path.join(cur, n), 0o600) for n in files)):
            try: os.chmod(target, mode)
            except OSError: pass
def _real_git_path(path: Path) -> Path | None:
    try:
        if path.is_symlink() or path.is_junction(): return None
        resolved = path.resolve(strict=True)
        return resolved if os.path.normcase(os.path.abspath(path)) == os.path.normcase(str(resolved)) else None
    except OSError: return None
def _valid_alternates(objects_dir: Path) -> bool:
    info = objects_dir / "info"
    if not (info.exists() or info.is_symlink()): return True
    if _real_git_path(info) is None: return False
    alt = info / "alternates"
    if not (alt.exists() or alt.is_symlink()): return True
    if (real_alt := _real_git_path(alt)) is None or not real_alt.is_file(): return False
    for raw in real_alt.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"): continue
        if line.startswith('"') or "\x00" in line: return False
        target = _real_git_path(Path(line) if Path(line).is_absolute() else (objects_dir / line))
        if target is None or not target.is_dir() or (target / "info/alternates").exists() or (target / "info/alternates").is_symlink(): return False
    return True
def _stage_git_view(root: Path, staged: Path) -> Path | None:
    """在 staged 下构建只读 Git 视图（alternates 借用对象库，不复制 .git、不计入输入身份、禁写 refs/index/replace）。"""
    root = root.resolve()
    if (marker := _real_git_path(root / ".git")) is None: return None
    try:
        if marker.is_dir(): git_dir = marker
        elif marker.is_file():
            prefix, _, value = (marker.read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].partition(": ")
            if prefix != "gitdir" or not value.strip() or "\x00" in value: return None
            if (git_dir := _real_git_path(root / value.strip())) is None or not git_dir.is_dir(): return None
        else: return None
        cd_raw = git_dir / "commondir"
        if cd_raw.exists() or cd_raw.is_symlink():
            if (cd_file := _real_git_path(cd_raw)) is None or not cd_file.is_file(): return None
            rel_cd = cd_file.read_text(encoding="utf-8", errors="replace").strip()
            if not rel_cd or "\x00" in rel_cd or (common := _real_git_path(git_dir / rel_cd)) is None or not common.is_dir(): return None
        else: common = git_dir
    except OSError: return None
    objects_dir, head_file = _real_git_path(common / "objects"), _real_git_path(git_dir / "HEAD")
    if objects_dir is None or not objects_dir.is_dir() or head_file is None or not head_file.is_file(): return None
    alt_text = objects_dir.as_posix()
    if any(ch in alt_text for ch in ("\n", "\r", "\x00")) or alt_text.startswith(("#", '"')) or not _valid_alternates(objects_dir): return None
    cfg_raw, packed_raw = common / "config", common / "packed-refs"
    if (cfg_raw.exists() or cfg_raw.is_symlink()) and _real_git_path(cfg_raw) is None: return None
    if (packed_raw.exists() or packed_raw.is_symlink()) and _real_git_path(packed_raw) is None: return None
    dst = staged / ".git"
    try:
        (dst / "objects/info").mkdir(parents=True, exist_ok=True); (dst / "refs").mkdir(exist_ok=True)
        (dst / "objects/info/alternates").write_bytes((alt_text + "\n").encode("utf-8"))
        (dst / "HEAD").write_bytes(head_file.read_bytes())
        cfg_src = cfg_raw.read_text(encoding="utf-8", errors="replace") if cfg_raw.is_file() else ""
        cfg = "[core]\n\trepositoryformatversion = 1\n\tfilemode = false\n\tbare = false\n[extensions]\n\tobjectformat = sha256\n" if re.search(r"objectformat\s*=\s*sha256", cfg_src, re.I) else "[core]\n\trepositoryformatversion = 0\n\tfilemode = false\n\tbare = false\n"
        (dst / "config").write_bytes(cfg.encode("utf-8"))
        if packed_raw.is_file():
            kept, skip_peel = [], False
            for line in packed_raw.read_bytes().splitlines(keepends=True):
                if line.startswith(b"^"):
                    if not skip_peel: kept.append(line)
                    continue
                skip_peel = b" refs/replace/" in line
                if not skip_peel: kept.append(line)
            (dst / "packed-refs").write_bytes(b"".join(kept))
        for ref_raw in (common / "refs", *((git_dir / "refs",) if git_dir != common else ())):
            if (ref_base := _real_git_path(ref_raw)) is None or not ref_base.is_dir(): continue
            for cur, dirs, files in ref_base.walk(follow_symlinks=False):
                dirs[:] = [d for d in sorted(dirs) if d != "replace" and not (cur / d).is_symlink() and not (cur / d).is_junction()]
                rel_d = cur.relative_to(ref_base); (dst / "refs" / rel_d).mkdir(parents=True, exist_ok=True)
                for name in sorted(files):
                    src_f = cur / name
                    if not name.endswith(".lock") and not src_f.is_symlink() and src_f.is_file(): (dst / "refs" / rel_d / name).write_bytes(src_f.read_bytes())
        for cur, _dirs, files in os.walk(dst, topdown=False):
            for name in files: os.chmod(os.path.join(cur, name), 0o444)
            if os.name != "nt": os.chmod(cur, 0o555)
        if os.name == "nt": subprocess.run(["icacls", str(dst), "/deny", "*S-1-1-0:(OI)(CI)(WD,AD,WEA,WA,DC,DE)", "/Q"], check=True, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        _unprotect_git_view(dst); raise
    return dst
def _closure_tree(root: Path, *, copy_to: Path | None = None) -> dict[str, str]:
    return ledger_store._waiver_tree(root, waiver=False, copy_to=copy_to)
def _collect(root: Path, milestone: str, *, today: date, strict: bool = True, now: str | None = None,
             check_at: str | None = None, settle=None) -> Any:
    root, events = root.resolve(), _events(root.resolve())
    with tempfile.TemporaryDirectory(prefix="codist-close-input-") as directory:
        staged = Path(directory).resolve() / "tree"; staged.mkdir()
        try:  # staged 镜像源树 run/ 空目录（不复制内容、不进输入身份），否则"run/ 必须存在"的卫生判据在收口环境不可判。
            before_files = _closure_tree(root, copy_to=staged)
            if not (run_dir := root / "run").is_symlink() and not run_dir.is_junction() and run_dir.is_dir(): (staged / "run").mkdir(parents=True, exist_ok=True)
        except OSError as exc: raise InputError("E_HEAD_MISMATCH", f"无法完整遍历收口工作树：{exc}") from exc
        for p in sorted((root / "ledger").rglob("*.jsonl")) + ([root / "ledger/HEAD.json"] if (root / "ledger/HEAD.json").is_file() else []):
            t = staged / p.relative_to(root); t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(p.read_bytes())
        if _events(staged) != events: raise InputError("E_HEAD_MISMATCH", "收口固定输入时账本头发生变化")
        try: git_view = _stage_git_view(root, staged)
        except (OSError, subprocess.SubprocessError) as exc: raise InputError("E_HEAD_MISMATCH", f"构建只读 Git 视图失败：{exc}") from exc
        try:
            try: ws = waiver_snapshot.normalize_workspace(waiver_receipt_model.rerun_spec(None, _load_prd(staged), {})["workspace"])
            except InputError: ws = waiver_snapshot.normalize_workspace()
            ws, _ = _resolve_workspace(staged, ws, before_files)
            mutated, fold = [False], os.name == "nt"
            def check_id() -> None:
                if mutated[0]: return
                try:
                    if waiver_snapshot.diff(before_files, _closure_tree(staged), ws, fold_case=fold): mutated[0] = True
                except OSError: mutated[0] = True
            proofs = {} if settle is not None else None
            data = _collect_fixed(staged, root, events, milestone, today=today, strict=strict, now=now,
                                  check_at=check_at, check_identity=check_id, proofs=proofs)
            try: drifted = bool(waiver_snapshot.diff(before_files, _closure_tree(staged), ws, fold_case=fold))
            except OSError as exc: raise InputError("E_HEAD_MISMATCH", f"收口复扫工作树失败：{exc}") from exc
            if mutated[0] or drifted: raise InputError("E_HEAD_MISMATCH", "证据命令改写了已固定的收口输入")
            data["input_snapshot"] = waiver_snapshot.identity_digest(before_files)
            if settle is not None:
                def recheck(stamp):
                    return _collect_fixed(staged, root, events, milestone, today=today, strict=strict,
                                          now=stamp, check_at=stamp,
                                          proofs=proofs, evidence_frozen=True)
                return settle(data, recheck)
            return data
        finally:
            _unprotect_git_view(git_view)
class _ClosureProofMissing(LookupError):
    """A locked decision requires a receipt that must be prepared outside the lock."""

def _collect_fixed(root, original, events, milestone, *, today, strict, now, check_at,
                   check_identity=None, proofs=None, evidence_frozen=False):
    plan, prd, blocks, previous = _load_plan(root), _load_prd(root), _load_blocks(root), _load_projection(root, milestone)
    deferred, req_ids = _deferred(previous), _scope(plan, milestone)
    ac_ids = closure_model.milestone_acs(prd, req_ids)[1]
    unreachable = [i for i in (prd_consistency.unreachable_acs(prd, root) if strict and (root / "src").is_dir() else []) if i.get("ac_id") in set(ac_ids)]
    l0 = closure_model.l0_closure({"milestone": milestone, "requirement_milestone": plan["requirement_milestone"]}, prd, blocks, deferred)
    manual_at = ledger_store.ledger_time_view.require_at(stamp) if (stamp := check_at or now) else None
    visible = ledger_store.ledger_time_view.visible_prefix(events, manual_at)
    inputs = _l1_inputs(root, milestone, prd, blocks, deferred, req_ids, today=today, manual_at=manual_at)
    if evidence_frozen:
        results = dict(proofs["results"])
    else:
        results = _run_evidence(inputs, root, source_root=original, check_identity=check_identity)
        if proofs is not None: proofs["results"] = dict(results)
    task_bases = closure_policy.extract_task_bases(visible)
    results["red_evidence"], red_timing_map = closure_red_receipt.collect_red_evidence(original, inputs, visible, task_bases)
    l1_gaps = (unreachable_gaps := closure_model.unreachable_ac_gaps(unreachable)) + closure_model.l1_closure(inputs, results, task_policies=gate_pairing.l1_task_policies(inputs, task_bases), task_bases=task_bases)
    l1_green = not any(item.get("gap") for item in l1_gaps)
    findings = l0 + l1_gaps + teaching.closure_gaps(root, milestone, now=now) + check_debt_tables(root, milestone, events=visible, today=today)
    findings.extend(check_align_retires(root, milestone, prd, blocks, results["acs"], events=visible, strict=strict,
                                        deferred_acs=closure_model.deferred_index(deferred, "ac_deferred", "ac_id"), today=today,
                                        fallback_results=proofs.setdefault("align", {}) if proofs is not None else None,
                                        evidence_frozen=evidence_frozen))
    portable = lambda row: {key: _strip_temp(value, root) if isinstance(value, str) else value for key, value in row.items()}
    findings = sorted((portable(item) for item in findings), key=lambda i: (str(i.get("level")), 0 if i.get("gap") else 1, str(i.get("subject")), str(i.get("detail"))))
    check_ts = check_at or now or f"{today.isoformat()}T00:00:00+00:00"
    def rerun(block, payload):
        prd_block = drawing_prd.read_prd_block(root, block)[0]
        if proofs is not None:
            manual = waiver_receipt_model.rerun_spec(block, prd_block, payload)["manual_acs"]
            verified = not manual or _manual_acs_verified(root, manual, block["milestone"], evidence_waiver._iso_moment(check_ts), today)
            key = (canonical_bytes(payload), verified, len(visible))
            if evidence_frozen:
                if key not in proofs: raise _ClosureProofMissing()
                return proofs[key]
        raw, witness = run_waiver_rerun(root, block, prd_block, visible, payload, check_at=check_ts, today=today)
        receipt = (raw, json.loads(witness.receipt))
        if proofs is not None: proofs[key] = receipt
        return receipt
    findings, adjudicated = gate_adjudication.fold_milestone_findings(
        visible, findings, blocks=blocks, check_at=check_ts, drawing_hash_fn=drawing_schema.drawing_hash,
    )
    findings, waived = evidence_waiver.apply_milestone_waivers(visible, findings, l1_green=l1_green, blocks=blocks, check_at=check_ts,
        finding_hash_fn=closure_model.finding_hash, drawing_hash_fn=drawing_schema.drawing_hash, run_rerun_fn=rerun)
    self_skipped = sorted(k for group in ("tasks", "acs") for k, v in results[group].items() if isinstance(v, Mapping) and v.get("self_skipped"))
    entries = closure_model.evidence_entries(inputs, results, deferred, findings)
    base_summary = [portable(row) for row in closure_model.summary_entries(entries)]
    columns = closure_model.three_column_report(base_summary, waived, closure_model.r1_exceptions(plan_inputs.load_debt_tables(root)), full_entries=entries)
    policy_columns = closure_policy.evaluate_two_columns(inputs, results, task_bases=task_bases, evaluate_l1=closure_model.l1_closure, extra_l1_findings=unreachable_gaps, normalize=portable)
    summary = [portable(row) for row in closure_model.decision_summary(base_summary, columns, adjudicated)]
    return {
        "milestone": milestone, "findings": findings, "columns": columns, "policy_columns": policy_columns, "adjudicated": adjudicated,
        "gaps": [item for item in findings if item.get("gap")],
        "entries": entries, "summary": summary, "digest": closure_model.evidence_digest(summary, findings),
        "legacy_digest": closure_model.legacy_evidence_digest(entries),
        "ledger_head": (events[-1]["seq"], events[-1]["hash"]) if events else (0, ledger_core.ZERO_HASH),
        "red_timing": [red_timing_map[s] for s in sorted({f["subject"] for f in findings if f.get("red_control_flipped")}) if s in red_timing_map],
        "event": _closed_event(visible, milestone), "previous": previous,
        "deferred": deferred,
        "red_control_flipped": [f for f in findings if f.get("red_control_flipped")],
        "self_skipped": self_skipped,
        "drawing_closures": _drawing_summary(visible, {
            block["drawing_id"] for block in blocks if block.get("milestone") == milestone
        }),
        "counts": {"reqs": len(req_ids), "acs": len(ac_ids),
                   "task_evidence": sum(len(t["evidence"]) for t in inputs["tasks"]),
                   "ac_evidence": len(ac_ids),
                   "case_evidence": sum(len(ac.get("cases") or []) for ac in inputs["acs"] if not ac.get("deferred") and ac.get("kind") == "cases"),
                   "setup_evidence": sum(len(ac.get("setup") or []) for ac in inputs["acs"] if not ac.get("deferred") and ac.get("kind") == "cases"),
                   "command_substitutions": sum(1 for e in visible if isinstance(e, Mapping) and e.get("type") == "note.recorded" and isinstance(e.get("payload"), Mapping) and e["payload"].get("kind") == "command_substitution" and isinstance(e.get("object"), Mapping) and e["object"].get("kind") == "ac" and e["object"].get("id") in ac_ids)},
    }

def _public(data: Mapping[str, Any], command: str, *, appended: bool = False,
            idempotent: bool = False) -> dict[str, Any]:
    event = data.get("event")
    stored = ((event or {}).get("payload") or {}).get("evidence_digest")
    return {
        "milestone": data["milestone"], "command": command, "ok": not data["gaps"],
        "gaps": data["gaps"], "findings": data["findings"], "digest": data["digest"],
        "content_digest": data["digest"], "digest_basis": closure_model.DIGEST_BASIS,
        "closed": event is not None,
        "event_digest_matches": _matches(data, stored) if event else None,
        "event_digest_basis": closure_model.historical_digest_basis(stored, data["digest"], data.get("legacy_digest")),
        "event": None if event is None else {
            "seq": event.get("seq"), "at": event.get("at"), "evidence_digest": stored},
        "deferred": {
            "reqs": sorted(closure_model.deferred_index(
                data["deferred"], "deferred", "req_refs")),
            "acs": sorted(closure_model.deferred_index(
                data["deferred"], "ac_deferred", "ac_id"))},
        "counts": data["counts"], "columns": data.get("columns"), "policy_columns": data.get("policy_columns"), "adjudicated": list(data.get("adjudicated") or []), "red_control_flipped": data["red_control_flipped"],
        "drawing_closures": data.get("drawing_closures"),
        "self_skipped": list(data.get("self_skipped") or []),
        "evidence": list(data.get("summary") or []),
        "appended": appended, "idempotent": idempotent,
    }

def _matches(data: Mapping[str, Any], stored: str | None) -> bool:
    return closure_model.historical_digest_basis(stored, data["digest"], data.get("legacy_digest")) is not None

def _confirm_matches(data: Mapping[str, Any], stored: str | None) -> bool:
    if stored == data["digest"]: return True
    cols = data.get("columns") or {}
    return not (cols.get("waived") or cols.get("ratchet_exceptions") or data.get("adjudicated")) and _matches(data, stored)


def _print_text(data: Mapping[str, Any], command: str, *, appended: bool = False, idempotent: bool = False) -> None:
    del idempotent
    counts = data["counts"]
    print(f"{data['milestone']} 判据：L0 {counts['reqs']} REQ / {counts['acs']} AC；L1 {counts['task_evidence']} 任务证据 / {counts['ac_evidence']} AC 证据")
    if summary := data.get("drawing_closures"):
        print("图级收口：" + " / ".join(f"{kind} {count}" for kind, count in summary["counts"]["by_basis"].items()))
    if gaps := data["gaps"]:
        print(f"缺口 {len(gaps)}：")
        for gap in gaps:
            print(f"- {gap.get('code') or 'E_MILESTONE_NOT_READY'} [{gap['level']}] {gap['subject']}: {gap['detail']}")
        for code in sorted({gap.get("code") or "E_MILESTONE_NOT_READY" for gap in gaps}):
            if (registered := DRAWING_CODES.get(code)) is not None: print(f"fix({code}): {registered.fix}")
    else: print("缺口 0")
    if skipped := list(data.get("self_skipped") or []):
        print(f"自指跳过 {len(skipped)} 条（未执行，不算已验证）：")
        for subject in skipped: print(f"- {subject}: closure 不能把自己的收口当证据复跑")
    if cases := [e for e in data.get("evidence") or [] if isinstance(e, Mapping) and e.get("kind") in ("setup", "case")]:
        print(f"逐条执行（setup {sum(1 for e in cases if e.get('kind') == 'setup')} 条 / case {sum(1 for e in cases if e.get('kind') == 'case')} 条）：")
        for entry in cases:
            verdict = "未执行" if (not entry.get("executed") and entry.get("kind") == "case") else ("通过" if entry.get("ok") else "未通过")
            print(f"- {entry.get('id')}: 实际 {entry.get('actual_exit')} 期望 {entry.get('expect_exit')} → {verdict}")
    for flip in data["red_control_flipped"]:
        print(f"红转绿控制（不算缺口）：{flip['subject']} expect={flip['expect']} actual={flip['actual']} pair={flip['pair_id']}")
    if cols := data.get("columns"):
        for line in closure_model.format_three_columns(cols): print(line)
    if pcols := data.get("policy_columns"): print("\n".join(closure_policy.format_two_columns(pcols)))
    event = data.get("event")
    print(f"内容摘要：{data.get('digest', data.get('content_digest'))}")
    if command == "check":
        print("已收口" if event else "未收口（判据与事件无关）")
        if event:
            stored = (event.get("payload") or {}).get("evidence_digest")
            print(f"  seq {event.get('seq')} at {event.get('at')} digest {stored}")
            if not _matches(data, stored):
                print(f"  注意：本轮证据摘要 {data['digest']} 与历史事件不一致（事件是历史事实，不改写；见 --json 的 event_digest_matches）")
    elif not gaps:
        if appended: print("已写入 milestone.closed")
        elif event:
            print("已收口（未追加事件）")
            if not _matches(data, (event.get("payload") or {}).get("evidence_digest")):
                print("  注意：本次证据摘要与历史事件不一致；事件是权威，见 --json 的 event_digest_matches")
        else: print("未追加事件")

def run_cases(
    ac: Mapping[str, Any], root: str | Path, state: dict[str, Any] | None = None,
    *, now: str | None = None,
) -> dict[str, Any]:
    """先判收口门再跑 AC 的 setup 和 cases，返回证据以及 refused 列表。

    门禁拒绝时不执行命令，返回 setup_failed=True 和空 cases。
    """
    from . import review_checks

    root_path = Path(root)
    verdict = review_checks.gates(root_path, now=now)["closure"]
    if verdict["verdict"] == "fail":
        return {
            "setup": [], "cases": {}, "setup_failed": True,
            "refused": list(verdict["findings"]),
        }
    result = _run_cases(ac, root_path, state or {"temporary": None, "root": None})
    result["refused"] = []
    return result

def _review_debt_findings(root: Path, now: str | None) -> list[dict[str, str]]:
    from . import review_checks
    return review_checks.gates(root, now=now)["closure"]["findings"]

def _review_debt_gate(root: Path, *, now: str | None = None) -> int | None:
    if not (findings := _review_debt_findings(root, now)):
        return None
    for item in findings:
        code = item.get("code") or "E_MILESTONE_NOT_READY"
        print(f"{code}: {item.get('path')}: {item.get('message')}", file=sys.stderr)
        if code == "E_REVIEW_DEBT_SHAPE":
            print("fix: 按 codist/p2-debt@1 修：items[] 每条带 "
                  "id/severity/status/owner/due/artifact/summary", file=sys.stderr)
            continue
        registered = DRAWING_CODES.get(code)
        if registered is not None:
            print(f"fix: {registered.fix}", file=sys.stderr)
    return 2

def check(milestone: str, root: Path, as_json: bool = False, *, now: str) -> int:
    if not isinstance(now, str): raise ValueError("closure 的 now 必须是带时区的 ISO-8601 字符串")
    today, root = arch_impact.clock_arg(now).date(), Path(root).resolve()
    if (blocked := _review_debt_gate(root, now=now)) is not None: return blocked
    data = _collect(root, milestone, today=today, now=now, check_at=now)
    # REQ-98 hold 只进报告，不进可复跑证据摘要。
    if hold := _impact_hold_findings(root, milestone, now=now):
        rows = _hold_gap_rows(hold)
        data["findings"], data["gaps"] = list(data["findings"]) + rows, list(data["gaps"]) + rows
    _report(data, "check", as_json)
    return 0 if not data["gaps"] else 2
def _write_projection(root: Path, milestone: str, event: Mapping[str, Any], digest: str,
                      entries: Sequence[Mapping[str, Any]], previous: Mapping[str, Any], content_digest: str | None = None) -> None:
    document: dict[str, Any] = {
        "schema": CLOSURE_SCHEMA, "milestone": milestone, "status": "closed", "at": event.get("at"), "by": "codist.closure",
        "evidence_digest": digest, "content_digest": content_digest, "digest_basis": closure_model.DIGEST_BASIS,
        "ledger_seq": event.get("seq"), "not_an_event": False, "note": PROJECTION_NOTE,
    }
    if "basis" in previous: document["basis"] = previous["basis"]
    document["evidence"] = list(entries)
    if isinstance(previous.get("evidence"), Mapping): document["document_evidence"] = previous["evidence"]
    document["ac_deferred"], document["deferred"] = previous.get("ac_deferred") or [], previous.get("deferred") or []
    for key in ("manual", "exceptions", "review"):
        if key in previous: document[key] = previous[key]
    path = _projection_path(root, milestone); path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes((json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode())
    os.replace(temporary, path)
def _report(data: Mapping[str, Any], command: str, as_json: bool, *, appended: bool = False, idempotent: bool = False) -> None:
    if as_json: print(json.dumps(_public(data, command, appended=appended, idempotent=idempotent), ensure_ascii=False, indent=2, sort_keys=True))
    else: _print_text(data, command, appended=appended, idempotent=idempotent)
def _impact_hold_findings(root: Path, milestone: str, now: str | None = None, *, events: list[dict] | None = None) -> list[dict[str, str]]:
    """Check the impact hold against verified history, failing closed on ledger read errors."""
    try:
        if events is None: events = ledger_store.Ledger(root).verified_events()
    except (ledger_store.LedgerError, OSError) as exc:
        return [{"code": getattr(exc, "code", "E_LEDGER_BUSY"), "severity": "block", "path": "/ledger",
                 "message": f"账本不可读（{getattr(exc, 'detail', str(exc))}）：影响面无法判定，拒绝收口"}]
    visible = ledger_store.ledger_time_view.visible_prefix(events, arch_impact.clock_arg(now) if now is not None else None)
    return arch_impact.check_hold(root, "milestone_close", events=visible, milestone=milestone, now=now)
def _hold_gap_rows(findings: Sequence[Mapping[str, str]]) -> list[dict[str, Any]]:
    """把影响面 findings 投影成收口缺口行（只影响展示与退出码，不进证据摘要）。"""
    return [{"level": "L0", "gap": True, "code": item.get("code") or "E_IMPACT_HOLD", "subject": "impact", "detail": item.get("message") or ""} for item in findings]
def _confirm_gates(root, milestone, at, events):
    if (blocked := _review_debt_gate(root, now=at)) is not None: return blocked
    if hold := _impact_hold_findings(root, milestone, now=at, events=events):
        for item in hold:
            print(f"{item['code']} {item['path']}: {item['message']}", file=sys.stderr)
        return 2
    return None
def confirm(milestone: str, root: Path, as_json: bool = False, *, now: str | None = None) -> int:
    """Prepare evidence outside the lock and decide closure at the writer's effective time."""
    if now is not None and not isinstance(now, str): raise ValueError("closure 的 now 必须是带时区的 ISO-8601 字符串")
    root = Path(root).resolve()
    ledger = ledger_store.Ledger(root)
    time_view = ledger_store.ledger_time_view
    next_prepare = None
    def settle(data, recheck):
        nonlocal next_prepare
        with ledger.locked():
            locked = ledger._write_history()
            if data is not None:
                head = (locked[-1]["seq"], locked[-1]["hash"]) if locked else (0, ledger_core.ZERO_HASH)
                try: live_snap = waiver_snapshot.identity_digest(_closure_tree(root))
                except OSError: return 2
                if head != data["ledger_head"] or not waiver_snapshot.same_snapshot(live_snap, data["input_snapshot"]): return None
            ledger.check_explicit_at(now)
            if now is not None:
                committed_at, visible = now, time_view.visible_prefix(locked, arch_impact.clock_arg(now))
            else:
                committed_dt, visible, _ = ledger.gate_view()
                committed_at = time_view.format_effective_at(committed_dt)
            if (blocked := _confirm_gates(root, milestone, committed_at, visible)) is not None or data is None:
                return blocked
            if day(committed_at) != today or not time_view.same_date(committed_at, collected_at):
                next_prepare = committed_at
                return None
            try: data = recheck(committed_at)
            except _ClosureProofMissing:
                next_prepare = committed_at
                return None
            if not closure_red_receipt.verify_red_timing(root, data.get("red_timing") or ()): return None
            if data["gaps"]:
                _report(data, "confirm", as_json)
                return 2
            is_close = lambda row: row.get("type") == "milestone.closed" and (row.get("payload") or {}).get("milestone_id") == milestone
            same_close = lambda row: is_close(row) and row.get("actor") == ACTOR and _confirm_matches(data, (row.get("payload") or {}).get("evidence_digest"))
            suffix_state, suffix_ev = time_view.classify_suffix(locked, visible, relevant=is_close, same_write=same_close)
            if suffix_state == "conflict":
                print("E_HEAD_MISMATCH: 截止时刻之后已存在冲突的 milestone.closed 事件，拒绝重复落账", file=sys.stderr)
                return 2
            if suffix_state == "defer" and suffix_ev is not None:
                return data, suffix_ev, False
            existing = _closed_event(visible, milestone)
            if existing is not None and _confirm_matches(data, existing["payload"].get("evidence_digest")):
                return data, existing, False
            event = ledger.append("milestone.closed", ACTOR, {"kind": "milestone", "id": milestone},
                                  {"milestone_id": milestone, "evidence_digest": data["digest"]},
                                  locked=True, at=ledger.legacy_stamp(committed_at))
            return data, event, True
    day = (lambda at: arch_impact.clock_arg(at).date()) if now is not None else (lambda at: arch_impact.verdict_day(at, None))
    for _attempt in range(2):
        try: history = _events(root)
        except InputError as exc:
            print(f"{exc.code} /ledger: 账本不可读（{exc.detail}）：影响面无法判定，拒绝收口", file=sys.stderr)
            return 2
        active = time_view.foundation_activated_seq(history) is not None
        collected_at = now or next_prepare
        if collected_at is None:
            observed = ledger_store.clock.utc_now()
            collected_at = time_view.compute_write_effective_at(observed, history)[1] if active else time_view.format_utc_ms(observed)
        today = day(collected_at)
        try:
            # Include time-bound waivers so the locked gate checks their expiry before evidence.
            if _review_debt_findings(root, None) or _impact_hold_findings(root, milestone, now=collected_at, events=history):
                if (blocked := settle(None, None)) is not None:
                    return blocked
            outcome = _collect(root, milestone, today=today, now=collected_at,
                               check_at=collected_at, settle=settle)
        except ledger_core.LedgerBusy as exc:
            print(f"{exc.code}: {exc.detail}", file=sys.stderr); _print_fix(exc.code); return 2
        if outcome is None: continue
        if isinstance(outcome, int): return outcome
        data, event, appended = outcome
        data["event"] = event
        if appended:
            _write_projection(root, milestone, event, data["digest"], data["entries"], data["previous"], data["digest"])
        _report(data, "confirm", as_json, appended=appended, idempotent=not appended)
        return 0
    print("E_HEAD_MISMATCH: 收口提交前账本头或输入快照持续变更，拒绝按旧快照写入", file=sys.stderr)
    return 2
def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(prog="python -m codist.closure")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("drawing-summary", help="只读核对图级关图依据，不复跑里程碑门禁").add_argument("--root", default=".")
    for name in ("check", "confirm"):
        command = subcommands.add_parser(name)
        command.add_argument("--milestone", required=True); command.add_argument("--root", default=".")
        command.add_argument("--now", default=None, type=arch_impact.clock_arg, help="判定时钟（带时区 ISO-8601），缺省取系统时钟，日期口径为本地日历日")
        command.add_argument("--json", action="store_true")
    try: args = parser.parse_args(argv)
    except ValueError as exc:
        parser.print_usage(sys.stderr); print(f"E_USAGE: {exc}", file=sys.stderr)
        print("fix: 用 --milestone M1 --root . 形式调用；只接受 --milestone/--root/--json", file=sys.stderr); return 3
    if os.environ.get("CODIST_CLOSURE_NESTED") == "1" and args.command != "drawing-summary":
        print("closure nested guard：证据复跑不递归收口"); return 0
    try:
        if args.command == "drawing-summary":
            print(json.dumps(_drawing_summary(_events(Path(args.root))), ensure_ascii=False, indent=2, sort_keys=True)); return 0
        if args.command == "check": return check(args.milestone, Path(args.root), args.json, now=args.now.isoformat() if args.now is not None else arch_impact.now_iso(clock.utc_now()))
        return confirm(args.milestone, Path(args.root), args.json, now=args.now.isoformat() if args.now is not None else None)
    except (InputError, ledger_store.ledger_time_view.EventTimeError) as exc:
        detail = f"{exc.path}: {exc.message}" if isinstance(exc, ledger_store.ledger_time_view.EventTimeError) else exc.detail
        print(f"{exc.code}: {detail}", file=sys.stderr); _print_fix(exc.code, detail); return 3
    except (ledger_core.LedgerError, closure_policy.PolicyError) as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr); _print_fix(exc.code); return 3
def _print_fix(code: str, detail: str = "") -> None:
    """拒绝必须带码与 fix：图纸码、账本码各查既有表；plan/PRD 的输入面用对症文案。"""
    if code == "E_BLOCK_MISSING" and "plan.milestones.json" in detail: print(f"fix: 确认 {PLAN_PATH} 存在，并由 codist.milestones confirm 生成", file=sys.stderr); return
    if code == "E_BLOCK_MISSING" and "prd/" in detail: print("fix: 确认 prd/ 下有已注册的 codist-prd 机器块", file=sys.stderr); return
    if code in {"E_BLOCK_NOT_JSON", "E_TYPE_MISMATCH"} and "plan.milestones.json" in detail: print(f"fix: 按 plan.milestones.json 的已确认形状修正，再重跑", file=sys.stderr); return
    if (registered := DRAWING_CODES.get(code)) is not None: print(f"fix: {registered.fix}", file=sys.stderr); return
    if (ledger_fix := ledger_codes.LEDGER_CODES.get(code)) is not None:
        print(f"fix: {'另一个写者正持有账本锁；等它释放后重试（closure 退 2，可重试）' if code == 'E_LEDGER_BUSY' else ledger_fix['fix']}", file=sys.stderr)
if __name__ == "__main__": raise SystemExit(main())

