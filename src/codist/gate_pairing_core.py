"""红绿配对与单例 runner 纯内核（DRW-0058/T04 D-20，domain 层 ≤360 行）。

不读盘、不写事件、不取墙钟、不反向依赖 ``closure_policy`` / ``gate_pairing`` / ``supervisor_reconcile`` / service / io / cli。
供 ``closure_policy``、``gate_pairing`` 与 ``closure_red_receipt`` 共用同一配对与 runner 判定权威。
"""

from __future__ import annotations

import re, shlex, sys
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from . import waiver_snapshot

LEGACY_POLICY_ID, CURRENT_POLICY_ID = "legacy@1", "gate-consistency@2"
POLICY_IDS: frozenset[str] = frozenset({LEGACY_POLICY_ID, CURRENT_POLICY_ID})
BASIS_KEYS: frozenset[str] = frozenset({"policy_id", "drawing_rev", "drawing_hash", "dispatch_id", "receipt_sha256", "red_refs"})
E_MILESTONE_NOT_READY, E_STEP_INTENT = "E_MILESTONE_NOT_READY", "E_STEP_INTENT"

_SHELL_OPS, _PY_VALUE_FLAGS = frozenset({";", "&", "&&", "|", "||", ">", ">>", "<", "<<"}), frozenset({"-X", "-W"})
_PYTHON_BIN, _PY_VER_FLAG = re.compile(r"(?:python(?:\d+(?:\.\d+)*)?|py)(?:\.exe)?\Z", re.IGNORECASE), re.compile(r"-3(?:\.\d+(?:-\d+)?)?\Z")
_PY_BOOL_FLAGS = frozenset({"-u", "-B", "-I", "-O", "-OO", "-E", "-P", "-R", "-s", "-S", "-v", "-q", "-b", "-bb", "-d"})
_UT_SAFE = frozenset({"-v", "--verbose", "-q", "--quiet", "-b", "--buffer", "-f", "--failfast", "-c", "--catch", "--locals"})
_UT_FILTER = frozenset({"-k", "-p", "--pattern", "-s", "--start-directory", "-t", "--top-level-directory"})
_PT_SAFE = frozenset({"-q", "--quiet", "-v", "--verbose", "-s", "-x", "--exitfirst", "--no-header", "--no-summary", "--no-fold-skipped", "--disable-warnings", "--disable-pytest-warnings", "-l", "--showlocals", "--no-showlocals", "--xfail-tb", "--fulltrace", "--full-trace", "--strict-config", "--strict-markers", "--strict"})
_PT_VAL_FLAGS = frozenset({"-r", "-W", "--pythonwarnings", "--verbosity", "--tb", "--color", "--capture", "--show-capture", "--durations", "--durations-min", "--maxfail", "--code-highlight"})
_PT_EQ_PREFIXES = tuple(f"{f}=" for f in _PT_VAL_FLAGS if f.startswith("--"))
_PT_REPEAT_RE, _ANSI_RE = re.compile(r"-(?:q+|v+)\Z"), re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
_UNITTEST_MODS, _PYTEST_MODS = frozenset({"unittest", "unittest.__main__"}), frozenset({"pytest", "pytest.__main__"})
_RUNNER_MODS = _UNITTEST_MODS | _PYTEST_MODS
_INLINE_SUITE_RE, _TEST_FILE_RE = re.compile(r"\b(?:unittest|pytest|discover|nose)\b", re.IGNORECASE), re.compile(r"(?:^|[/\\])tests[/\\].*\.py\Z", re.IGNORECASE)
_HEX64, _DEFAULT_FOLD_CASE = re.compile(r"[0-9a-f]{64}\Z"), sys.platform == "win32"
_UT_RAN_ANY_RE, _UT_RAN_ONE_RE, _UT_OK_RE = re.compile(r"(?m)^Ran \d+ tests? in "), re.compile(r"(?m)^Ran 1 test in "), re.compile(r"(?m)^OK\s*$")
_UT_BAD_PASS_RE = re.compile(r"(?:skipped=\d+|expected failures=\d+|unexpected successes=\d+|Ran 0 tests\b|OK \(|FAILED\b|^ERROR:|^FAIL:|_FailedTest)", re.MULTILINE)
_UT_BAD_FAIL_RE = re.compile(r"(?:_FailedTest|Failed to import test module|^ERROR:|errors=\d+|skipped=\d+|expected failures=\d+|unexpected successes=\d+|^OK\b|Ran 0 tests\b)", re.MULTILINE)
_UT_FAIL_HDR_RE, _UT_FAIL_ONE_RE = re.compile(r"(?m)^FAIL:\s"), re.compile(r"(?m)^FAILED \(failures=1\)\s*$")
_PT_BAD_PASS_RE = re.compile(r"(?:\b\d+[ \t]+(?:skipped|xfailed|xpassed|deselected|failed|errors?)\b|\b(?:0|[2-9]\d*|1\d+)[ \t]+passed\b|no tests ran|ERROR collecting|Interrupted)", re.IGNORECASE)
_PT_PASS_ONE_RE = re.compile(r"(?im)^=*[ \t]*1[ \t]+passed(?:,[ \t]+\d+[ \t]+warnings?)?[ \t]+in[ \t]+")
_PT_COLLECT_BAD_RE = re.compile(r"(?im)^(?:=*[ \t]*no tests ran\b|=+[ \t]+ERRORS[ \t]+=+[ \t]*$|_+[ \t]+ERROR collecting\b.*_+[ \t]*$|!+[ \t]+Interrupted\b.*!+[ \t]*$)")
_PT_STAT_LINE_RE = re.compile(r"(?i)^=*[ \t]*(?:\d+[ \t]+(?:failed|passed|skipped|xfailed|xpassed|deselected|errors?)(?:,[ \t]+\d+[ \t]+\w+)*)[ \t]+in[ \t]+\d[^\n]*\Z")
_PT_BAD_FAIL_STAT_RE = re.compile(r"(?:\b\d+[ \t]+(?:passed|skipped|xfailed|xpassed|deselected|errors?)\b|\b(?:0|[2-9]\d*|1\d+)[ \t]+failed\b)", re.IGNORECASE)
_PT_FAIL_ONE_RE = re.compile(r"(?i)^=*[ \t]*1[ \t]+failed(?:,[ \t]+\d+[ \t]+warnings?)?[ \t]+in[ \t]+")
_PT_SUM_LINE_RE, _PT_ASSERT_HEAD_RE = re.compile(r"(?m)^FAILED[ \t]+\S+[ \t]+-[ \t]+(.+)$"), re.compile(r"^(?:AssertionError\b|assert\b|Failed(?::|[ \t]*$))")
_PT_CHAIN_SPLIT_RE = re.compile(r"(?m)^(?:During handling of the above exception, another exception occurred:|The above exception was the direct cause of the following exception:)[ \t]*$")
_PT_CAPTURED_RE, _PT_LOC_EXC_RE = re.compile(r"(?m)^-+[ \t]+Captured[ \t].*-+[ \t]*$"), re.compile(r"(?m)^\S+:\d+:[ \t]+([A-Za-z_]\w*)(?::|[ \t]*$)")
_PT_SHORT_HDR_RE, _PT_FAIL_HDR_RE = re.compile(r"(?m)^=+[ \t]+short test summary info[ \t]+=+$"), re.compile(r"(?m)^=+[ \t]+FAILURES[ \t]+=+$")
_PT_NATIVE_TB_RE, _PT_NATIVE_EXC_RE = re.compile(r"(?m)^Traceback \(most recent call last\):[ \t]*$"), re.compile(r"^(?:AssertionError|Failed)(?::|[ \t]*$)")

