"""只读 unified diff 的任务越界判定：diff 解析与按序判定。

声明形状与目标判定在 ``ownership``（io 层同层的属主权威）；本模块只保留：

- unified diff 的严格解析（截断、路径逃逸、hunk 行数不符都拒绝）；
- 按序判定：forbidden → 删除 → ``writes`` → 新增/``created`` → ``import_only`` →
  模块与模块测试 → ``generated`` → ``OWNERS`` / ``modified`` → ``E_OWNER_UNKNOWN``。

``created`` 只吃 ``--baseline`` 传入的路径表，本模块不跑 git（D-03）。
"""

from __future__ import annotations

import argparse, ast, json, os, re, stat
from dataclasses import dataclass
from hashlib import file_digest
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import arch_schema, arch_snapshot, drawing_registry, ownership, prd_parse, supervisor_lease
from .canonical import content_hash
from .drawing_codes import DRAWING_CODES
from .drawing_parse import parse_document
from .ownership import Issue, OwnerEntry, RepoIndex, relative_path

SCOPE_CODES = {
    "E_SCOPE_DRIFT": {"fix": "将改动收回任务声明范围；需扩权时申请修订声明，不自行改图纸。"},
    "E_SCOPE_DECL_INVALID": {"fix": "申请修订 import_only：使用非空相对路径数组，排除 .. 和 forbidden 路径。"},
}
_HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)")
_GIT_PATHS = re.compile(r'("(?:\\.|[^"])*"|a/.*?) ("(?:\\.|[^"])*"|b/.*)')


@dataclass(frozen=True)
class ChangedLine:
    """删除行使用旧文件行号，新增行使用新文件行号。"""

    line: int
    kind: str
    text: str


@dataclass(frozen=True)
class FileDiff:
    path: str
    changes: tuple[ChangedLine, ...]
    is_new: bool = False
    is_deleted: bool = False
    previous_path: str | None = None


def _diff_path(value: str) -> str | None:
    value = value.split("\t", 1)[0]
    if value.startswith('"'):
        try:
            value = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            raise ValueError("diff 路径引号无效") from None
    if value == "/dev/null":
        return None
    if not isinstance(value, str) or not value.startswith(("a/", "b/")):
        raise ValueError("diff 文件路径必须带 a/ 或 b/ 前缀")
    return relative_path(value[2:])


def _read_hunk(lines: list[str], index: int) -> tuple[int, list[ChangedLine]]:
    match = _HUNK.fullmatch(lines[index])
    if match is None:
        raise ValueError("diff hunk 头无效")
    old, old_count, new, new_count = match.groups()
    old_line, new_line = int(old), int(new)
    old_left = int(old_count) if old_count is not None else 1
    new_left = int(new_count) if new_count is not None else 1
    if (old_left and not old_line) or (new_left and not new_line):
        raise ValueError("非空 hunk 行号必须大于零")
    index += 1
    changes: list[ChangedLine] = []
    while old_left or new_left:
        if index >= len(lines):
            raise ValueError("diff hunk 被截断")
        text = lines[index]
        index += 1
        if text == "\\ No newline at end of file":
            continue
        kind = text[:1]
        if kind not in (" ", "+", "-"):
            raise ValueError("diff hunk 变更行无效")
        if kind == "-":
            changes.append(ChangedLine(old_line, kind, text[1:]))
        elif kind == "+":
            changes.append(ChangedLine(new_line, kind, text[1:]))
        if kind != "+":
            old_line, old_left = old_line + 1, old_left - 1
        if kind != "-":
            new_line, new_left = new_line + 1, new_left - 1
        if old_left < 0 or new_left < 0:
            raise ValueError("diff hunk 行数与头不符")
    if index < len(lines) and lines[index] == "\\ No newline at end of file":
        index += 1
    return index, changes


