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
from datetime import date
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import (
    alignment, arch_impact, arch_model, arch_schema, checklist, clock, closure_model, debt_due,
    drawing_prd, ledger_core, ledger_codes, ledger_store, ownership, plan_inputs, prd_consistency,
    review_debt, run_debt, teaching,
)
from .canonical import sha256_hex
from .drawing_codes import DRAWING_CODES
from .entry_authority import FORWARD

#: 单条证据超时上限（秒）。实测依据：``tests.test_gate_liveness.GateLiveness`` 含 9 场景族
#: 真实门禁跃迁与 DRW-0031/T01/C-07 的 12 模块套件：实测 68.7s 与 113.5s（120s 只剩 5%，隔离副本里必超）。
EVIDENCE_TIMEOUT = 300
#: 整仓套件超时上限（秒，REQ-64“收口可复跑”）。``unittest discover -s tests -t .`` 历史测量（选 1800s 依据）：
#: 3454 tests / 970–1132s（原 600s 超时）；M7B 终验 3455 tests / 1202.5s（1800s ≈ 1.50×）。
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
CLOSURE_SCHEMA = "codist/closure@1"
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


def _l1_inputs(
    root: Path, milestone: str, prd: Mapping[str, Any],
    blocks: Sequence[Mapping[str, Any]], deferred: Mapping[str, Any],
    req_ids: Sequence[str], *, today: date,
) -> dict[str, Any]:
    tasks: list[dict[str, Any]] = []
    for block in blocks:
        if block.get("milestone") != milestone:
            continue
        for task in block.get("tasks") or []:
            if not isinstance(task, Mapping):
                continue
            steps: dict[str, Mapping[str, Any]] = {}
            duplicates: list[str] = []
            for step in task.get("steps") or []:
                run = step.get("run") if isinstance(step, Mapping) else None
                if not isinstance(run, Mapping) or not isinstance(run.get("id"), str):
                    continue
                if run["id"] in steps:
                    duplicates.append(run["id"])
                steps[run["id"]] = run
            done = task.get("done_when") if isinstance(task.get("done_when"), Mapping) else {}
            evidence = []
            for evidence_id in done.get("evidence") or []:
                if not isinstance(evidence_id, str):
                    continue
                run = steps.get(evidence_id)
                evidence.append({
                    "id": evidence_id,
                    "cmd": run.get("cmd") if run else None,
                    "expect_exit": run.get("expect_exit") if run else None,
                    "expect_code": run.get("expect_code") if run else None,
                })
            tasks.append({"drawing": block.get("drawing_id"),
                          "task": task.get("task_id"), "evidence": evidence,
                          "duplicate_step_ids": sorted(set(duplicates))})
    tasks.sort(key=lambda item: (str(item["drawing"]), str(item["task"])))
    prd_acs = {item.get("ac_id"): item for item in prd.get("acceptance") or []
               if isinstance(item, Mapping) and isinstance(item.get("ac_id"), str)}
    deferred_acs = closure_model.deferred_index(deferred, "ac_deferred", "ac_id")
    acs: list[dict[str, Any]] = []
    for ac_id in closure_model.milestone_acs(prd, req_ids)[1]:
        node = prd_acs.get(ac_id) or {}
        verify = node.get("verify") if isinstance(node.get("verify"), Mapping) else {}
        entry = deferred_acs.get(ac_id)
        item: dict[str, Any] = {"ac_id": ac_id, "kind": verify.get("kind"),
                                "deferred": entry is not None}
        if entry is not None:
            item.update({key: entry.get(key)
                         for key in ("owner", "due_milestone", "destination")})
        elif item["kind"] == "command":
            item.update({"cmd": verify.get("cmd"), "expect_exit": verify.get("expect_exit"),
                         "expect_code": verify.get("expect_code")})
        elif item["kind"] == "cases":
            # REQ-116：声明原样带进 L1（按声明顺序），执行事实由 ``_run_cases`` 收集。
            setup = verify.get("setup")
            item["setup"] = [step for step in setup if isinstance(step, str)] \
                if isinstance(setup, list) else []
            cases = verify.get("cases")
            item["cases"] = [
                {"id": case.get("id"), "cmd": case.get("cmd"),
                 "expect_exit": case.get("expect_exit"),
                 "expect_code": case.get("expect_code")}
                for case in (cases if isinstance(cases, list) else [])
                if isinstance(case, Mapping)
            ]
        elif item["kind"] == "manual":
            item["manual_status"] = checklist.manual_status(root, ac_id, milestone, today=today)
        elif item["kind"] == "file":
            item.update({"path": verify.get("path"), "contains": verify.get("contains")})
        acs.append(item)
    return {"milestone": milestone, "tasks": plan_inputs.apply_replay_basis(tasks, root, milestone), "acs": acs}


def _argv(cmd: Any) -> list[str] | None:
    if not isinstance(cmd, str) or not cmd.strip():
        return None
    tokens = cmd.split()
    if tokens and tokens[0] == "{python}":
        tokens[0] = sys.executable
    return tokens or None


def _is_closure_run(argv: Sequence[str]) -> bool:
    """是不是真的 ``python -m codist.closure ...``（不是 argv 里恰好出现这个字符串）。

    这里只判**模块调用**；“这条命令是不是在复跑本次收口自己的根”由
    :func:`_is_self_closure_run` 判，两者不是一回事（夹具根收口必须照常执行）。
    """
    for index, token in enumerate(argv[:-1]):
        if token == "-m" and argv[index + 1] == "codist.closure":
            return True
    return False