def _text(value: Any) -> str: return value.strip() if isinstance(value, str) else ""
def _is_int(value: Any) -> bool: return type(value) is int
def _is_hex64(value: Any) -> bool: return type(value) is str and _HEX64.fullmatch(value) is not None
def _safe_seg(value: Any) -> str | None:
    s = _text(value)
    return s if s and s not in (".", "..") and "/" not in s and "\\" not in s else None
def _gap(subject: str, detail: str) -> dict[str, Any]:
    return {"level": "L1", "gap": True, "code": E_MILESTONE_NOT_READY, "subject": subject, "detail": detail}
def _valid_basis_shape(basis: Any) -> bool:
    if not isinstance(basis, Mapping): return False
    raw = dict(basis)
    if set(raw) != BASIS_KEYS or type(raw["policy_id"]) is not str or raw["policy_id"] not in POLICY_IDS: return False
    if not _is_int(raw["drawing_rev"]) or raw["drawing_rev"] < 1 or not _is_hex64(raw["drawing_hash"]) or not _is_hex64(raw["receipt_sha256"]): return False
    if type(raw["dispatch_id"]) is not str or not raw["dispatch_id"].strip(): return False
    refs = raw["red_refs"]
    return type(refs) is list and all(type(r) is str and bool(r.strip()) for r in refs) and len(set(refs)) == len(refs)