def _parse_file(lines: list[str]) -> FileDiff:
    match = _GIT_PATHS.fullmatch(lines[0][len("diff --git "):])
    if match is None:
        raise ValueError("diff --git 文件头无效")
    source, target = (_diff_path(value) for value in match.groups())
    old, new = source, target
    old_seen = new_seen = deleted = created = False
    changes: list[ChangedLine] = []
    index = 1
    while index < len(lines):
        text = lines[index]
        if text.startswith("@@"):
            if not old_seen or not new_seen:
                raise ValueError("diff hunk 缺少 --- / +++ 文件头")
            index, chunk = _read_hunk(lines, index)
            changes.extend(chunk)
            continue
        if text.startswith("--- "):
            if old_seen or new_seen or changes:
                raise ValueError("diff 的 --- 文件头重复或顺序无效")
            old, old_seen = _diff_path(text[4:]), True
            if old is not None and old != source:
                raise ValueError("diff 的旧路径与文件头不符")
        elif text.startswith("+++ "):
            if not old_seen or new_seen or changes:
                raise ValueError("diff 的 +++ 文件头重复或顺序无效")
            new, new_seen = _diff_path(text[4:]), True
            if new is not None and new != target:
                raise ValueError("diff 的新路径与文件头不符")
        elif text.startswith("deleted file mode "):
            deleted = True
        elif text.startswith("new file mode "):
            created = True
        elif text.startswith("rename from ") or text.startswith("rename to "):
            pass
        elif not text.startswith(("index ", "old mode ", "new mode ",
                                  "similarity index ", "dissimilarity index ")):
            raise ValueError("diff 含不支持或多余的内容；需要逐行 unified diff")
        index += 1
    if (old_seen or new_seen) and old_seen != new_seen:
        raise ValueError("diff 文件头不完整")
    path = new if new is not None else old
    is_new = created or (old_seen and old is None)
    is_deleted = deleted or (new_seen and new is None)
    return FileDiff(path, tuple(changes), is_new, is_deleted,
                    old if old is not None and old != path else None)


def parse_diff(text: str) -> tuple[FileDiff, ...]:
    """解析多个 diff --git 文件段；拒绝截断/不可解析输入，空 diff 返回空元组。"""
    lines = text.splitlines()
    if not lines or not text.strip():
        return ()
    starts = [index for index, line in enumerate(lines) if line.startswith("diff --git ")]
    if not starts or starts[0] != 0:
        raise ValueError("需要以 diff --git 开始的 unified diff")
    ends = starts[1:] + [len(lines)]
    return tuple(_parse_file(lines[start:end]) for start, end in zip(starts, ends))


def _read_input(root: Path, name: str, label: str) -> str:
    try:
        return (root / name).read_text(encoding="utf-8")
    except (OSError, UnicodeError, ValueError):
        raise ValueError(f"{label} 文件无法按 UTF-8 读取") from None


def baseline_paths(root: Path, name: str) -> frozenset[str]:
    """``--baseline`` 的路径表：一行一条，空行与 ``#`` 注释忽略。"""
    values: set[str] = set()
    for line in _read_input(root, name, "--baseline").splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        values.add(relative_path(text, allow_dir=True))
    return frozenset(values)


def _finding(issue: Issue) -> dict[str, Any]:
    spec = SCOPE_CODES.get(issue.code)
    fix = spec["fix"] if spec is not None else DRAWING_CODES[issue.code].fix
    return {"code": issue.code, "path": issue.path, "line": issue.line,
            "detail": issue.detail, "fix": fix}


