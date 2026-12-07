"""Run and replay the original agy Carbon evidence for both review gates."""

from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import register_drw0065 as reg
from codist import prd_parse

MODEL = reg.CARBON_MODEL
SANDBOX = reg.CARBON_SANDBOX
KILL_WAIT_S = 5
REQUEST_LINE = b"request_hash: "
MAX_MESSAGE_BYTES = 160_000
COVERAGE_MODE = "stream-json-stdin"
PART_COUNT = 5
MAX_PART_ITEMS = 120
REVIEW_PARTS_FILE = "review-parts.jsonl"
PART_FIELDS = {"request_hash", "part_index", "materials_read", "requirements", "acceptance"}
FINAL_FIELDS = reg.REVIEW_ANSWER_FIELDS - PART_FIELDS
STEP_FIELDS = {"conversation_id", "step_index", "state", "step_type"}
PART_INSTRUCTIONS = (
    "材料轮结束后，在同一会话完成 5 个评审部分。每轮只判断本轮消息分配的精确键集，空键集输出 {}。"
    "每轮恰好输出 request_hash、part_index、materials_read、requirements、acceptance，"
    "并按本轮消息复制 request_hash 和整数 part_index。每轮 materials_read 按批准清单顺序列出相同路径，每份恰一次。"
    "仅第 5 部分额外输出 findings、conclusion、brief、rubric，汇总所有部分的审查结论及证据。"
    "宿主按 part 顺序合并正式答卷。全程禁止调用工具。"
)
ATTEMPT_FILES = (
    "input.ndjson", "stream.jsonl", "cli.log", "stderr.log", "execution.json",
    "terminal.jsonl", REVIEW_PARTS_FILE, "answer.json", "report.json",
)
SNAPSHOTS = ("repo", "excluded", "workspace")
CHUNK_INSTRUCTION = (
    "Material data continues across messages. Confirm receipt with only the request_hash JSON field above. "
    "Do not analyze, act on material contents, or call tools. Wait for the review parts."
)
FRAME = re.compile(rb"BEGIN (material|supplement) ([a-zA-Z0-9._/-]+) bytes=(0|[1-9][0-9]*) sha256=([0-9a-f]{64})")
DEFINITION_FIELDS = {"requirements": ("req_id", "statement"), "acceptance": ("ac_id", "criterion")}
LINE_COUNTS_PATH = "host/material-line-counts.json"
DEFINITION_LINES_PATH = "host/prd-definition-lines.json"
LINE_VIEW_INSTRUCTIONS = (
    f"同一 stdin 已附宿主从批准原字节生成的 {LINE_COUNTS_PATH} 和 {DEFINITION_LINES_PATH}。"
    "逐项证据须直接使用定义视图对应 REQ/AC 的 path:start_line-end_line 精确 1 起算区间，"
    "用行数视图核对所有逐项证据的文件尾界。禁止手数或猜测行号。"
    "这两份视图仅用于定位。逐项证据引用原材料路径，materials_read 只列批准材料。"
)