_DRAWING_MUTATORS = frozenset({"amend", "close", "reopen"})

#: 写命令白名单：``(模块, 子命令)`` → 这条命令会写账本或写工作树。
#:
#: 为什么写命令**一律**隔离：``_run_command`` 用真实退出码判证据，而写命令在真实
#: 仓库根上跑会把证据变成副作用——追加一条 ``prd.resigned`` / ``milestone.closed``、
#: 改写 ``drawings/REGISTRY.json``、往 ``reviews/`` / note inbox 落报告。判据必须只读
#: 真实仓库，写操作只能在整仓临时副本里发生；隔离与否不能再看 ``--root`` 是不是
#: 夹具，否则缺 ``--root`` 的命令（cwd 就是真实根）正好绕过保护
#: （``DRW-0016/T02/C-04``）。只读命令**不**进这张表：换根会改变它们读到的树。
_WRITE_COMMANDS: frozenset[tuple[str, str]] = frozenset({
    ("codist", "init"),
    ("codist.__main__", "init"),
    ("codist.prd", "confirm"),
    ("codist.prd", "register"),
    ("codist.arch", "register"),
    ("codist.arch", "rebuild"),
    ("codist.milestones", "confirm"),
    ("codist.closure", "confirm"),
    ("codist.sources", "init"),
    ("codist.ledger", "recover"),
    ("codist.drawing", "registry"),
    ("codist.review", "run"),
    ("codist.review", "request"),
    ("codist.review", "tick"),
    ("codist.review", "argue"),
    ("codist.review", "waive"),
    ("codist.flow", "dispatch"),
    ("codist.flow", "note"),
    ("codist.review_placeholder", "wake"),
})

#: 只有带这些开关才写盘的命令；不带开关是只读预览（``claims init`` 只在
#: ``--write`` 时保存 claims.json，见 ``claims.py:77``）。
_WRITE_ONLY_WITH_FLAGS: Mapping[tuple[str, str], frozenset[str]] = {
    ("codist.claims", "init"): frozenset({"--write"}),
}

#: 没有子命令、靠开关决定写不写的入口：``codist.plan`` 裸跑会写
#: ``docs/PROGRESS.md``，只有 ``--check`` / ``--stdout`` 是只读形态。
_WRITE_UNLESS_FLAGS: Mapping[str, frozenset[str]] = {
    "codist.plan": frozenset({"--check", "--stdout"}),
}

#: 上表中带这些开关时**不写盘**的只读形态；带开关时必须不隔离。
#: 只覆盖有显式 ``--check`` / ``--dry-run`` 的两个重建入口，别的写命令没有只读形态。
_READ_ONLY_FORMS: Mapping[tuple[str, str], frozenset[str]] = {
    ("codist.arch", "rebuild"): frozenset({"--dry-run"}),
    ("codist.drawing", "registry"): frozenset({"--check"}),
}


def _command_key(argv: Sequence[str]) -> tuple[str, str]:
    """归一化 ``(模块, 子命令)``。

    统一入口 ``{python} -m codist prd confirm …`` 会转发到 ``codist.prd``
    （``__main__.FORWARD``），与 ``{python} -m codist.prd confirm …`` 是同一个写命令；
    只看 ``argv[2:4]`` 会把前者误判成 ``("codist", "prd")`` 而漏隔离。``FORWARD``
    是转发表的单一权威，这里复用它，不另抄一张模块映射。

    子命令位置也不能假定是 ``argv[2]``/``argv[3]``：``codist.sources`` 与
    ``codist.milestones`` 把 ``--root`` 等选项放在**位置参数之前**，argparse 接受
    ``-m codist.sources --root . init``。这两个模块按“跳过选项及其取值”找第一个
    位置参数；其余模块的选项都挂在子解析器上，子命令必定是模块后的第一个 token。
    """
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


#: 位置参数之前可以出现、且**带取值**的长选项（argparse 的 ``--opt value`` 形态）。
#: 只有把选项放在位置参数之前的模块需要；用于在 ``_command_key`` 里跳过它们。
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
    """取 ``--root`` 的最后一个值（argparse 以最后一次为准）。

    同时接受 ``--root PATH``、``--root=PATH`` 与 argparse 的无歧义前缀
    （``--ro PATH``）；没有 ``--root``、或 ``--root`` 后面没有值时返回 ``None``。
    """
    return _option_value(argv, "--root")


def _resolve_root_argument(value: str, base: Path) -> Path:
    """把 ``--root`` 的值解析成真实路径；相对路径按 ``base``（子进程 cwd）解析。

    子进程的 cwd 是仓库根（``_run_command`` 用 ``run_root``），所以相对
    ``--root`` 也必须按 ``base`` 解析，不能按 closure 进程自己的 cwd。
    """
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = base / candidate
    return candidate.resolve()