def _scan_command(command: Any) -> tuple[str, bool] | None:
    if not isinstance(command, str): return None
    out, quote, has_meta, i, n = [], None, False, 0, len(command)
    while i < n:
        ch = command[i]
        if quote is not None:
            if ch == "\\" and quote == '"' and i + 1 < n: out.extend((ch, command[i + 1])); i += 2; continue
            if ch == quote: quote = None
            elif quote == '"' and (ch == "`" or (ch == "$" and i + 1 < n and command[i + 1] == "(")): has_meta = True
        elif ch == "\\" and i + 1 < n: out.extend((ch, command[i + 1])); i += 2; continue
        elif ch in ("'", '"'): quote = ch
        elif ch == "#" and (i == 0 or command[i - 1] in " \t"): break
        elif ch in "\n\r;|&><`" or (ch == "$" and i + 1 < n and command[i + 1] == "("): has_meta = True
        out.append(ch); i += 1
    code = "".join(out).strip()
    return (code, has_meta) if quote is None and code else None
def _tokenize(command: Any) -> list[str] | None:
    scanned = _scan_command(command)
    if scanned is None or scanned[1]: return None
    try: return shlex.split(scanned[0]) or None
    except ValueError: return None
def _norm_cmd(command: Any) -> str:
    if (tokens := _tokenize(command)) is not None: return " ".join(tokens)
    scanned = _scan_command(command)
    return " ".join(scanned[0].split()) if scanned is not None else (" ".join(command.split()) if isinstance(command, str) else "")
def _parse_python_entry(tokens: list[str]) -> tuple[str, list[str]] | None:
    if not tokens: return None
    base = tokens[0].replace("\\", "/").rsplit("/", 1)[-1]
    if tokens[0] != "{python}" and _PYTHON_BIN.fullmatch(base) is None: return None
    is_py_launcher, idx = base.lower() in ("py", "py.exe"), 1
    while idx < len(tokens):
        tok = tokens[idx]
        if tok == "-m": return (f"-m:{tokens[idx + 1]}", tokens[idx + 2:]) if idx + 1 < len(tokens) else ("bare", [])
        if tok.startswith("-m") and len(tok) > 2: return (f"-m:{tok[2:]}", tokens[idx + 1:])
        if tok == "-c": return ("-c", tokens[idx + 1:]) if idx + 1 < len(tokens) else ("bare", [])
        if tok.startswith("-c") and len(tok) > 2: return ("-c", [tok[2:], *tokens[idx + 1:]])
        if tok in _PY_VALUE_FLAGS: idx += 2; continue
        if (tok.startswith(("-X", "-W")) and len(tok) > 2) or tok in _PY_BOOL_FLAGS or (is_py_launcher and _PY_VER_FLAG.fullmatch(tok)): idx += 1; continue
        if tok.startswith("-"): return ("unknown_flag", tokens[idx:])
        return ("script", tokens[idx:])
    return ("bare", [])
def _is_exact_unittest_method(target: str) -> bool:
    if not target or "/" in target or "\\" in target or target.endswith(".py"): return False
    parts = target.split(".")
    if any(not p.isidentifier() for p in parts) or len(parts) < (4 if parts[0] == "tests" else 3): return False
    method, cls = parts[-1], parts[-2].lstrip("_")
    return method.startswith("test_") and len(method) > 5 and bool(cls) and cls[0].isupper()
def _normalize_pytest_target(target: str, *, fold_case: bool = _DEFAULT_FOLD_CASE) -> str | None:
    if "::" not in target: return None
    file_part, _, node_part = target.partition("::")
    if not file_part or file_part.startswith("-") or any(c in file_part for c in "*?["): return None
    norm_file = waiver_snapshot.normalize_rel(file_part)
    if norm_file is None or not norm_file.casefold().endswith(".py"): return None
    if fold_case: norm_file = norm_file.casefold()
    segs = node_part.split("::")
    if not segs or any(not s for s in segs): return None
    tail = segs[-1]
    if "[" in tail:
        head, _, param = tail.partition("[")
        if not param.endswith("]") or len(param) < 2: return None
    else: head = tail
    return f"{norm_file}::{node_part}" if head.startswith("test_") and len(head) > 5 and head.isidentifier() else None
def _is_test_runner_tokens(tokens: list[str]) -> bool:
    if not tokens: return False
    if (entry := _parse_python_entry(tokens)) is not None:
        kind, rest = entry
        if kind.startswith("-m:") and kind[3:] in _RUNNER_MODS: return True
        if kind == "-c": return bool(rest) and _INLINE_SUITE_RE.search(rest[0]) is not None
        if kind == "script": return bool(rest) and _TEST_FILE_RE.search(rest[0]) is not None
        if kind == "unknown_flag":
            return any((t.startswith("-m") and t[2:] in _RUNNER_MODS)
                       or (t == "-m" and i + 1 < len(rest) and rest[i + 1] in _RUNNER_MODS)
                       or (t == "-c" and i + 1 < len(rest) and _INLINE_SUITE_RE.search(rest[i + 1]))
                       or (t.startswith("-c") and len(t) > 2 and _INLINE_SUITE_RE.search(t[2:])) for i, t in enumerate(rest))
        return False
    return tokens[0].replace("\\", "/").rsplit("/", 1)[-1].lower() in ("pytest", "pytest.exe", "unittest")