def _sort(findings: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(findings, key=lambda item: (item["path"], item["line"], item["code"], item["detail"]))


def judge(
    files: Sequence[FileDiff],
    drawing: dict[str, Any],
    task: dict[str, Any],
    *,
    owners: Sequence[OwnerEntry] = (),
    baseline: frozenset[str] | None = None,
    repo: RepoIndex | None = None,
    head_paths: frozenset[str] | None = None,
    blocks: Sequence[dict[str, Any]] | None = None,
    root: str | Path = ".",
) -> list[dict[str, Any]]:
    """用图纸机器块和选定任务判定；不读 diff 之外的工作区，返回有序 findings。

    ``head_paths`` 是 rev23 之前对 ``baseline`` 的旧名，只为既有测试保留；新调用用
    ``baseline``（``created`` 只吃显式传入的路径表，见 D-03）。

    ``blocks`` 是全局属主视图（所有已注册图）；给定时按它判已移交模块（F2），
    不给时只按传入图纸判（既有表驱动测试）。
    """
    if baseline is None:
        baseline = head_paths
    issues = ownership.declaration_issues(drawing, task, owners=owners, baseline=baseline,
                                          blocks=blocks, root=root)
    issues.extend(ownership.owner_issues(owners))
    findings = [_finding(issue) for issue in issues]
    if any(issue.code == "E_SCOPE_DECL_INVALID" for issue in issues):
        return _sort(findings)  # 声明坏掉时先报声明，不先被 forbidden 拦（C-05）
    for file in files:
        paths = {file.path}
        if file.previous_path is not None:
            paths.add(file.previous_path)
        for path in sorted(paths):
            issue = ownership.judge_file(file, path, drawing, task,
                                         owners=owners, baseline=baseline, repo=repo,
                                         blocks=blocks, root=root)
            if issue is not None:
                findings.append(_finding(issue))
    return _sort(findings)


def check(diff_path: str, drawing_path: str, task_id: str, *, root: str = ".",
          baseline: str | None = None) -> list[dict[str, Any]]:
    """EP-07 的只读应用入口；只读传入的 diff、图纸、基线路径表与 OWNERS 表。"""
    base = Path(root)
    files = parse_diff(_read_input(base, diff_path, "--diff"))
    drawing, errors = parse_document(_read_input(base, drawing_path, "--drawing"))
    if drawing is None or errors:
        raise ValueError("图纸机器块解析失败")
    tasks = drawing.get("tasks")
    if not isinstance(tasks, list) or not all(isinstance(task, dict) for task in tasks):
        raise ValueError("图纸 tasks 必须是任务对象数组")
    selected = [task for task in tasks if task.get("task_id") == task_id]
    if len(selected) != 1:
        raise ValueError("--task 必须在图纸中唯一存在")
    paths = baseline_paths(base, baseline) if baseline is not None else None
    return judge(files, drawing, selected[0], owners=ownership.load_owners(base),
                 baseline=paths, repo=ownership.repo_index(base),
                 blocks=ownership.registered_blocks(base), root=base)


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError("参数缺失或无效；用 --help 查看用法")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="python -m codist.scope_drift")
    subparsers = parser.add_subparsers(dest="command", required=True, parser_class=_ArgumentParser)
    command = subparsers.add_parser("check")
    command.add_argument("--diff", required=True)
    command.add_argument("--drawing", required=True)
    command.add_argument("--task", required=True)
    command.add_argument("--root", default=".")
    command.add_argument("--baseline", default=None, help="基线路径表；created 只吃它")
    try:
        args = parser.parse_args(argv)
        findings = check(args.diff, args.drawing, args.task, root=args.root, baseline=args.baseline)
    except ValueError as exc:
        print(f"scope_drift: 参数/输入错误：{exc}")
        return 3
    for finding in findings:
        print(f"{finding['code']} {finding['path']}:{finding['line']} {finding['detail']}")
        print(f"  fix: {finding['fix']}")
    return 2 if findings else 0


_PROTECTED_SUP_FILES = frozenset({"queue.json", "adhoc_state.json", "budget.json", "wake_packet.json", "stall.json"})
_REGISTERED_SPEC = {"prd.registered": ("prd", "prd_id", prd_parse.parse_document), "arch.registered": ("arch", "arch_id", arch_schema.parse), "drawing.validated": ("drawings", "drawing_id", parse_document)}

def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()

def registered_core_targets(root: Path, events: Sequence[Mapping[str, Any]]) -> dict[str, tuple[str, Any, set[tuple[str, int]], bool]]:
    targets: dict[str, tuple[str, Any, set[tuple[str, int]], bool]] = {}
    for ev in events:
        spec, pay = _REGISTERED_SPEC.get(ev.get("type", "")), ev.get("payload") or {}
        if not spec or not isinstance(name := pay.get(spec[1]), str) or type(rev := pay.get("revision")) is not int:
            continue
        (folder, key, parser), ident = spec, (name, rev)
        targets.setdefault(f"{folder}/{name}.md", (key, parser, set(), False))[2].add(ident)
        targets[arch_snapshot.snapshot_path(root, name, rev).relative_to(root).as_posix() if folder == "arch" else f"{folder}/archive/{name}.rev{rev}.md"] = (key, parser, {ident}, True)
        if folder in ("prd", "drawings"):
            sidecar = None if folder == "prd" else (lambda _t, p=dict(pay): ((r := drawing_registry._artifact_matches(root, p))[0], [r[1]] if r[1] else []))
            targets[f"{folder}/{name}.rev{rev}.json"] = (key, sidecar, {ident}, True)
    return targets