def _under_fixtures(path: str, base: Path) -> bool:
    """``path`` 解析后是否严格落在 ``<base>/tests/fixtures`` 之下。

    判的是**真实路径**（``resolve()`` 会展开 ``..``、符号链接并规范盘符）；
    相对路径按 ``base``（仓库根，即子进程 cwd）解析，不是按评审进程的 cwd。
    再用 ``normcase`` 做大小写归一（Windows）。解析失败（非法字符、跨盘、
    权限）一律返回 ``False``：宁可少隔离，也不误把外部路径搬进临时副本。
    """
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
    """这条证据是不是在证明**本次收口自己的根**（同根自指）。

    自指的实质不是“命令里出现 ``codist.closure``”，而是“拿本次收口的根再跑一遍
    自己”：旧判据只看模块名，把 ``--root tests/fixtures/...`` 的夹具根收口也一起
    跳过，AC-73 的 CLI 面因此永远没有证据。收窄后的判准：

    - 缺 ``--root``：子进程 cwd（``base``）就是本次根 → 自指；
    - ``--root`` 解析后就是本次收口的根 → 自指；
    - 其他根（例如 ``tests/fixtures/**`` 的夹具根）**不是**自指，必须照常执行。

    ``--help`` 只走 argparse，不算证据复跑。解析失败（非法路径/跨盘/权限）按自指
    处理（fail-closed）：判不清是不是自己的根时，不递归复跑。
    """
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
    """这条证据命令会不会写账本/工作树；会就放到整仓临时副本里跑。

    判据按“命令会不会写”而不是“``--root`` 是不是夹具”：

    - :data:`_WRITE_COMMANDS` / :data:`_WRITE_ONLY_WITH_FLAGS` /
      :data:`_WRITE_UNLESS_FLAGS` 里的写命令一律隔离，不论有没有 ``--root``——缺
      ``--root`` 时 cwd 就是真实仓库根，正是 ``DRW-0016/T02/C-04``
      （``prd confirm --resign``）写脏真实账本的路径；
    - 统一入口 ``-m codist <子命令>`` 先按 ``__main__.FORWARD`` 归一化，再查同一张表；
    - 任何带 ``--write`` 的命令仍隔离（``plan --write`` / ``sources baseline --write`` 等）；
    - 无 ``--root`` 的 ``ledger rotate`` 仍隔离（PRE-M4 既有判据，保留不动）；
    - ``drawing amend|close|reopen`` 保留原有夹具根判据（本任务书要求“原有夹具判定
      保留”），fixture 之外的行为不变，既有用例因此不受影响；
    - 同根 ``closure`` 命令在 :func:`_run_command` 里更早被判成自指（``self_skipped``，
      不执行），永远走不到隔离，这里返回 ``False``，两个判据不重叠。

    另：``drawing check`` 缺省 ``--stage full`` 是隐藏的写入口（``_commit`` 写事件/制品/
    registry），但既有测试把 ``_needs_isolation(drawing check)`` 锁成 False；该形态由
    :func:`_needs_isolation_for_execution` 在执行入口补隔离，本函数保持兼容。

    ``root`` 是解析相对 ``--root`` 的基准；不传则用进程 cwd
    （CLI 从仓库根运行时两者相同）。
    """
    if len(argv) < 3 or argv[0] != sys.executable or argv[1] != "-m":
        return False
    if _flag_present(argv, "--help") or "-h" in argv:
        # argparse 在 --help 时直接退出，不写盘；不为一个帮助文本复制整仓。
        return False
    base = Path(root) if root is not None else Path.cwd()
    if _is_self_closure_run(argv, base):
        # 同根收口命令由 _run_command 先判自指跳过（不再执行一次收口本身）；
        # 它不会写盘，也不该再复制一份仓库。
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
    """``drawing check`` 是否处于写盘形态（缺省 / ``--stage full``）。

    ``drawing.py:990`` 在 ``stage == "full"`` 成功校验后 ``_commit``：写 ``drawing.validated``
    事件、制品与 registry。只有 ``--stage list`` 是确认前自检、不写盘。
    """
    module, subcommand = _command_key(argv)
    if module != "codist.drawing" or subcommand != "check":
        return False
    # argparse 以最后一次 --stage 为准，且接受唯一前缀（--sta full）；缺省是 full。
    return _option_value(argv, "--stage") != "list"


def _needs_isolation_for_execution(
    argv: Sequence[str], root: str | Path | None = None
) -> bool:
    """``_run_command`` 的实际隔离判据：在 ``_needs_isolation`` 之上补执行面写形态。

    ``drawing check`` 的 full 形态是既有谓词接口锁住的兼容边界：既有测试要求
    ``_needs_isolation(drawing check) == False``，硬规矩又不许改既有测试，所以
    在真正执行前追加这一条——单元谓词保持兼容，真实证据仍不会写脏工作树。
    """
    if _flag_present(argv, "--help") or "-h" in argv:
        return False
    return _needs_isolation(argv, root) or _drawing_check_writes(argv)


def _map_path_token(token: str, root: Path, run_root: Path) -> str:
    """把指向原仓库的绝对路径改到临时副本；其他 token 原样返回。

    只映射**绝对路径**：相对路径本来就跟着子进程 cwd（副本）走。这样
    ``--root <绝对路径>``、绝对图纸路径都不会在隔离时回头写真实工作树。
    """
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
    """隔离执行前把 argv 里的原仓库绝对路径映射到副本。

    ``--root=PATH`` 与 argparse 前缀写法（``--ro=PATH``）都要映射：只看
    ``--root=`` 会让 ``--ro=<绝对夹具根>`` 指回真实工作树。
    """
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
            ".git", "__pycache__", ".lock"))
        state["temporary"], state["root"] = temporary, destination
    return state["root"]