def is_test_runner_command(command: Any) -> bool:
    """判断命令是否调用测试运行器（unittest/unittest.__main__/pytest/pytest.__main__/tests 脚本/串联命令）。"""
    if (tokens := _tokenize(command)) is not None: return _is_test_runner_tokens(tokens)
    if (scanned := _scan_command(command)) is None: return isinstance(command, str) and _INLINE_SUITE_RE.search(command) is not None
    try:
        lex = shlex.shlex(scanned[0], posix=True, punctuation_chars=";&|<>"); lex.whitespace_split, lex.commenters = True, ""
        parts = list(lex)
    except ValueError: return _INLINE_SUITE_RE.search(scanned[0]) is not None
    seg: list[str] = []
    for tok in parts:
        if tok in _SHELL_OPS:
            if _is_test_runner_tokens(seg): return True
            seg = []
        else: seg.append(tok)
    return _is_test_runner_tokens(seg) or _INLINE_SUITE_RE.search(scanned[0]) is not None
def _narrow_unittest_key(rest: list[str]) -> str | None:
    targets, idx = [], 0
    while idx < len(rest):
        tok = rest[idx]
        if tok == "discover" or tok in _UT_FILTER or any(tok.startswith(f + "=") for f in _UT_FILTER) or (len(tok) > 2 and tok[:2] in ("-k", "-p", "-s", "-t")): return None
        if tok == "--durations":
            if idx + 1 >= len(rest) or not rest[idx + 1].isdigit(): return None
            idx += 2; continue
        if tok.startswith("--durations=") or tok in _UT_SAFE: idx += 1; continue
        if tok.startswith("-"): return None
        targets.append(tok); idx += 1
    return f"unittest:{targets[0]}" if len(targets) == 1 and _is_exact_unittest_method(targets[0]) else None
def _narrow_pytest_key(rest: list[str], *, fold_case: bool = _DEFAULT_FOLD_CASE) -> str | None:
    targets, idx = [], 0
    while idx < len(rest):
        tok = rest[idx]
        if tok in _PT_SAFE or _PT_REPEAT_RE.fullmatch(tok) or tok.startswith(_PT_EQ_PREFIXES) or (tok.startswith(("-r", "-W")) and len(tok) > 2): idx += 1; continue
        if tok in _PT_VAL_FLAGS:
            if idx + 1 >= len(rest): return None
            idx += 2; continue
        if tok.startswith("-"): return None
        targets.append(tok); idx += 1
    return f"pytest:{norm}" if len(targets) == 1 and (norm := _normalize_pytest_target(targets[0], fold_case=fold_case)) is not None else None
def narrow_assertion_key(command: Any, *, fold_case: bool | None = None) -> str | None:
    """仅对可识别的单一精确测试方法发键（规范化 pytest 节点路径与大小写语义，支持 ``.__main__``；F06）。"""
    if not (tokens := _tokenize(command)): return None
    fold = _DEFAULT_FOLD_CASE if fold_case is None else fold_case
    if (entry := _parse_python_entry(tokens)) is not None:
        kind, rest = entry
        if kind.startswith("-m:"):
            mod = kind[3:]
            return _narrow_unittest_key(rest) if mod in _UNITTEST_MODS else (_narrow_pytest_key(rest, fold_case=fold) if mod in _PYTEST_MODS else None)
        return None
    return _narrow_pytest_key(tokens[1:], fold_case=fold) if tokens[0].replace("\\", "/").rsplit("/", 1)[-1].lower() in ("pytest", "pytest.exe") else None