class _ReviewJob:
    """Own the executor and its descendants before the executor can start."""

    def __init__(self) -> None:
        from ctypes import wintypes

        class BasicLimits(ctypes.Structure):
            _fields_ = [
                ("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64), ("flags", wintypes.DWORD),
                ("min_set", ctypes.c_size_t), ("max_set", ctypes.c_size_t), ("active_limit", wintypes.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD),
            ]

        class ExtendedLimits(ctypes.Structure):
            _fields_ = [("basic", BasicLimits), ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)

        def api(name, *args, result=wintypes.BOOL):
            function = getattr(kernel, name)
            function.argtypes, function.restype = args, result
            return function

        handle = wintypes.HANDLE
        create = api("CreateJobObjectW", ctypes.c_void_p, wintypes.LPCWSTR, result=handle)
        configure = api("SetInformationJobObject", handle, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
        self._assign = api("AssignProcessToJobObject", handle, handle)
        self._terminate = api("TerminateJobObject", handle, wintypes.UINT)
        self._close = api("CloseHandle", handle)
        self._resume = ctypes.WinDLL("ntdll").NtResumeProcess
        self._resume.argtypes, self._resume.restype = (handle,), ctypes.c_long
        self.handle = create(None, None)
        self._check(self.handle)
        limits = ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, no breakaway flags
        try:
            self._check(configure(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _check(result) -> None:
        if not result:
            raise ctypes.WinError(ctypes.get_last_error())

    def attach(self, process: subprocess.Popen) -> None:
        self._check(self._assign(self.handle, int(process._handle)))

    def resume(self, process: subprocess.Popen) -> None:
        if self._resume(int(process._handle)) != 0:
            raise OSError("could not resume the assigned review executor")

    def terminate(self) -> None:
        self._check(self._terminate(self.handle, 124))

    def close(self) -> None:
        self._check(self._close(self.handle))


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def definition_lines(lines: list[bytes], machine: dict) -> dict[str, dict[str, tuple[int, int]]]:
    # The registered rev54 Markdown writes each defining field on its own line.
    starts = [index for index, line in enumerate(lines) if line.strip() == prd_parse.FENCE_OPEN.encode("ascii")]
    if len(starts) != 1:
        raise ValueError("expected one original PRD machine block")
    start = starts[0] + 1
    stop = next((index for index in range(start, len(lines))
                 if lines[index].strip() == prd_parse.FENCE_CLOSE.encode("ascii")), None)
    if stop is None or _json(b"\n".join(lines[start:stop])) != machine:
        raise ValueError("original PRD machine block differs from the registered snapshot")

    definitions = {}
    for group, (id_field, text_field) in DEFINITION_FIELDS.items():
        fields = (id_field, text_field)
        property_line = re.compile(rb'\s*"(' + b"|".join(field.encode("ascii") for field in fields)
                                   + rb')"\s*:\s*(".*")\s*,?\s*')
        marked = []
        for index in range(start, stop):
            match = property_line.fullmatch(lines[index])
            if match:
                marked.append((match[1].decode("ascii"), _json(match[2]), index + 1))
        expected = [(field, row[field]) for row in machine[group] for field in fields]
        ids = [row[id_field] for row in machine[group]]
        if len(set(ids)) != len(ids) or [entry[:2] for entry in marked] != expected:
            raise ValueError(f"{group} definition lines do not uniquely match the registered snapshot")
        definitions[group] = {key: (id_line[2], text_line[2])
                              for key, id_line, text_line in zip(ids, marked[::2], marked[1::2], strict=True)}
    return definitions


def line_views(materials: dict[str, bytes], prd_path: str, machine: dict) -> dict[str, bytes]:
    """Derive line coordinates with the same raw splitlines as the evidence gates."""
    counts = [
        {**row, "line_count": len(materials[row["path"]].splitlines())}
        for row in reg.manifest_for(materials)
    ]
    prd_raw = materials[prd_path]
    definitions = definition_lines(prd_raw.splitlines(), machine)
    return {
        LINE_COUNTS_PATH: json_bytes(counts),
        DEFINITION_LINES_PATH: json_bytes({
            "path": prd_path,
            "sha256": reg.sha(prd_raw),
            **{group: {key: {"start_line": first, "end_line": last}
                       for key, (first, last) in spans.items()}
               for group, spans in definitions.items()},
        }),
    }


def _message(content: bytes) -> bytes:
    if not 0 < len(content) <= MAX_MESSAGE_BYTES:
        raise ValueError("Carbon message exceeds the 160,000 UTF-8 byte limit or is empty")
    return (json.dumps({"event": "user", "message": {"content": content.decode("utf-8")}},
                       ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _material_frames(materials: dict[str, bytes], supplements: dict[str, bytes]) -> bytes:
    frames = []
    for kind, files in (("material", materials), ("supplement", supplements)):
        for path, raw in files.items():
            raw.decode("utf-8")
            header = f"BEGIN {kind} {path} bytes={len(raw)} sha256={reg.sha(raw)}".encode("ascii")
            if FRAME.fullmatch(header) is None:
                raise ValueError(f"invalid review material path: {path}")
            frames.extend((header + b"\n", raw, f"\nEND {kind} {path}\n".encode("ascii")))
    return b"".join(frames)


def _chunk_header(index: int, piece: bytes) -> bytes:
    position = str(index).encode("ascii")
    digest = reg.sha(position + b"\n" + piece)
    return (REQUEST_LINE + digest.encode("ascii") + b"\n"
            + f"Chunk {index}. {CHUNK_INSTRUCTION}".encode("ascii") + b"\n\n")


def part_keys(prd: dict) -> list[dict[str, list[str]]]:
    """Partition the registered keys in numeric order into three REQ and two AC parts."""
    parts = []
    for group, keys in reg.review_keys(prd).items():
        keys.sort(key=lambda key: int(key.split("-")[1]))
        if len(set(keys)) != len(keys):
            raise ValueError(f"duplicate registered {group} keys")
        block_count = 3 if group == "requirements" else 2
        size, remainder = divmod(len(keys), block_count)
        if size + bool(remainder) > MAX_PART_ITEMS:
            raise ValueError(f"registered {group} keys exceed the review part limit")
        start = 0
        for index in range(block_count):
            end = start + size + (index < remainder)
            parts.append({field: keys[start:end] if field == group else [] for field in DEFINITION_FIELDS})
            start = end
    return parts


def _request(prompt: bytes, message_hashes: list[str]) -> bytes:
    digest = reg.sha(json_bytes({"prior_message_sha256": message_hashes, "instruction_sha256": reg.sha(prompt)}))
    return REQUEST_LINE + digest.encode("ascii") + b"\n\n" + prompt


def _review_messages(prompt: bytes, hashes: list[str], parts: list[dict]) -> list[bytes]:
    if len(parts) != PART_COUNT:
        raise ValueError("Carbon review needs exactly five assigned parts")
    messages = []
    hashes = hashes.copy()
    for index, keys in enumerate(parts, start=1):
        instruction = (
            f"评审第 {index}/{PART_COUNT} 部分。使用以下本轮精确键集。\n{PART_INSTRUCTIONS}\n"
            + ("本轮同时提交最终元数据。\n" if index == PART_COUNT else "本轮只提交五个基础字段。\n")
        ).encode("utf-8") + json_bytes(keys)
        if index == 1:
            instruction += b"\n" + prompt
        message = _request(instruction, hashes)
        messages.append(message)
        hashes.append(reg.sha(message))
    return messages


def build_input(prompt: bytes, materials: dict[str, bytes], supplements: dict[str, bytes] | None = None, *,
                parts: list[dict]) -> bytes:
    """Frame original file bytes and pack them into one conversation's stdin."""
    supplements = supplements or {}
    if not materials or materials.keys() & supplements.keys():
        raise ValueError("Carbon materials must be present and disjoint from supplements")
    data = _material_frames(materials, supplements)
    rows, hashes = [], []
    start = 0
    while start < len(data):
        index = len(rows) + 1
        room = MAX_MESSAGE_BYTES - len(_chunk_header(index, b""))
        end = min(start + room, len(data))
        while end < len(data) and data[end] & 0xC0 == 0x80:
            end -= 1
        piece = data[start:end]
        content = _chunk_header(index, piece) + piece
        rows.append(_message(content))
        hashes.append(reg.sha(content))
        start = end
    rows.extend(_message(message) for message in _review_messages(prompt, hashes, parts))
    return b"".join(rows)


def _json(raw: bytes):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=reg._unique_json_object)


def input_messages(raw: bytes) -> list[bytes]:
    """Read canonical NDJSON and bind each exact UTF-8 message content."""
    messages = []
    for line in raw.splitlines(keepends=True):
        row = _json(line)
        payload = row.get("message") if isinstance(row, dict) else None
        if not isinstance(payload, dict) or not isinstance(payload.get("content"), str):
            raise ValueError("invalid Carbon stdin envelope")
        content = payload["content"].encode("utf-8")
        if line != _message(content):
            raise ValueError("invalid or noncanonical Carbon stdin envelope")
        messages.append(content)
    if len(messages) <= PART_COUNT:
        raise ValueError("Carbon stdin needs material chunks and five review parts")
    return messages


def _hash_line(message: bytes) -> str:
    header = message.split(b"\n", 1)[0]
    if re.fullmatch(REQUEST_LINE + rb"[0-9a-f]{64}", header) is None:
        raise ValueError("invalid Carbon request_hash line")
    return header[len(REQUEST_LINE):].decode("ascii")


def check_input(raw: bytes, messages: list[bytes], prompt: bytes, materials: dict[str, bytes],
                supplements: dict[str, bytes], *, parts: list[dict]) -> tuple[list[dict], list[dict]]:
    pieces = []
    chunks = messages[:-PART_COUNT]
    for index, message in enumerate(chunks, start=1):
        _, separator, piece = message.partition(b"\n\n")
        if not separator or not piece or _chunk_header(index, piece) + piece != message:
            raise ValueError("Carbon material chunk does not bind its payload or position")
        pieces.append(piece)
    if messages[-PART_COUNT:] != _review_messages(prompt, [reg.sha(message) for message in chunks], parts):
        raise ValueError("Carbon part request_hash chain or exact key assignment differs from approved instructions")

    data = b"".join(pieces)
    position = 0
    recovered = {"material": {}, "supplement": {}}
    while position < len(data):
        stop = data.find(b"\n", position)
        header = FRAME.fullmatch(data[position:stop]) if stop != -1 else None
        if header is None:
            raise ValueError("invalid Carbon material frame")
        kind, path = (value.decode("ascii") for value in header.groups()[:2])
        size = int(header[3])
        start = stop + 1
        end = start + size
        payload = data[start:end]
        trailer = f"\nEND {kind} {path}\n".encode("ascii")
        if (len(payload) != size or reg.sha(payload).encode("ascii") != header[4]
                or data[end:end + len(trailer)] != trailer or path in recovered[kind]):
            raise ValueError(f"invalid Carbon stdin material bytes, hash or boundary: {path}")
        recovered[kind][path] = payload
        position = end + len(trailer)
    for kind, expected in (("material", materials), ("supplement", supplements)):
        if list(recovered[kind].items()) != list(expected.items()):
            raise ValueError(f"Carbon stdin {kind} coverage differs from the approved original bytes or order")
    if raw != build_input(prompt, materials, supplements, parts=parts):
        raise ValueError("Carbon stdin differs from the approved input")
    return reg.manifest_for(recovered["material"]), reg.manifest_for(recovered["supplement"])


def input_facts(raw: bytes, messages: list[bytes]) -> dict:
    return {"input_sha256": reg.sha(raw), "input_bytes": len(raw), "message_count": len(messages),
            "message_sha256": [reg.sha(message) for message in messages]}


def legacy_answer_schema() -> dict:
    dictionary = {"type": "object", "additionalProperties": True}
    properties = {
        "request_hash": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "part_index": {"type": "integer", "minimum": 1, "maximum": PART_COUNT},
        "findings": {"type": "array", "items": dictionary},
        "conclusion": {"type": "string", "enum": ["pass", "fail"]},
        "brief": {"type": "string"},
        "rubric": dictionary,
        "materials_read": {"type": "array", "items": {"type": "string"}},
        "requirements": dictionary,
        "acceptance": dictionary,
    }
    return {"type": "object", "required": ["request_hash"], "properties": properties,
            "additionalProperties": False}


def answer_schema(parts: list[dict], rubric_ids: list[str] | None = None) -> dict:
    # agy uses one schema throughout the conversation. A branch per turn keeps
    # material acknowledgments small and forces each review part to emit its
    # exact assigned key set instead of a plausible placeholder.
    request_hash = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
    dictionary = {"type": "object", "additionalProperties": True}
    branches = [{"type": "object", "required": ["request_hash"],
                 "properties": {"request_hash": request_hash}, "additionalProperties": False}]
    for index, keys in enumerate(parts, start=1):
        properties = {
            "request_hash": request_hash,
            "part_index": {"const": index},
            "materials_read": {"type": "array", "items": {"type": "string"}},
        }
        required = ["request_hash", "part_index", "materials_read"]
        for group in DEFINITION_FIELDS:
            expected = list(keys[group])
            rule = {"type": "object", "minProperties": len(expected), "maxProperties": len(expected)}
            if expected:
                rule["propertyNames"] = {"enum": expected}
            properties[group] = rule
            required.append(group)
        if index == PART_COUNT:
            rubric = dictionary
            if rubric_ids is not None:
                row = {"type": "object", "required": ["verdict", "evidence"],
                       "properties": {"verdict": {"type": "string", "enum": ["clear", "finding"]},
                                      "evidence": {"type": "array", "items": {"type": "string"}}},
                       "additionalProperties": False}
                rubric = {"type": "object", "required": ["questions"],
                          "properties": {"questions": {"type": "object", "required": rubric_ids,
                                                       "properties": {key: row for key in rubric_ids},
                                                       "additionalProperties": False}},
                          "additionalProperties": False}
            properties.update({
                "findings": {"type": "array", "items": dictionary},
                "conclusion": {"type": "string", "enum": ["pass", "fail"]},
                "brief": {"type": "string"},
                "rubric": rubric,
            })
            required.extend(("findings", "conclusion", "brief", "rubric"))
        branches.append({"type": "object", "required": required, "properties": properties,
                         "additionalProperties": False})
    return {"type": "object", "oneOf": branches}


def command(executable: str, cli_log: Path, budget_s: int, parts: list[dict], *, strict: bool = True,
            rubric_ids: list[str] | None = None) -> list[str]:
    schema = answer_schema(parts, rubric_ids) if strict else legacy_answer_schema()
    return [executable, "--input-format", "stream-json", "--output-format", "stream-json",
            "--model", MODEL, "--mode", "plan", "--sandbox", "--dangerously-skip-permissions",
            "--print-timeout", f"{budget_s}s", "--log-file", str(cli_log),
            "--json-schema", json.dumps(schema, separators=(",", ":"))]


def file_identity(path: Path) -> tuple[int, int] | None:
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return info.st_dev, info.st_ino


def review_deadline(budget_s: int) -> int:
    return time.monotonic_ns() + budget_s * 1_000_000_000


def check_deadline(deadline_ns: int, budget_s: int) -> None:
    if time.monotonic_ns() >= deadline_ns:
        raise ValueError(f"review exceeded {budget_s}s budget")


def run_process(argv: list[str], *, root: Path, stdin: Path, stream: Path, stderr: Path, deadline_ns: int,
                budget_s: int, execution: dict) -> None:
    check_deadline(deadline_ns, budget_s)
    job = _ReviewJob()
    process = None
    exit_code = None
    attached = timed_out = False
    cleanup = []
    try:
        with stdin.open("rb") as source, stream.open("xb") as out, stderr.open("xb") as err:
            process = subprocess.Popen(
                argv, cwd=root, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
                                     "PYTHONPYCACHEPREFIX": str(stream.parent / "pycache")},
                stdin=source, stdout=out, stderr=err,
                creationflags=0x4 | subprocess.CREATE_NO_WINDOW,
            )
        job.attach(process)
        attached = True
        if time.monotonic_ns() >= deadline_ns:
            raise subprocess.TimeoutExpired(argv, budget_s)
        job.resume(process)
        exit_code = process.wait(timeout=max(0, (deadline_ns - time.monotonic_ns()) / 1_000_000_000))
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            job.terminate()
        except OSError as exc:
            cleanup.append(f"TerminateJobObject failed: {exc}")
    finally:
        try:
            job.close()
        except OSError as exc:
            cleanup.append(f"CloseHandle failed: {exc}")
        if process is not None and exit_code is None:
            if not attached:
                try:
                    process.kill()
                except OSError as exc:
                    cleanup.append(f"could not stop suspended executor: {exc}")
            try:
                exit_code = process.wait(timeout=KILL_WAIT_S)
            except (OSError, subprocess.TimeoutExpired) as exc:
                cleanup.append(f"executor did not exit within {KILL_WAIT_S}s: {exc}")
        if process is not None:
            execution["exit_code"] = exit_code
            execution["process_exited"] = exit_code is not None
    if timed_out or cleanup:
        problems = ([f"review exceeded {budget_s}s budget"] if timed_out else []) + cleanup
        raise ValueError(". ".join(problems))


def snapshot(root: Path, workspace: Path) -> dict[str, str]:
    official = reg.dry_run
    repo = official._repo_snapshot(root, reg.DRAWING_ID)
    excluded = official._snapshot(root, (f"dispatch/{reg.DRAWING_ID}", "ledger"))
    isolated = official._snapshot(workspace, tuple(path.name for path in workspace.iterdir()))
    return {
        "repo": reg.sha(json_bytes({path.as_posix(): reg.sha(raw) for path, raw in repo.items()})),
        "excluded": reg.sha(json_bytes(excluded)),
        "workspace": reg.sha(json_bytes(isolated)),
    }


def capture(stream: bytes) -> list[bytes]:
    """Preserve original result envelopes, including diagnostic response text."""
    terminal = []
    for line in stream.splitlines(keepends=True):
        try:
            event = _json(line)
            if isinstance(event, dict) and event.get("event") == "result":
                terminal.append(line)
        except (ValueError, TypeError):
            continue
    return terminal


def merge_parts(rows: list[bytes], parts: list[dict]) -> tuple[bytes, list[dict]]:
    if len(rows) != PART_COUNT:
        raise ValueError("Carbon review part count differs from the five assigned parts")
    merged = {group: {} for group in DEFINITION_FIELDS}
    materials = None
    outputs = []
    for index, (row, keys) in enumerate(zip(rows, parts, strict=True), start=1):
        value = _json(row)["result"]["structured_output"]
        paths = value["materials_read"]
        if not isinstance(paths, list) or any(not isinstance(path, str) for path in paths):
            raise ValueError(f"Carbon part {index} materials_read must list approved material paths")
        if materials is None:
            materials = paths
        elif paths != materials:
            raise ValueError(f"Carbon part {index} materials_read differs from part 1")
        for group, expected in keys.items():
            items = value[group]
            if not isinstance(items, dict):
                raise ValueError(f"Carbon part {index} {group} must be an object")
            if set(merged[group]) & items.keys():
                raise ValueError(f"Carbon part {index} duplicates {group} keys from earlier parts")
            if items.keys() != set(expected):
                raise ValueError(f"Carbon part {index} {group} keys differ from the assigned keys")
            merged[group].update(items)
        outputs.append(value)
    final = outputs[-1]
    answer = {**merged, "materials_read": materials, "request_hash": final["request_hash"],
              **{field: final[field] for field in FINAL_FIELDS}}
    return json_bytes(answer), outputs


def select_part_rows(terminal_rows: list[bytes], messages: list[bytes],
                     recovery_parts: tuple[int, ...] = ()) -> list[bytes]:
    if len(terminal_rows) != len(messages) + len(recovery_parts):
        raise ValueError("Carbon terminal rows do not match the approved and recovered turns")
    material_count = len(messages) - PART_COUNT
    recovered = terminal_rows[len(messages):]
    selected = []
    for part_index in range(1, PART_COUNT + 1):
        if part_index in recovery_parts:
            selected.append(recovered[recovery_parts.index(part_index)])
        else:
            selected.append(terminal_rows[material_count + part_index - 1])
    return selected


def run_model(stdin: bytes, attempt: Path, *, root: Path, budget_s: int, deadline_ns: int, code: str,
              parts: list[dict], rubric_ids: list[str] | None = None) -> dict[str, bytes]:
    if not attempt.is_dir() or any(attempt.iterdir()):
        raise ValueError("Carbon requires a reserved, empty attempt directory")
    temp = reg.outside_repo_temp(root, code=code)
    artifacts = {"input.ndjson": stdin}
    execution = {"argv": None, "cwd": str(root), "budget_s": budget_s, "exit_code": None,
                 "elapsed_ms": None, "before": None, "after": None, "error": None, "process_exited": None}
    scratch_dir = tempfile.TemporaryDirectory(prefix="codist-carbon-review-", dir=temp,
                                               ignore_cleanup_errors=True, delete=False)
    with scratch_dir as name:
        scratch = Path(name)
        paths = {key: scratch / key for key in ("stream.jsonl", "cli.log", "stderr.log")}
        try:
            messages = input_messages(stdin)
            execution.update(input_facts(stdin, messages))
            executable = shutil.which("agy")
            if executable is None:
                raise ValueError("agy executable was not found")
            execution["argv"] = argv = command(str(Path(executable).resolve()), paths["cli.log"], budget_s, parts,
                                               rubric_ids=rubric_ids)
            if len(subprocess.list2cmdline(argv).encode("utf-16-le")) // 2 >= 32767:
                raise ValueError("review argv exceeds the Windows command-line limit")
            workspace = scratch / "workspace"
            workspace.mkdir()
            for path in reg.dry_run._PROTECTED:
                if (root / path).is_dir():
                    shutil.copytree(root / path, workspace / path)
            source = workspace / "input.ndjson"
            source.write_bytes(stdin)
            execution["before"] = snapshot(root, workspace)
            started = time.monotonic_ns()
            try:
                run_process(argv, root=root, stdin=source, stream=paths["stream.jsonl"], stderr=paths["stderr.log"],
                            deadline_ns=deadline_ns, budget_s=budget_s, execution=execution)
            finally:
                execution["elapsed_ms"] = (time.monotonic_ns() - started + 999_999) // 1_000_000
                if execution["process_exited"]:
                    execution["after"] = snapshot(root, workspace)
            if execution["before"] != execution["after"]:
                raise ValueError("agy review wrote to a protected repository or workspace path")
            if execution["exit_code"] != 0:
                raise ValueError(f"agy review exited {execution['exit_code']}")
            if execution["elapsed_ms"] > budget_s * 1000:
                raise ValueError(f"review exceeded {budget_s}s budget")
            stream = paths["stream.jsonl"].read_bytes()
            checked_stream(stream, messages, root=root, parts=parts, rubric_ids=rubric_ids)
            answer, _ = merge_parts(capture(stream)[-PART_COUNT:], parts)
            check_deadline(deadline_ns, budget_s)
            artifacts["answer.json"] = answer
        except BaseException as exc:
            execution["error"] = str(exc)
            raise
        finally:
            if execution["process_exited"] is not False:
                for key, path in paths.items():
                    artifacts[key] = path.read_bytes() if path.is_file() else b""
                artifacts["execution.json"] = json_bytes(execution)
                terminal = capture(artifacts["stream.jsonl"])
                artifacts["terminal.jsonl"] = b"".join(terminal)
                material_count = execution.get("message_count", PART_COUNT) - PART_COUNT
                artifacts[REVIEW_PARTS_FILE] = b"".join(terminal[material_count:])
                for key, raw in artifacts.items():
                    with (attempt / key).open("xb") as original:
                        original.write(raw)
                try:
                    scratch_dir.cleanup()
                except OSError as exc:
                    print(f"Carbon scratch cleanup failed at {scratch}: {exc}", file=sys.stderr)
            else:
                (scratch / "execution.json").write_bytes(json_bytes(execution))
                print(f"Carbon process exit was not confirmed. Raw scratch retained at {scratch}", file=sys.stderr)
    return artifacts


def _check_init(event: dict, root: Path) -> str:
    if event.get("event") != "init" or set(event) != {"event", "conversation_id", "init"}:
        raise ValueError("Carbon stream must start with one init")
    conversation, init = event["conversation_id"], event["init"]
    if not isinstance(conversation, str) or reg.SESSION_ID.fullmatch(conversation) is None:
        raise ValueError("invalid Carbon conversation identity")
    if not isinstance(init, dict) or init.get("model") != MODEL or init.get("permission_mode") != "always-proceed":
        raise ValueError("invalid Carbon model or permission mode")
    if "expanded_commands" in init and init["expanded_commands"] != [{"name": "plan", "type": "system"}]:
        raise ValueError("invalid Carbon plan command")
    if not isinstance(init.get("cwd"), str) or Path(init["cwd"]).resolve(strict=True) != root.resolve(strict=True):
        raise ValueError("Carbon session cwd differs from the approved repository")
    return conversation


def checked_stream(stream: bytes, messages: list[bytes], *, root: Path, parts: list[dict],
                   recovery_parts: tuple[int, ...] = (), rubric_ids: list[str] | None = None) -> str:
    if (len(set(recovery_parts)) != len(recovery_parts)
            or any(type(part) is not int or not 1 <= part <= PART_COUNT for part in recovery_parts)):
        raise ValueError("invalid Carbon recovery part indices")
    events = [_json(line) for line in stream.split(b"\n") if line.strip()]
    if not events or any(not isinstance(event, dict) for event in events):
        raise ValueError("Carbon stream must contain JSON event objects")
    conversation = _check_init(events[0], root)
    turn = 0
    opened = False
    index = -1
    active = False
    continued = False
    previous_step = None
    material_count = len(messages) - PART_COUNT
    total_turns = len(messages) + len(recovery_parts)
    for event in events[1:]:
        kind = event.get("event")
        if kind == "result" and set(event) == {"event", "result"}:
            if not opened or active or turn >= total_turns or (continued and previous_step == "user_input"):
                raise ValueError("unexpected, premature or duplicate Carbon terminal result")
            result = event["result"]
            if (not isinstance(result, dict) or result.get("conversation_id") != conversation or result.get("status") != "SUCCESS"
                    or not isinstance(result.get("response"), str)):
                raise ValueError("Carbon terminal result failed or has the wrong conversation")
            if "json_schema" in result and result["json_schema"] not in (answer_schema(parts, rubric_ids), answer_schema(parts), legacy_answer_schema()):
                raise ValueError("Carbon terminal result has the wrong JSON Schema")
            value = result.get("structured_output")
            if turn < len(messages):
                message_index = turn
                part_index = turn - material_count + 1
                superseded = part_index in recovery_parts
            else:
                part_index = recovery_parts[turn - len(messages)]
                message_index = material_count + part_index - 1
                superseded = False
            if not superseded:
                fields = {"request_hash"} if part_index < 1 else PART_FIELDS
                if part_index == PART_COUNT:
                    fields = fields | FINAL_FIELDS
                if (not isinstance(value, dict) or set(value) != fields
                        or value.get("request_hash") != _hash_line(messages[message_index])):
                    raise ValueError("Carbon terminal structured_output does not match its turn fields or request_hash")
                if part_index >= 1 and (type(value["part_index"]) is not int or value["part_index"] != part_index):
                    raise ValueError("Carbon terminal structured_output has the wrong part_index")
            opened = False
            continued = False
            turn += 1
            continue
        if kind != "step_update" or set(event) != {"event", "step_update"}:
            raise ValueError("unexpected or duplicate Carbon stream event")
        step = event["step_update"]
        if not isinstance(step, dict):
            raise ValueError("invalid Carbon stream step payload")
        step_type, state, step_index = step.get("step_type"), step.get("state"), step.get("step_index")
        if step_type == "tool" or {"tool_name", "tool_info"} & step.keys():
            raise ValueError("Carbon review must make zero tool calls")
        if (step.get("conversation_id") != conversation or type(step_index) is not int or step_index < 0
                or state not in {"ACTIVE", "DONE", "ERROR"} or turn >= total_turns):
            raise ValueError("invalid Carbon stream step or conversation")
        if step_type in {"error_message", "system_message"}:
            # agy can emit a diagnostic and then complete the same turn
            # successfully. These events carry no content; the terminal result
            # remains authoritative.
            if (not opened or active or state != "DONE" or step.keys() != STEP_FIELDS | {"duration_seconds"}
                    or type(step["duration_seconds"]) not in (int, float) or step["duration_seconds"] < 0
                    or (step_type == "error_message" and step["duration_seconds"] != 0)):
                raise ValueError("unexpected Carbon error diagnostic")
        elif step_type == "user_input" and state == "DONE":
            if not opened and step.keys() == STEP_FIELDS:
                opened = True
            elif (opened and not active and not continued and previous_step == "agent_response"
                  and step_index == index + 1 and step.keys() == STEP_FIELDS | {"duration_seconds"}
                  and type(step["duration_seconds"]) in (int, float) and step["duration_seconds"] == 0):
                # Native agy may continue a response before its single result.
                # Replay also checks that the CLI sent only the approved stdin messages.
                continued = True
            else:
                raise ValueError("unexpected Carbon stream step")
        elif not opened or step_type not in {"agent_response", "checkpoint", "finish"}:
            raise ValueError("unexpected Carbon stream step")
        elif continued and previous_step == "user_input" and step_type != "agent_response":
            raise ValueError("missing Carbon agent response after native continuation")
        if step_type == "agent_response":
            if "text_delta" in step and not isinstance(step["text_delta"], str):
                raise ValueError("invalid Carbon text_delta")
        elif state != "DONE":
            if (step_type == "finish" and state == "ERROR"
                    and step.keys() == STEP_FIELDS | {"duration_seconds"}
                    and type(step["duration_seconds"]) in (int, float) and step["duration_seconds"] >= 0):
                pass
            else:
                raise ValueError("unexpected ACTIVE Carbon step")
        if active:
            if step_type != "agent_response" or step_index != index:
                raise ValueError("unfinished Carbon agent response")
        elif step_index <= index:
            raise ValueError("duplicate or out-of-order Carbon step")
        index = step_index
        active = state == "ACTIVE"
        previous_step = step_type
    if turn != total_turns or opened:
        raise ValueError("Carbon terminal result count differs from the input message count")
    return conversation


def replay(artifacts: dict[str, bytes], prompt: bytes, materials: dict[str, bytes], *, root: Path,
           budget_s: int, parts: list[dict], supplements: dict[str, bytes] | None = None,
           deadline_ns: int | None = None, rubric_ids: list[str] | None = None) -> dict:
    if deadline_ns is None:
        deadline_ns = review_deadline(budget_s)
    check_deadline(deadline_ns, budget_s)
    stdin = artifacts["input.ndjson"]
    messages = input_messages(stdin)
    coverage, supplement = check_input(stdin, messages, prompt, materials, supplements or {}, parts=parts)
    facts = input_facts(stdin, messages)
    execution = _json(artifacts["execution.json"])
    argv = execution["argv"]
    executable = Path(argv[0])
    cli = Path(argv[argv.index("--log-file") + 1])
    before = execution["before"]
    original_budget_s = execution.get("original_budget_s")
    allowed_argv = [command(str(executable), cli, budget_s, parts, rubric_ids=rubric_ids),
                    command(str(executable), cli, budget_s, parts),
                    command(str(executable), cli, budget_s, parts, strict=False)]
    if original_budget_s is not None:
        if type(original_budget_s) is not int or not 0 < original_budget_s <= budget_s:
            raise ValueError("Carbon original budget is invalid")
        allowed_argv.append(command(str(executable), cli, original_budget_s, parts, strict=False))
    if (not executable.is_absolute() or executable.name.lower() not in {"agy", "agy.exe"}
            or executable.resolve().is_relative_to(root.resolve())
            or not cli.is_absolute() or cli.resolve().is_relative_to(root.resolve()) or cli.name != "cli.log"
            or argv not in allowed_argv
            or execution["cwd"] != str(root) or execution["budget_s"] != budget_s
            or type(execution["exit_code"]) is not int or execution["exit_code"] != 0
            or type(execution["elapsed_ms"]) is not int or not 0 <= execution["elapsed_ms"] <= budget_s * 1000
            or execution["error"] is not None or execution.get("process_exited") is not True
            or any(execution.get(key) != value for key, value in facts.items())
            or type(execution.get("message_count")) is not int or type(execution.get("input_bytes")) is not int
            or before != execution["after"] or set(before) != set(SNAPSHOTS)
            or any(re.fullmatch(r"[0-9a-f]{64}", digest) is None for digest in before.values())):
        raise ValueError("Carbon execution record does not prove approved argv, stdin, budget and unchanged snapshots")
    resume = execution.get("resume")
    if resume is None:
        recovery_parts = ()
    else:
        if not isinstance(resume, dict) or set(resume) != {"argv", "elapsed_ms", "message_count", "part_indices"}:
            raise ValueError("Carbon resume record is malformed")
        part_indices = resume["part_indices"]
        if (not isinstance(part_indices, list) or not part_indices
                or any(type(part) is not int or not 1 <= part <= PART_COUNT for part in part_indices)
                or len(set(part_indices)) != len(part_indices)
                or resume["message_count"] != len(part_indices)):
            raise ValueError("Carbon resume part indices are invalid")
        recovery_parts = tuple(part_indices)
    stream = artifacts["stream.jsonl"]
    conversation = checked_stream(stream, messages, root=root, parts=parts, recovery_parts=recovery_parts,
                                  rubric_ids=rubric_ids)
    log = artifacts["cli.log"]
    starts = re.findall(
        rb'Print mode: starting \(promptLength=([0-9]+), model="([^"]+)", conversationID="([^"]*)"\)', log,
    )
    if resume is None:
        expected_starts = [(b"0", MODEL.encode("ascii"), b"")]
        expected_sends = [conversation.encode("ascii")] * len(messages)
    else:
        count = resume["message_count"]
        resume_argv = resume["argv"]
        if type(count) is not int or count <= 0 or not isinstance(resume_argv, list):
            raise ValueError("Carbon resume record has an invalid message count or argv")
        try:
            resume_cli = Path(resume_argv[resume_argv.index("--log-file") + 1])
        except (ValueError, IndexError, TypeError) as exc:
            raise ValueError("Carbon resume argv has no CLI log") from exc
        if (not resume_cli.is_absolute() or resume_cli.resolve().is_relative_to(root.resolve())
                or resume_cli.name != "cli.log"
                or resume_argv != command(str(executable), resume_cli, budget_s, parts, rubric_ids=rubric_ids) + ["--conversation", conversation]):
            raise ValueError("Carbon resume argv does not prove the same approved conversation")
        if (type(resume["elapsed_ms"]) is not int or not 0 <= resume["elapsed_ms"] <= execution["elapsed_ms"]):
            raise ValueError("Carbon resume elapsed time is invalid")
        expected_starts = [(b"0", MODEL.encode("ascii"), b""), (b"0", MODEL.encode("ascii"), conversation.encode("ascii"))]
        expected_sends = [conversation.encode("ascii")] * (len(messages) + count)
    if (starts != expected_starts or log.count(b"Print mode: starting (") != len(expected_starts)
            or log.count(b"Print mode: enabling terminal sandbox for this session") != len(expected_starts)
            or re.findall(rb"Print mode: applying agent mode ([^\r\n]+)", log) != [b"plan"] * len(expected_starts)):
        raise ValueError("Carbon CLI log does not prove stream stdin, model, plan and terminal sandbox")
    sends = re.findall(rb"Print mode: conversation=([^,\r\n]+), sending message\r?$", log, re.MULTILINE)
    if sends != expected_sends:
        raise ValueError("Carbon CLI log does not bind each stdin message to the single conversation")
    terminal_rows = capture(stream)
    terminal = b"".join(terminal_rows)
    selected_rows = select_part_rows(terminal_rows, messages, recovery_parts)
    part_raw = artifacts[REVIEW_PARTS_FILE]
    if terminal != artifacts["terminal.jsonl"] or part_raw != b"".join(selected_rows):
        raise ValueError("Carbon terminal or review part originals differ from the original stream")
    answer, outputs = merge_parts(selected_rows, parts)
    if answer != artifacts["answer.json"]:
        raise ValueError("Carbon merged answer differs from the original stream")
    reg.checked_path_answer(answer, coverage, code="E_CARBON_INPUT_COVERAGE")
    review_parts = [
        {"part_index": value["part_index"], "keys": keys, "message_sha256": reg.sha(message),
         "request_hash": value["request_hash"], "structured_output_sha256": reg.sha(json_bytes(value))}
        for message, keys, value in zip(messages[-PART_COUNT:], parts, outputs, strict=True)
    ]
    check_deadline(deadline_ns, budget_s)
    return {"session": conversation, "sandbox": SANDBOX, "elapsed_ms": execution["elapsed_ms"],
            "binding": {"coverage_mode": COVERAGE_MODE, **facts,
                        "terminal_sha256": reg.sha(terminal), "terminal_bytes": len(terminal),
                        "review_part_count": PART_COUNT, "review_parts": review_parts,
                        "merged_answer_sha256": reg.sha(answer), "merged_answer_bytes": len(answer),
                        "request_hash": _hash_line(messages[-1]), "tool_calls": 0,
                        "material_coverage": coverage, "supplemental_coverage": supplement}}