def task_write_contract(root: Path, pin: Any, task_id: str, normalize: Callable[..., str]) -> tuple[frozenset[str], dict[str, dict[str, Any]]] | None:
    block = drawing_registry._registered_text_block(root, pin.drawing_id, pin.revision, pin.drawing_hash)
    if block is None or not isinstance(block.get("tasks"), list) or (task := next((row for row in block["tasks"] if isinstance(row, Mapping) and row.get("task_id") == task_id), None)) is None:
        return None
    decls = task.get("declarations") if isinstance(task.get("declarations"), Mapping) else {}
    scope, rules = set(), {}
    for kind in ("modified", "created", "retires", "writes"):
        for entry in decls.get(kind) or ():
            path = entry.get("path") if isinstance(entry, Mapping) else (entry if kind == "writes" else None)
            if isinstance(path, str):
                rel = normalize(path, "/adhoc/write_authority", allow_dir=kind in ("created", "writes"))
                scope.add(rel)
                if kind == "modified" and isinstance(entry, Mapping) and (ownership._line_ranges(entry) or entry.get("fields")):
                    rules[rel] = dict(entry)
    scope.update(normalize(i["name"], "/adhoc/write_authority") for i in task.get("deliverables") or () if isinstance(i, Mapping) and i.get("kind") == "artifact" and isinstance(i.get("name"), str))
    return frozenset(scope), rules

def fingerprint_core(root: Path, rel: str, conf: tuple[str, Any, set[tuple[str, int]], bool] | None) -> str | None:
    path = root / rel
    if any(anc != Path(".") and supervisor_lease.is_link_stat((root / anc).lstat()) for anc in reversed(path.relative_to(root).parents)) or supervisor_lease.is_link_stat(path.lstat()):
        raise ValueError("core protected path or ancestor is linked")
    mode = path.lstat().st_mode
    if stat.S_ISDIR(mode) and conf is None:
        return "dir"
    if not stat.S_ISREG(mode):
        raise ValueError("core protected path is not a regular file")
    if rel == "ledger/.lock" or conf is None:
        return "lock" if rel == "ledger/.lock" else "file:" + file_sha256(path)
    key, parser, idents, fixed = conf
    blk, findings = parser(path.read_text(encoding="utf-8")) if parser else (json.loads(path.read_text(encoding="utf-8"))["machine"], [])
    if not isinstance(blk, dict) or findings:
        raise ValueError("corrupt registered confirmation")
    if (ident := (blk.get(key), blk.get("revision"))) in idents:
        return "conf:" + content_hash([ident, {k: blk[k] for k in ("confirmation",) if k in blk}, file_sha256(path)])
    if fixed:
        raise ValueError("registered archive identity mismatch")
    return None

def is_static_core_denylist(parts: Sequence[str]) -> bool:
    low = [p.lower() for p in parts]
    return bool(low) and (low[0] == "ledger" or low[-1] == "registry.json" or low == ["docs", "plan.milestones.json"] or (len(low) == 3 and low[:2] == ["run", "supervisor"] and low[2] in _PROTECTED_SUP_FILES) or (len(low) >= 2 and low[:2] == ["run", "inbox"]) or (len(low) >= 3 and low[:3] == ["run", "supervisor", "inflight"]) or (low[0] == "reqdiscuss" and low[-1] == "coverage.json") or (len(low) > 1 and low[0] == "dispatch" and low[1] == "briefs") or (low[0] == "dispatch" and low[-1] == "dry-run.md") or (low[0] == "reviews" and low[-1].endswith(".placeholder.json")))