def _env(root: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str((root / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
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


def _stderr_code(raw: bytes) -> str | None:
    """REQ-75：stderr 首行的拒绝码（``E_*`` / ``W_*``，冒号前）；没有就是 ``None``。"""
    line = (raw.decode("utf-8", "replace").replace("\r\n", "\n").split("\n") or [""])[0].strip()
    code, separator, _detail = line.partition(":")
    code = code.strip()
    if separator and code.startswith(("E_", "W_")):
        return code
    return None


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
    if _is_self_closure_run(argv, root):
        # 证据里再跑**本次收口的根**不是“另一条证据”，而是把整份收口证据重跑一遍
        # （M1 的 186 条里还有整仓 unittest discover），等价于把收口变成递归。这里
        # 显式记“未执行”，并在 finding/证据里带 self_skipped 标记——它是**缺口**，
        # 不是通过（旧规则按名字跳过并记 actual_exit=0，等于把没跑伪装成跑过，
        # codex P1）。``--root`` 指向夹具根的命令不是自指，照常执行并按退出码判定。
        result = {"actual_exit": None, "isolated": False, "self_skipped": True,
                  "output_sha256": None, "actual_code": None, "content_sha256": None}
        if cache is not None and key is not None:
            cache[key] = result
        return result
    isolated = _needs_isolation_for_execution(argv, root)
    run_root = _isolated_root(root, state) if isolated else root
    if isolated:
        # 只切 cwd 不够：绝对 --root / 绝对图纸路径仍会指回真实工作树。
        argv = _remap_isolated_argv(argv, root, run_root)
    # 不用 PIPE：证据命令会再 spawn 子孙进程，子孙继承写端会让 communicate() 等不到 EOF。
    # 用临时文件接输出，父进程只等直接子进程退出。
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            done = subprocess.run(argv, cwd=str(run_root), env=_env(run_root),
                                  stdout=out, stderr=err,
                                  timeout=_evidence_timeout(argv), check=False)
            out.seek(0)
            err.seek(0)
            stdout_bytes, stderr_bytes = out.read(), err.read()
            stable, content = _output_shas(stdout_bytes, stderr_bytes, run_root)
            result = {"actual_exit": done.returncode, "isolated": isolated,
                      "output_sha256": stable, "content_sha256": content,
                      "actual_code": _stderr_code(stderr_bytes)}
        except subprocess.TimeoutExpired:
            out.seek(0)
            err.seek(0)
            stderr_bytes = err.read()
            stable, content = _output_shas(out.read(), stderr_bytes, run_root)
            result = {"actual_exit": None, "isolated": isolated, "timeout": True,
                      "output_sha256": stable, "content_sha256": content,
                      "actual_code": _stderr_code(stderr_bytes)}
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
    """REQ-116：先跑验收级 setup（每条一次、按声明顺序），全 0 才逐条跑 case。

    setup 的每条结果与每条 case 的结果都原样带回（``actual_exit`` 可为 ``None``：
    超时/空命令/自指未执行）；判据不在这里做，交给 :func:`closure_model.case_results`。
    case 命令**不走缓存**：一条 case 就是一次独立执行，不能被前面同命令的执行结果顶替。
    """
    setup_results: list[dict[str, Any]] = []
    blocked = False
    for cmd in ac.get("setup") or []:
        result = _run_command({"cmd": cmd}, root, state)
        setup_results.append({"cmd": cmd, "actual_exit": result.get("actual_exit"),
                              "actual_code": result.get("actual_code"),
                              "output_sha256": result.get("output_sha256")})
        if result.get("actual_exit") != 0:
            blocked = True
            break
    case_results: dict[str, dict[str, Any]] = {}
    if not blocked:
        for case in ac.get("cases") or []:
            case_id = case.get("id")
            if not isinstance(case_id, str):
                continue
            result = _run_command({"cmd": case.get("cmd")}, root, state)
            case_results[case_id] = {"actual_exit": result.get("actual_exit"),
                                     "actual_code": result.get("actual_code"),
                                     "output_sha256": result.get("output_sha256")}
    return {"setup": setup_results, "cases": case_results, "setup_failed": blocked}


def _run_evidence(inputs: Mapping[str, Any], root: Path) -> dict[str, dict[str, Any]]:
    results: dict[str, dict[str, Any]] = {"tasks": {}, "acs": {}}
    state: dict[str, Any] = {"temporary": None, "root": None}
    cache: dict[str, dict[str, Any]] = {}
    try:
        for task in inputs["tasks"]:
            for item in task["evidence"]:
                key = f"{task['drawing']}/{task['task']}/{item['id']}"
                results["tasks"][key] = _run_command(item, root, state, cache)
        for ac in inputs["acs"]:
            if ac["deferred"]:
                continue
            if ac["kind"] == "command":
                results["acs"][ac["ac_id"]] = _run_command(ac, root, state, cache)
            elif ac["kind"] == "cases":
                results["acs"][ac["ac_id"]] = _run_cases(ac, root, state)
            elif ac["kind"] == "file":
                results["acs"][ac["ac_id"]] = _run_file(ac, root)
    finally:
        if state.get("temporary") is not None:
            state["temporary"].cleanup()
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
    exit_ok = lambda a, e: isinstance(a, int) and not isinstance(a, bool) and isinstance(e, int) and not isinstance(e, bool) and a == e
    if kind == "command":
        return exit_ok(res.get("actual_exit"), v.get("expect_exit")) and (v.get("expect_code") is None or res.get("actual_code") == v.get("expect_code"))
    if kind == "file":
        return res.get("actual") is True
    if kind == "cases" and not res.get("setup_failed"):
        cmap, cases = (res.get("cases") if isinstance(res.get("cases"), Mapping) else {}), (v.get("cases") if isinstance(v.get("cases"), list) else [])
        return bool(cases) and all(isinstance(c, Mapping) and isinstance(cid := c.get("id"), str) and isinstance(cr := cmap.get(cid), Mapping) and not cr.get("self_skipped") and exit_ok(cr.get("actual_exit"), c.get("expect_exit")) and (c.get("expect_code") is None or cr.get("actual_code") == c.get("expect_code")) for c in cases)
    return False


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
) -> list[dict[str, Any]]:
    """M7B T4 / REQ-155：收口时要求 ``kind:align`` 的目标 AC 实跑通过且全部 ``retires[]`` 成立。"""
    gaps, base = [], Path(root).resolve()
    prd_acs = {a["ac_id"]: a for a in (prd.get("acceptance") or ()) if isinstance(a, Mapping) and isinstance(a.get("ac_id"), str)}
    unreach = {i["ac_id"] for i in prd_consistency.unreachable_acs(prd, base)} if (strict and (base / "src").is_dir()) else set()
    state: dict[str, Any] = {"temporary": None, "root": None}
    prev_cache: dict[tuple[Any, Any], Any] = {}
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
                        v = node.get("verify") if isinstance(node.get("verify"), Mapping) else {}
                        vk = v.get("kind")
                        res = _run_command(v, base, state) if vk == "command" else (_run_cases(v, base, state) if vk == "cases" else (_run_file(v, base) if vk == "file" else None))
                    if not _ac_passed(node, res, root=base, milestone=milestone, today=today):
                        gaps.append({"level": "L1", "gap": True, "code": "E_ALIGNMENT_REQUIRED", "subject": f"{subj}/{ac_id}", "detail": f"align 目标验收 {ac_id} 实跑未通过"})
    finally:
        if state.get("temporary") is not None:
            state["temporary"].cleanup()
    return gaps


def _collect(
    root: Path, milestone: str, *, today: date, strict: bool = True, now: str | None = None,
) -> dict[str, Any]:
    plan = _load_plan(root)
    prd = _load_prd(root)
    blocks = _load_blocks(root)
    previous = _load_projection(root, milestone)
    deferred = _deferred(previous)
    req_ids = _scope(plan, milestone)
    ac_ids = closure_model.milestone_acs(prd, req_ids)[1]
    events = _events(root)
    # REQ-64 严格门：收口默认开；只对本次里程碑的 AC 判定，别的里程碑不算缺口。
    # 最小夹具根没有 src/ 时不判可达性（与出图侧同口径）；有 src/ 就判，
    # 缺 src/codist 反而应当报"模块解析不到"，不能拿目录不存在当豁免。
    has_source = (root / "src").is_dir()
    unreachable = prd_consistency.unreachable_acs(prd, root) if strict and has_source else []
    unscoped = set(ac_ids)
    unreachable = [item for item in unreachable if item.get("ac_id") in unscoped]
    l0 = closure_model.l0_closure(
        {"milestone": milestone, "requirement_milestone": plan["requirement_milestone"]},
        prd, blocks, deferred)
    inputs = _l1_inputs(root, milestone, prd, blocks, deferred, req_ids, today=today)
    results = _run_evidence(inputs, root)
    findings = l0 + closure_model.unreachable_ac_gaps(unreachable) + \
        closure_model.l1_closure(inputs, results)
    findings.extend(teaching.closure_gaps(root, milestone, now=now))
    findings.extend(check_debt_tables(root, milestone, events=events, today=today))
    findings.extend(check_align_retires(
        root, milestone, prd, blocks, results["acs"], events=events, strict=strict,
        deferred_acs=closure_model.deferred_index(deferred, "ac_deferred", "ac_id"), today=today,
    ))
    findings.sort(key=lambda item: (str(item.get("level")), 0 if item.get("gap") else 1,
                                    str(item.get("subject")), str(item.get("detail"))))
    self_skipped = sorted(
        [key for key, value in results["tasks"].items()
         if isinstance(value, Mapping) and value.get("self_skipped")]
        + [key for key, value in results["acs"].items()
           if isinstance(value, Mapping) and value.get("self_skipped")]
    )
    entries = closure_model.evidence_entries(inputs, results, deferred, findings)
    return {
        "milestone": milestone, "findings": findings,
        "gaps": [item for item in findings if item.get("gap")],
        "entries": entries, "digest": closure_model.evidence_digest(entries),
        "content_digest": closure_model.content_digest(entries),
        "event": _closed_event(events, milestone), "previous": previous,
        "deferred": deferred,
        "red_control_flipped": [f for f in findings if f.get("red_control_flipped")],
        "self_skipped": self_skipped,
        "counts": {"reqs": len(req_ids), "acs": len(ac_ids),
                   "task_evidence": sum(len(t["evidence"]) for t in inputs["tasks"]),
                   "ac_evidence": len(ac_ids),
                   "case_evidence": sum(len(ac.get("cases") or []) for ac in inputs["acs"] if not ac.get("deferred") and ac.get("kind") == "cases"),
                   "setup_evidence": sum(len(ac.get("setup") or []) for ac in inputs["acs"] if not ac.get("deferred") and ac.get("kind") == "cases"),
                   "command_substitutions": sum(1 for e in events if isinstance(e, Mapping) and e.get("type") == "note.recorded" and isinstance(e.get("payload"), Mapping) and e["payload"].get("kind") == "command_substitution" and isinstance(e.get("object"), Mapping) and e["object"].get("kind") == "ac" and e["object"].get("id") in ac_ids)},
    }


def _public(data: Mapping[str, Any], command: str, *, appended: bool = False,
            idempotent: bool = False) -> dict[str, Any]:
    event = data.get("event")
    stored = ((event or {}).get("payload") or {}).get("evidence_digest")
    return {
        "milestone": data["milestone"], "command": command, "ok": not data["gaps"],
        "gaps": data["gaps"], "findings": data["findings"], "digest": data["digest"],
        "content_digest": data.get("content_digest"),
        "closed": event is not None,
        "event_digest_matches": stored == data["digest"] if event else None,
        "event": None if event is None else {
            "seq": event.get("seq"), "at": event.get("at"), "evidence_digest": stored},
        "deferred": {
            "reqs": sorted(closure_model.deferred_index(
                data["deferred"], "deferred", "req_refs")),
            "acs": sorted(closure_model.deferred_index(
                data["deferred"], "ac_deferred", "ac_id"))},
        "counts": data["counts"], "red_control_flipped": data["red_control_flipped"],
        "self_skipped": list(data.get("self_skipped") or []),
        # REQ-116：收据本体——逐条命令/证据（cases 的 setup 与每条 case 都在里面）。
        "evidence": list(data.get("entries") or []),
        "appended": appended, "idempotent": idempotent,
    }


def _print_text(data: Mapping[str, Any], command: str, *, appended: bool = False,
                idempotent: bool = False) -> None:
    del idempotent
    counts = data["counts"]
    print(f"{data['milestone']} 判据：L0 {counts['reqs']} REQ / {counts['acs']} AC；"
          f"L1 {counts['task_evidence']} 任务证据 / {counts['ac_evidence']} AC 证据")
    gaps = data["gaps"]
    if gaps:
        print(f"缺口 {len(gaps)}：")
        for gap in gaps:
            code = gap.get("code") or "E_MILESTONE_NOT_READY"
            print(f"- {code} [{gap['level']}] {gap['subject']}: {gap['detail']}")
        for code in sorted({gap.get("code") or "E_MILESTONE_NOT_READY" for gap in gaps}):
            registered = DRAWING_CODES.get(code)
            if registered is not None:
                print(f"fix({code}): {registered.fix}")
    else:
        print("缺口 0")
    skipped = list(data.get("self_skipped") or [])
    if skipped:
        print(f"自指跳过 {len(skipped)} 条（未执行，不算已验证）：")
        for subject in skipped:
            print(f"- {subject}: closure 不能把自己的收口当证据复跑")
    cases = [entry for entry in data.get("evidence") or []
             if isinstance(entry, Mapping) and entry.get("kind") in ("setup", "case")]
    if cases:
        print(f"逐条执行（setup {sum(1 for entry in cases if entry.get('kind') == 'setup')} 条 / "
              f"case {sum(1 for entry in cases if entry.get('kind') == 'case')} 条）：")
        for entry in cases:
            verdict = "通过" if entry.get("ok") else "未通过"
            if not entry.get("executed") and entry.get("kind") == "case":
                verdict = "未执行"
            print(f"- {entry.get('id')}: 实际 {entry.get('actual_exit')} "
                  f"期望 {entry.get('expect_exit')} → {verdict}")
    for flip in data["red_control_flipped"]:
        print(f"红转绿控制（不算缺口）：{flip['subject']} expect={flip['expect']} "
              f"actual={flip['actual']} pair={flip['pair_id']}")
    event = data.get("event")
    print(f"内容摘要：{data.get('content_digest')}")
    if command == "check":
        print("已收口" if event else "未收口（判据与事件无关）")
        if event:
            stored = (event.get("payload") or {}).get("evidence_digest")
            print(f"  seq {event.get('seq')} at {event.get('at')} digest {stored}")
            if stored != data["digest"]:
                print(f"  注意：本轮证据摘要 {data['digest']} 与历史事件不一致（事件是历史事实，"
                      f"不改写；见 --json 的 event_digest_matches）")
    elif not gaps:
        if appended:
            print("已写入 milestone.closed")
        elif event:
            print("已收口（未追加事件）")
            stored = (event.get("payload") or {}).get("evidence_digest")
            if stored != data["digest"]:
                print("  注意：本次证据摘要与历史事件不一致；事件是权威，见 --json 的 "
                      "event_digest_matches")
        else:
            print("未追加事件")


def run_cases(
    ac: Mapping[str, Any], root: str | Path, state: dict[str, Any] | None = None,
    *, now: str | None = None,
) -> dict[str, Any]:
    """公开的「跑一条 AC 的 setup + cases」入口（T12 的第三个消费面）。

    **先判门、后跑证据**：任何一条证据命令执行之前，先用
    :func:`codist.review_checks.gates` 的收口门判一次；P0/P1/P2 未清（或存量债、
    拆分建议未裁决）时返回 ``refused``（``setup_failed=True``、``cases={}``），
    ``_run_command`` 一次都不会被调用。

    签名：``run_cases(ac, root, state=None)``；``ac`` 是 AC 的机器块
    （``{"setup": [...], "cases": [{"id","cmd"}...]}``），``state`` 是
    :func:`_run_cases` 使用的临时根状态（缺省新建）。返回值与 :func:`_run_cases`
    同形，另加 ``refused`` 列表（空表示放行）。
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


def _review_debt_gate(root: Path, *, now: str | None = None) -> int | None:
    """REQ-57 / AC-73 + REQ-131：收口门未过时，收口在跑证据前就被拒。

    判据只有 :func:`codist.review_checks.gates` 一处（其收口面直接消费
    :func:`codist.review_debt.closure_gate`）；这里只负责把 findings 打到 stderr
    （首行是拒绝码）并给出退出码 2。**先判门、后跑证据**：未过门时一条证据命令
    都不会执行（``tests/test_review_closure.py`` 的接缝用例用假执行器证明这一点），
    避免用“跑完了但拒收”掩盖债务。
    """
    from . import review_checks

    findings = review_checks.gates(root, now=now)["closure"]["findings"]
    if not findings:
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
    if not isinstance(now, str):
        raise ValueError("closure 的 now 必须是带时区的 ISO-8601 字符串")
    today = arch_impact.verdict_day(now, None)
    root = Path(root).resolve()
    blocked = _review_debt_gate(root, now=now)
    if blocked is not None:
        return blocked
    data = (
        _collect(root, milestone, today=today, now=now)
        if milestone >= "M7" else _collect(root, milestone, today=today)
    )
    # REQ-98 的「里程碑收口」阻塞点与 confirm 同源：check 也必须在报告里看到
    # 影响面 hold；hold 只作为缺口出现，不进入证据摘要（check 与 confirm 的
    # evidence_digest 仍按同一条口径计算）。
    hold = _impact_hold_findings(root, milestone, now=now)
    if hold:
        rows = _hold_gap_rows(hold)
        data["findings"] = list(data["findings"]) + rows
        data["gaps"] = list(data["gaps"]) + rows
    if as_json:
        print(json.dumps(_public(data, "check"), ensure_ascii=False, indent=2, sort_keys=True))
    else:
        _print_text(data, "check")
    return 0 if not data["gaps"] else 2


def _write_projection(root: Path, milestone: str, event: Mapping[str, Any], digest: str,
                      entries: Sequence[Mapping[str, Any]], previous: Mapping[str, Any],
                      content_digest: str | None = None) -> None:
    document: dict[str, Any] = {
        "schema": CLOSURE_SCHEMA, "milestone": milestone, "status": "closed",
        "at": event.get("at"), "by": "codist.closure", "evidence_digest": digest,
        "content_digest": content_digest,
        "ledger_seq": event.get("seq"), "not_an_event": False, "note": PROJECTION_NOTE,
    }
    if "basis" in previous:
        document["basis"] = previous["basis"]
    document["evidence"] = list(entries)
    if isinstance(previous.get("evidence"), Mapping):
        document["document_evidence"] = previous["evidence"]
    document["ac_deferred"] = previous.get("ac_deferred") or []
    document["deferred"] = previous.get("deferred") or []
    for key in ("manual", "exceptions", "review"):
        if key in previous:
            document[key] = previous[key]
    path = _projection_path(root, milestone)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(
        (json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode())
    os.replace(temporary, path)


def _report(data: Mapping[str, Any], command: str, as_json: bool, *,
            appended: bool = False, idempotent: bool = False) -> None:
    if as_json:
        print(json.dumps(_public(data, command, appended=appended, idempotent=idempotent),
                         ensure_ascii=False, indent=2, sort_keys=True))
    else:
        _print_text(data, command, appended=appended, idempotent=idempotent)


def _impact_hold_findings(
    root: Path, milestone: str, now: str | None = None
) -> list[dict[str, str]]:
    """REQ-98 的「里程碑收口」阻塞点：影响面 hold 挡住就不收口。

    只在生效点（账本里第一条 ``@3`` 的 ``arch.registered``）之后判；**账本读不了直接拒**
    （把"读不到"当成"没生效"会让损坏账本一路放行）。``now`` 是判定入口注入的时钟
    （CLI 缺省取系统时钟）；``None`` 时通道④的授权按不可用处理（fail-closed）。
    """
    try:
        # 只验 seq 的读取面会让篡改过的 arch.registered 把"生效点"抹掉：用验证过的读取面。
        events = ledger_store.Ledger(root).verified_events()
    except (ledger_store.LedgerError, OSError) as exc:
        code = getattr(exc, "code", "E_LEDGER_BUSY")
        detail = getattr(exc, "detail", str(exc))
        return [{"code": code, "severity": "block", "path": "/ledger",
                 "message": f"账本不可读（{detail}）：影响面无法判定，拒绝收口"}]
    return arch_impact.check_hold(
        root, "milestone_close", events=events, milestone=milestone, now=now
    )


def _hold_gap_rows(findings: Sequence[Mapping[str, str]]) -> list[dict[str, Any]]:
    """把影响面 findings 投影成收口缺口行（只影响展示与退出码，不进证据摘要）。"""
    return [
        {"level": "L0", "gap": True, "code": item.get("code") or "E_IMPACT_HOLD",
         "subject": "impact", "detail": item.get("message") or ""}
        for item in findings
    ]


def confirm(milestone: str, root: Path, as_json: bool = False, *, now: str) -> int:
    """收口：证据不变时幂等；证据变了就**追加**一条新 ``milestone.closed``。

    ``milestone.closed`` 是 append-only 历史：同一里程碑可以有多条，``check`` 只拿
    **最新**一条的 ``evidence_digest`` 判 ``event_digest_matches``，旧事件原样保留。
    这样重收口（图升版/证据变化后）不必删旧事件，也不会把历史改写成“当前”。
    """
    if not isinstance(now, str):
        raise ValueError("closure 的 now 必须是带时区的 ISO-8601 字符串")
    today = arch_impact.verdict_day(now, None)
    root = Path(root).resolve()
    blocked = _review_debt_gate(root, now=now)
    if blocked is not None:
        return blocked
    hold = _impact_hold_findings(root, milestone, now=now)
    if hold:
        for item in hold:
            print(f"{item['code']} {item['path']}: {item['message']}", file=sys.stderr)
        return 2
    data = (
        _collect(root, milestone, today=today, now=now)
        if milestone >= "M7" else _collect(root, milestone, today=today)
    )
    digest, event = data["digest"], data["event"]
    if data["gaps"]:
        _report(data, "confirm", as_json)
        return 2
    if event is not None and ((event.get("payload") or {}).get("evidence_digest") == digest):
        # 同一证据重复 confirm：事件是历史事实，不追加、不改写。
        _report(data, "confirm", as_json, idempotent=True)
        return 0
    appended = False
    ledger = ledger_store.Ledger(root)
    try:
        with ledger.locked():
            existing = _closed_event(ledger.events(), milestone)
            if existing is not None and (
                (existing.get("payload") or {}).get("evidence_digest") == digest
            ):
                event = existing
            else:
                event = ledger.append(
                    "milestone.closed", ACTOR, {"kind": "milestone", "id": milestone},
                    {"milestone_id": milestone, "evidence_digest": digest}, locked=True)
                appended = True
    except ledger_core.LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        _print_fix(exc.code)
        return 2
    if not appended:
        # 竞争窗口：进入前没看到事件，锁内发现另一个写者已用同一证据收口。
        # 与前面的幂等分支同一口径：退 0，不写、不改历史。
        data["event"] = event
        _report(data, "confirm", as_json, idempotent=True)
        return 0
    data["event"] = event
    _write_projection(root, milestone, event, digest, data["entries"], data["previous"],
                      data.get("content_digest"))
    _report(data, "confirm", as_json, appended=True)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(prog="python -m codist.closure")
    subcommands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "confirm"):
        command = subcommands.add_parser(name)
        command.add_argument("--milestone", required=True)
        command.add_argument("--root", default=".")
        command.add_argument(
            "--now", default=None, type=arch_impact.clock_arg,
            help="判定时钟（带时区 ISO-8601），缺省取系统时钟，日期口径为本地日历日",
        )
        command.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"E_USAGE: {exc}", file=sys.stderr)
        print("fix: 用 --milestone M1 --root . 形式调用；只接受 --milestone/--root/--json",
              file=sys.stderr)
        return 3
    if os.environ.get("CODIST_CLOSURE_NESTED") == "1":
        print("closure nested guard：证据复跑不递归收口")
        return 0
    # 时钟只在判定入口取一次；domain 不读系统时钟。非法 --now 已在 argparse 里退 3。
    now = arch_impact.now_iso(args.now or clock.utc_now())
    try:
        if args.command == "check":
            return check(args.milestone, Path(args.root), args.json, now=now)
        return confirm(args.milestone, Path(args.root), args.json, now=now)
    except InputError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        _print_fix(exc.code, exc.detail)
        return 3
    except ledger_core.LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        _print_fix(exc.code)
        return 3


def _print_fix(code: str, detail: str = "") -> None:
    """拒绝必须带码与 fix：图纸码、账本码各查既有表；plan/PRD 的输入面用对症文案。"""
    if code == "E_BLOCK_MISSING" and "plan.milestones.json" in detail:
        print(f"fix: 确认 {PLAN_PATH} 存在，并由 codist.milestones confirm 生成", file=sys.stderr)
        return
    if code == "E_BLOCK_MISSING" and "prd/" in detail:
        print("fix: 确认 prd/ 下有已注册的 codist-prd 机器块", file=sys.stderr)
        return
    if code in {"E_BLOCK_NOT_JSON", "E_TYPE_MISMATCH"} and "plan.milestones.json" in detail:
        print(f"fix: 按 plan.milestones.json 的已确认形状修正，再重跑", file=sys.stderr)
        return
    registered = DRAWING_CODES.get(code)
    if registered is not None:
        print(f"fix: {registered.fix}", file=sys.stderr)
        return
    ledger_fix = ledger_codes.LEDGER_CODES.get(code)
    if ledger_fix is not None:
        print(f"fix: {'另一个写者正持有账本锁；等它释放后重试（closure 退 2，可重试）' if code == 'E_LEDGER_BUSY' else ledger_fix['fix']}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())