def _clean_text(raw: bytes) -> str:
    return _ANSI_RE.sub("", bytes(raw).decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n"))
def runner_output_passed(command: Any, stdout: bytes, stderr: bytes) -> bool | None:
    """核实受支持 runner 恰有 1 个通过结果且无 skip/xfail/multi-test/error（R2-06/R4-01）。"""
    if (key := narrow_assertion_key(command)) is None: return None
    out_s, err_s = _clean_text(stdout), _clean_text(stderr)
    both = f"{out_s}\n{err_s}"
    if key.startswith("unittest:"):
        return not _UT_BAD_PASS_RE.search(both) and len(_UT_RAN_ANY_RE.findall(err_s)) == 1 and bool(_UT_RAN_ONE_RE.search(err_s) and _UT_OK_RE.search(err_s))
    if key.startswith("pytest:"):
        lines = [ln for ln in out_s.splitlines() if ln.strip()]
        return bool(lines) and not _PT_BAD_PASS_RE.search(lines[-1]) and not _PT_COLLECT_BAD_RE.search(both) and bool(_PT_PASS_ONE_RE.search(lines[-1]))
    return False
def _pt_opts(command: Any) -> tuple[bool, str]:
    if not (tokens := _tokenize(command)): return False, "auto"
    rest, rchars, tb_style, no_sum, idx = (e[1] if (e := _parse_python_entry(tokens)) is not None else tokens[1:]), "fE", "auto", False, 0
    while idx < len(rest):
        t = rest[idx]
        if t == "--no-summary": no_sum = True
        elif t == "-r" and idx + 1 < len(rest): rchars, idx = rest[idx + 1], idx + 2; continue
        elif t == "--tb" and idx + 1 < len(rest): tb_style, idx = rest[idx + 1].lower(), idx + 2; continue
        elif t.startswith("-r") and len(t) > 2: rchars = t[2:]
        elif t.startswith("--tb="): tb_style = t[5:].lower()
        idx += 2 if t in _PT_VAL_FLAGS else 1
    show = False
    for c in ("" if no_sum else rchars): show = True if c in "fFaA" else (False if c == "N" else show)
    return show, tb_style
def _pytest_final_is_assertion(body: str, sum_m: list[str], tb_style: str = "auto") -> bool:
    if len(sum_m) > 1 or (sum_m and not (_PT_ASSERT_HEAD_RE.match(sum_m[0]) or (sum_m[0].endswith("...") and len(sum_m[0]) > 3 and any(p.startswith(sum_m[0][:-3]) for p in ("AssertionError", "assert ", "Failed:"))))): return False
    sum_ok = len(sum_m) == 1 and _PT_ASSERT_HEAD_RE.match(sum_m[0]) is not None
    if tb_style == "no": return sum_ok
    fh = _PT_FAIL_HDR_RE.split(body); fail_sec = fh[-1] if len(fh) > 1 else body
    if tb_style == "native" or (len(fh) > 1 and _PT_NATIVE_TB_RE.search(fail_sec) is not None):
        if len(fh) != 2 or _PT_CHAIN_SPLIT_RE.search(fail_sec) is not None or len(tb := _PT_NATIVE_TB_RE.split(fail_sec)) != 2: return sum_ok
        tb_lines = [ln for ln in tb[1].splitlines() if ln]
        return bool(tb_lines) and tb_lines[0][0].isspace() and _PT_NATIVE_EXC_RE.match(next((ln for ln in tb_lines if not ln[0].isspace()), "")) is not None
    if tail_m := _PT_LOC_EXC_RE.findall(seg := _PT_CHAIN_SPLIT_RE.split(fail_sec)[-1]): return tail_m[-1] in ("AssertionError", "Failed")
    last_head, in_e = None, False
    for line in seg.splitlines():
        if line == "E" or line.startswith(("E ", "E\t")):
            if not in_e: last_head, in_e = line[1:].lstrip(" \t"), True
        else: in_e = False
    return (_PT_ASSERT_HEAD_RE.match(last_head) is not None) if last_head is not None else sum_ok
def runner_output_failed(command: Any, raw: bytes) -> bool:
    """核实修前红输出为受支持 runner 的单例断言失败，从终局统计行与最终异常判定（R2-05/F04/R4-01）。"""
    if (key := narrow_assertion_key(command)) is None or not isinstance(raw, (bytes, bytearray)): return False
    text = _clean_text(raw)
    if key.startswith("unittest:"):
        return not _UT_BAD_FAIL_RE.search(text) and len(_UT_RAN_ANY_RE.findall(text)) == 1 and bool(_UT_RAN_ONE_RE.search(text) and _UT_FAIL_ONE_RE.search(text) and _UT_FAIL_HDR_RE.search(text))
    if key.startswith("pytest:"):
        raw_lines = text.splitlines()
        while raw_lines and not raw_lines[-1].strip(): raw_lines.pop()
        if not raw_lines: return False
        last, head = raw_lines[-1], "\n".join(raw_lines[:-1])
        if not _PT_STAT_LINE_RE.fullmatch(last) or _PT_BAD_FAIL_STAT_RE.search(last) or not _PT_FAIL_ONE_RE.search(last): return False
        has_short, tb_style = _pt_opts(command)
        sm = list(_PT_SHORT_HDR_RE.finditer(head)) if has_short else []
        outer_pre, short_sec = (head[:sm[-1].start()], head[sm[-1].end():]) if sm else (head, "")
        body = _PT_CAPTURED_RE.split(outer_pre, maxsplit=1)[0]
        if any(_PT_COLLECT_BAD_RE.search(s) for s in (body, short_sec, last)): return False
        sum_m = _PT_SUM_LINE_RE.findall(short_sec if short_sec else body) if has_short else []
        return _pytest_final_is_assertion(body, sum_m, tb_style)
    return False
def pairing_key(drawing_id: Any, drawing_rev: Any, drawing_hash: Any, task_id: Any, cmd: Any, *, fold_case: bool | None = None) -> tuple[str, int, str, str, str] | None:
    """构造 A3 配对键：已钉图纸版本/哈希 + 完整任务坐标 + 同一窄断言命令。"""
    drw, tid = _text(drawing_id), _text(task_id)
    if not drw or "/" in drw or "\\" in drw or not tid or not _is_int(drawing_rev) or drawing_rev < 1 or not _is_hex64(drawing_hash): return None
    if "/" in tid:
        owner, _, bare = tid.partition("/")
        if owner != drw or not bare or "/" in bare: return None
        coord = tid
    else: coord = f"{drw}/{tid}"
    return (drw, drawing_rev, drawing_hash, coord, narrow) if (narrow := narrow_assertion_key(cmd, fold_case=fold_case)) is not None else None
def bound_receipt_gate(receipt: Any, *, binding: Mapping[str, Any], target: str, item: Mapping[str, Any]) -> tuple[Mapping[str, Any], str] | None:
    """按 code 制品合同（``kind=code, id=target, rev=1, hash``）与步骤位序提取 gate（R2-04）。"""
    if not isinstance(receipt, Mapping) or ((own := _text(receipt.get("dispatch_id"))) and own != binding["dispatch_id"]): return None
    art = receipt.get("artifact")
    if not isinstance(art, Mapping) or art.get("kind") != "code" or art.get("id") != target or not _is_int(art.get("rev")) or art["rev"] != 1 or not _is_hex64(art_hash := art.get("hash")): return None
    gates, gidx = receipt.get("gates"), item.get("gate_index")
    if not isinstance(gates, list) or not _is_int(gidx) or gidx < 0 or gidx >= len(gates): return None
    rg = gates[gidx]
    return (rg, art_hash) if isinstance(rg, Mapping) and rg.get("cmd") == item.get("cmd") and _is_int(rg.get("exit_code")) and rg["exit_code"] == item.get("expect_exit") else None
def red_evidence_record(*, binding: Mapping[str, Any], task_label: str, item: Mapping[str, Any], receipt_sha256: str, actual_exit: int, output_sha256: str, evidence_path: str, before_impl: bool = True, verified: bool = True, runner_failed: bool = True, file_id: str | None = None) -> dict[str, Any]:
    """构造标准化已核验修前红证据记录（路径规范化 + 可选底层文件身份，版本/哈希取自账本绑定）。"""
    rec: dict[str, Any] = {
        "drawing_id": _text(binding.get("drawing_id")), "drawing_rev": binding.get("drawing_rev"), "drawing_hash": binding.get("drawing_hash"),
        "task": _text(task_label), "gate_id": _text(item.get("id")), "gate_index": item.get("gate_index"), "dispatch_id": _text(binding.get("dispatch_id")),
        "receipt_sha256": receipt_sha256, "cmd": _text(item.get("cmd")), "expect_exit": item.get("expect_exit"), "actual_exit": actual_exit,
        "output_sha256": output_sha256, "evidence_path": waiver_snapshot.normalize_rel(evidence_path) or "",
        "before_impl": before_impl, "verified": verified, "runner_failed": runner_failed,
    }
    if file_id: rec["file_id"] = _text(file_id)
    return rec
def verify_red_receipt(record: Any, *, drawing_id: str, drawing_rev: int, drawing_hash: str, task_label: str, gate_id: str, gate_index: Any, cmd: str, expect_exit: int, basis: Mapping[str, Any] | None = None, fold_case: bool | None = None) -> tuple[tuple[tuple[str, ...], ...] | None, str | None]:
    """核验修前红收据；返回 ``(gate 位置键, 规范路径键[, 批级物理文件身份键])`` 或拒绝原因（R2-05/R2-07/F05）。"""
    if not isinstance(record, Mapping): return None, "缺少已验证账本绑定的既有派发收据证明修前红（red_refs 只是步骤引用，不能用修后复跑倒推修前失败）"
    if record.get("verified") is not True: return None, "修前红证据未通过收据核验"
    if record.get("before_impl") is not True: return None, "修前红证据不是修前记录（不早于实现文件）"
    if record.get("runner_failed") is not True: return None, "修前红证据未确认为原生 runner 单例断言失败（加载/延迟导入/收集或多用例错误不可配对）"
    if (record.get("drawing_id"), record.get("drawing_rev"), record.get("drawing_hash"), record.get("task"), record.get("gate_id")) != (drawing_id, drawing_rev, drawing_hash, task_label, gate_id):
        return None, "修前红收据的图纸版本/哈希、任务坐标或步骤 ID 不匹配"
    gidx = record.get("gate_index")
    if not _is_int(gidx) or gidx < 0 or (_is_int(gate_index) and gidx != gate_index): return None, "修前红收据缺少匹配的合同步骤位置 gate_index"
    fold = _DEFAULT_FOLD_CASE if fold_case is None else fold_case
    if _norm_cmd(record.get("cmd")) != _norm_cmd(cmd) or narrow_assertion_key(record.get("cmd"), fold_case=fold) is None: return None, "修前红收据命令与本步窄断言不一致"
    if not _is_int(record.get("expect_exit")) or record["expect_exit"] != expect_exit or not _is_int(record.get("actual_exit")) or record["actual_exit"] != expect_exit or expect_exit == 0:
        return None, "修前红收据缺少匹配的非零实际退出码"
    did, norm_path, out_sha, rec_sha = _text(record.get("dispatch_id")), waiver_snapshot.normalize_rel(record.get("evidence_path")), record.get("output_sha256"), record.get("receipt_sha256")
    if not did or norm_path is None or not _is_hex64(out_sha) or not _is_hex64(rec_sha): return None, "修前红收据缺少派发 ID、规范输出路径或 64 位摘要"
    if basis is not None:
        if not _valid_basis_shape(basis): return None, "task.accepted.basis 畸形，无法绑定修前红收据"
        if (basis["drawing_rev"], basis["drawing_hash"], basis["dispatch_id"], basis["receipt_sha256"]) != (drawing_rev, drawing_hash, did, rec_sha) or gate_id not in basis["red_refs"]:
            return None, "修前红收据与 task.accepted.basis 钉住的版本/哈希/派发/收据摘要或 red_refs 不一致"
    tokens: list[tuple[str, ...]] = [("gate", did, rec_sha, str(gidx)), ("file", norm_path.casefold() if fold else norm_path, out_sha)]
    if fid := _text(record.get("file_id")): tokens.append(("inode", fid, out_sha))
    return tuple(tokens), None
def _clean_green_result(res: Any) -> bool:
    return (isinstance(res, Mapping) and _is_int(res.get("actual_exit")) and res["actual_exit"] == 0
            and not (res.get("assertions_compromised") or res.get("isolation_violation") or res.get("self_skipped"))
            and res.get("runner_passed") is True and _is_hex64(res.get("output_sha256")) and bool(_text(res.get("exec_id"))))
def collect_red_exec_ids(tasks: Sequence[Mapping[str, Any]], task_results: Mapping[str, Any] | None) -> frozenset[str]:
    """预留本批所有修前红步复跑的非空 ``exec_id``，防跨对红绿执行 ID 交叉复用（R2-13）。"""
    if not isinstance(task_results, Mapping): return frozenset()
    reserved: set[str] = set()
    for task in tasks:
        if not isinstance(task, Mapping): continue
        label = f"{_text(task.get('drawing'))}/{_text(task.get('task'))}"
        for item in task.get("evidence") or ():
            if isinstance(item, Mapping) and not _text(item.get("expect_code")) and (item.get("intent") == "red" or (_is_int(item.get("expect_exit")) and item["expect_exit"] != 0)):
                res = task_results.get(f"{label}/{_text(item.get('id'))}")
                if isinstance(res, Mapping) and (eid := _text(res.get("exec_id"))): reserved.add(eid)
    return frozenset(reserved)
def pair_red_green(item: Mapping[str, Any], evidence: Sequence[Mapping[str, Any]], *, task: Mapping[str, Any], subject: str, actual: int, basis: Mapping[str, Any] | None = None, task_results: Mapping[str, Any] | None = None, red_evidence: Mapping[str, Any] | None = None, consumed_red: set[tuple[str, ...]] | None = None, consumed_green: set[tuple[str, ...]] | None = None, reserved_red_execs: Collection[str] | None = None, fold_case: bool | None = None) -> dict[str, Any]:
    """A3 红绿配对单一权威：同任务同窄断言的已绑定修前红 + 独立执行且单例 runner 通过的修后绿。"""
    expect = item.get("expect_exit")
    if expected_code := _text(item.get("expect_code")): return _gap(subject, f"{subject} 声明了 expect_code={expected_code!r}，但实际退出 {actual}（无拒绝码）；永久负例不得翻绿")
    if not _is_int(expect) or expect == 0: return _gap(subject, f"{subject} 的 expect_exit={expect!r} 非非零红步，不能走红绿配对")
    cmd = _text(item.get("cmd"))
    if (narrow := narrow_assertion_key(cmd, fold_case=fold_case)) is None: return _gap(subject, f"{subject} 的命令不是可识别的单一窄断言（禁止宽套件/普通模块/未知命令冒充配对）")
    drawing_id, task_id, ev_id = _text(task.get("drawing")), _text(task.get("task")), _text(item.get("id"))
    label = f"{drawing_id}/{task_id}"
    if not drawing_id or not task_id or not ev_id or subject != f"{label}/{ev_id}": return _gap(subject, f"{subject} 与任务坐标 {label}/{ev_id} 不一致（禁止跨任务/跨图配对）")
    red_res = task_results.get(subject) if isinstance(task_results, Mapping) else None
    if not _is_int(actual) or actual != 0 or not _clean_green_result(red_res): return _gap(subject, f"{subject} 缺少干净且 runner 通过的修后退出 0 执行收据，不能按红绿配对放行")
    if (pkey := pairing_key(drawing_id, task.get("drawing_rev"), task.get("drawing_hash"), task_id, cmd, fold_case=fold_case)) is None: return _gap(subject, f"{subject} 缺少已钉图纸版本/哈希或完整任务坐标，无法构成配对键")
    if item.get("intent") != "red": return _gap(subject, f"{subject} 的 intent={item.get('intent')!r}，修前红步必须显式标为 intent=red")
    record = red_evidence.get(subject) if isinstance(red_evidence, Mapping) else None
    tokens, err = verify_red_receipt(record, drawing_id=drawing_id, drawing_rev=pkey[1], drawing_hash=pkey[2], task_label=label, gate_id=ev_id, gate_index=item.get("gate_index"), cmd=cmd, expect_exit=expect, basis=basis, fold_case=fold_case)
    if err is not None or tokens is None: return _gap(subject, f"{subject} {err}")
    used_red, used_green = (consumed_red if consumed_red is not None else set()), (consumed_green if consumed_green is not None else set())
    if any(t in used_red for t in tokens): return _gap(subject, f"{subject} 试图重复消费同一修前红收据、物理文件或 gate 位置（同一红证据不得构成多个红绿对）")
    reserved = set(reserved_red_execs or ()) | set(collect_red_exec_ids([{"drawing": drawing_id, "task": task_id, "evidence": evidence}], task_results))
    norm_red, red_exec, matched = _norm_cmd(cmd), _text(red_res.get("exec_id")), None
    fail_reason = f"{subject} 实际退出 {actual}，期望 {expect}；本任务缺少同窄断言且 intent=green 的独立干净绿步骤配对"
    for other in evidence:
        if other is item or not isinstance(other, Mapping) or _text(other.get("expect_code")) or other.get("expect_exit") != 0: continue
        if narrow_assertion_key(other.get("cmd"), fold_case=fold_case) != narrow or _norm_cmd(other.get("cmd")) != norm_red: continue
        if other.get("intent") != "green": fail_reason = f"{subject} 的同断言配对步 {other.get('id')} 必须显式标为 intent=green（实际 {other.get('intent')!r}）"; continue
        if not (pid := _text(other.get("id"))): continue
        if ("step", label, pid) in used_green: fail_reason = f"{subject} 的绿步骤 {pid} 已被其他红绿对消费，不得重复配对"; continue
        gres = task_results.get(f"{label}/{pid}") if isinstance(task_results, Mapping) else None
        if not _clean_green_result(gres): fail_reason = f"{subject} 的配对绿步骤 {pid} 缺少干净且 runner 通过的独立退出 0 收据"; continue
        gexec = _text(gres.get("exec_id"))
        if gexec == red_exec or gexec in reserved or ("exec", gexec) in used_green: fail_reason = f"{subject} 的配对绿步骤 {pid} 复用了红步或已用执行收据 {gexec}，不得交叉共享单次执行"; continue
        matched = (pid, gexec); break
    if matched is None: return _gap(subject, fail_reason)
    used_red.update(tokens); used_green.update({("step", label, matched[0]), ("exec", matched[1])})
    return {"level": "L1", "gap": False, "red_control_flipped": True, "subject": subject, "expect": expect, "actual": actual,
            "pair_id": matched[0], "policy_id": CURRENT_POLICY_ID, "pairing_key": list(pkey), "red_evidence_sha256": tokens[1][-1],
            "green_exec_id": matched[1], "detail": f"红绿配对通过：修前红({ev_id}, expect={expect}) + 修后绿({matched[0]}, actual={actual})"}