def artifact_scope_ok(rel: str, wt: str, ak: str) -> bool:
    if is_static_core_denylist(rel.split("/")):
        return False
    if (wt, ak) == ("code", "code"):
        return rel.split("/", 1)[0].lower() not in ("prd", "arch", "drawings", "reqdiscuss", "reviews", "ledger") and rel != "docs/MILESTONES.draft.md"
    return rel == "docs/MILESTONES.draft.md" if (wt, ak) == ("management", "milestones") else ((p := {("requirements", "reqdiscuss"): "reqdiscuss/", ("requirements", "prd"): "prd/", ("arch", "arch"): "arch/", ("management", "drawing"): "drawings/"}.get((wt, ak))) is not None and rel.startswith(p))

def is_core_protected_path(root: Path, rel: str, events: Sequence[Mapping[str, Any]]) -> bool:
    if is_static_core_denylist(rel.split("/")) or ((entry := registered_core_targets(root, events).get(rel)) is not None and (entry[3] or not (fp := root / rel).exists() or supervisor_lease.is_link_stat(fp.lstat()))):
        return True
    try:
        return False if entry is None else (not isinstance((res := entry[1]((root / rel).read_text(encoding="utf-8")))[0], dict) or bool(res[1]) or (res[0].get(entry[0]), res[0].get("revision")) in entry[2])
    except (OSError, ValueError, UnicodeError):
        return True

def workspace_snapshots(root: Path, events: Sequence[Mapping[str, Any]]) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    core, errs, ws = {}, {}, {}
    targets: dict[str, Any] = {**{p: None for p in ("docs/plan.milestones.json", *(f"run/supervisor/{f}" for f in _PROTECTED_SUP_FILES))}, **registered_core_targets(root, events)}
    for cur_dir, dirs, files in os.walk(root, followlinks=False, onerror=lambda e: errs.__setitem__(Path(e.filename).relative_to(root).as_posix() if e.filename and Path(e.filename).is_relative_to(root) else ".", str(e))):
        rel_dir, kept = (() if (parent := Path(cur_dir)) == root else parent.relative_to(root).parts), []
        targets.update({"/".join(rp): None for name in dirs + files if is_static_core_denylist(rp := (*rel_dir, name))})
        for d in dirs:
            low = [p.lower() for p in (*rel_dir, d)]
            if (not rel_dir and d in {".git", "__pycache__", ".venv"}) or (low[0] == "run" and low not in (["run"], ["run", "supervisor"]) and low[:2] != ["run", "inbox"] and low[:3] != ["run", "supervisor", "inflight"]):
                continue
            if not supervisor_lease.is_link_stat((dp := parent / d).lstat()):
                kept.append(d)
            else:
                ws[rel_d := "/".join((*rel_dir, d))] = "dirlink"
                try:
                    outside = not dp.resolve(strict=True).is_relative_to(root)
                except (OSError, RuntimeError):
                    outside = True
                if outside or (rel_dir and rel_dir[0].lower() in {"ledger", "reviews", "dispatch", "run"}) or d.lower() in {"ledger", "reviews", "dispatch", "run"}:
                    errs[rel_d] = "linked protected or escaping directory"
        dirs[:] = kept
        for name in files:
            if (rp := (*rel_dir, name))[0].lower() in ("ledger", "run") or is_static_core_denylist(rp) or (rel := "/".join(rp)) in targets:
                continue
            try:
                ws[rel] = "link" if supervisor_lease.is_link_stat(st := (p := parent / name).lstat()) else (file_sha256(p) if stat.S_ISREG(st.st_mode) else "")
            except OSError as exc:
                errs[rel] = str(exc)
    for rel, conf in sorted(targets.items()):
        try:
            if (fp := fingerprint_core(root, rel, conf)) is not None:
                core[rel] = fp
            elif (p := root / rel).is_file() and not supervisor_lease.is_link_stat(p.lstat()):
                ws[rel] = file_sha256(p)
        except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
            if not isinstance(exc, FileNotFoundError):
                errs[rel] = str(exc)
    return core, errs, {k: v for k, v in ws.items() if v}


if __name__ == "__main__":
    raise SystemExit(main())
