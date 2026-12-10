"""图纸语义检查入口：图、追溯、架构、接线、步骤一次跑全。

实现按变更理由分三个模块：

- ``drawing_graph``：依赖图、入口可达、集成任务、PRD 追溯与 scope 覆盖；
- ``drawing_arch``：层 / 模块 / 上限 / 触发器声明 / authority / 接线；
- ``drawing_task``：任务交付物、可判定断言与语义禁区；
- ``drawing_selfproof``：``@3`` 的交付物追溯与自证一致性；
- ``drawing_artifact``：``@3`` 的产物闭包（L1.5，谁生产/谁消费/顺序）；
- 本模块：步骤、done_when、命令可移植性、forbidden，并负责汇总。

契约见 ``reqdiscuss/codist/DRAWING.draft.md`` §7.4 与 §8。
"""

from __future__ import annotations

import ast, json, os, re
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterable, Mapping, Sequence

from . import arch_schema, arch_snapshot, gate_pairing
from .arch_impact import verdict_day
from .canonical import sha256_hex
from .codes import is_known
from .drawing_arch import DECL_TRIGGERS, check_architecture, check_wiring
from .drawing_arch_pin import check_arch_pin, check_impact_gate
from .drawing_artifact import check_artifacts
from .drawing_graph import check_cross_dependency, check_graph, check_skipped_dependency, check_traces
from .drawing_parse import parse_document
from .drawing_selfproof import check_deliverable_trace, check_entrypoint_relabels, check_references, check_selfproof, command_key
from .drawing_schema import (
    INFRASTRUCTURE_KEYS,
    add,
    arch_of,
    has_deliverable_index,
    is_dict,
    is_int,
    is_list,
    is_str,
    items,
    nonempty,
    run_ok,
    tasks_of,
    drawing_hash,
)
from .drawing_codes import DRAWING_CODES
from .drawing_registry import prior_revision
from .drawing_task import check_task_contracts
from .declarations import _ac_index, _case_ids, _claimed_acs, _verify_kind, schema_version, task_versions
from .ownership import handover_entries, modules_of, registered_ids
from .plan_model import SkipStateError, fold_skips

__all__ = [
    "check_ac_case_coverage",
    "check_all",
    "check_architecture",
    "check_artifacts",
    "check_created_coverage",
    "check_deliverable_index",
    "check_graph",
    "check_references",
    "check_steps",
    "check_task_contracts",
    "check_tech_subset",
    "check_traces",
    "check_triggers",
    "check_wiring",
    "check_wiring_negative_codes",
    "check_wiring_reachable",
    "run_checks",
]


def _repo_fold_case(root: str | Path | None) -> bool:
    if root is None: return os.name == "nt"
    try:
        base = Path(root).resolve()
        cands = [p for p in base.iterdir() if any(c.isascii() and c.isalpha() for c in p.name)] if base.is_dir() else []
        target = cands[0] if cands else base
        alt = target.parent / target.name.swapcase()
        return alt.name != target.name and alt.exists() and os.path.samefile(target, alt)
    except OSError: return os.name == "nt"


def run_checks(
    block: dict[str, Any],
    prd_block: Any,
    findings: list[dict[str, str]],
    *,
    known_codes: frozenset[str],
    prd_versions: set[int] | None = None,
    referenced_drawings: Mapping[str, dict] | None = None,
    registry_entries: Iterable[dict] | None = None,
    registered_entrypoints: Iterable[Mapping[str, object]] | None = None,
    milestone_after: Mapping[str, Sequence[str]] | None = None,
    ledger_events: Iterable[dict[str, Any]] | None = None,
    cross_drawings: Mapping[str, Mapping[str, Any]] | None = None,
    as_if_version: int | None = None,
    resolve_target: Callable[[str], Any] | None = None,
    root: str | Path = ".",
    advisories: list[str] | None = None,
    now: str | None = None,
    today: date | None = None,
    parent_snapshot: Mapping[str, Any] | None = None,
    require_review_record: bool = False,
    receipt=None,
    run_debt_day: date | None = None, run_debt_data: Any = None,
) -> None:
    """按“图 → 追溯 → 架构 → 接线 → 步骤”顺序执行全部语义检查。

    ``@3`` 起再跑严判层（REQ-62 交付物追溯、REQ-69 自证一致性）；``@2`` 及更早
    只读兼容（C-1）。``@4`` 再加引用校验（``referenced_drawings`` 是被引用图的
    可读产物；``registry_entries=None`` 供测试跳过“已注册”核对）。
    ``as_if_version`` 只改版本门；``ledger_events=None`` 表示无 REQ-74 已校验事件。

    ``@7`` 起再加六条静态规则（REQ-117…123）：步骤红绿意图、交付物生产索引、
    创建覆盖、技术选型子集、接线可达、触发器闭集。六条都只在 ``@7`` 生效，
    ``@1``–``@6`` 只读兼容、不回溯判已注册图。M6 再叠加三条 @7 增量：
    red 必须是真测试（``E_STEP_RED_NOT_TEST``）、wiring 负例必须绑错误码
    （``E_WIRING_NO_NEGATIVE_CODE`` / ``E_WIRING_NEGATIVE_CODE_UNKNOWN`` /
    ``W_WIRING_NEGATIVE_REUSED``）、每条 AC 的每个 case 必须被本任务某步点名
    （``E_AC_CASE_UNPROVEN`` / ``E_STEP_CASE_UNKNOWN``）。
    """
    today = run_debt_day if run_debt_day is not None else verdict_day(now, today)
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if parent_snapshot is None and any("legacy_schema" in task for task in tasks_of(block)):
        rev = block.get("revision")
        if is_str(block.get("drawing_id")) and is_int(rev) and rev >= 2:
            ev = list(ledger_events) if ledger_events is not None else None
            parent_snapshot = prior_revision(root, block["drawing_id"], rev - 1, events=ev)
    t_versions = task_versions(block, parent_snapshot, version=version, findings=findings)
    check_graph(block, findings)
    # REQ-36 / AC-53：跨图依赖的目标图/任务存在性与全局环；REQ-40 / AC-56：skipped 依赖。
    check_cross_dependency(block, findings, cross_drawings)
    check_skip_state(block, findings, ledger_events, cross_drawings)
    check_traces(block, prd_block, findings)
    check_architecture(block, findings)
    check_wiring(block, findings)
    check_steps(block, findings, version=version, task_versions=t_versions)
    # REQ-117…123 的六条静态规则：只在 codist/drawing@7 生效；@1–@6 只读兼容，
    # 不回溯判已注册图（探针：15 张图 418 步里 0 步带 do/intent/expect）。
    check_deliverable_index(block, findings, version=version, root=root, task_versions=t_versions)
    check_created_coverage(block, findings, version=version, root=root, task_versions=t_versions)
    check_tech_subset(block, findings, version=version, root=root)
    check_wiring_reachable(block, findings, version=version)
    check_triggers(block, findings, version=version, task_versions=t_versions)
    check_wiring_negative_codes(block, findings, known_codes=known_codes, version=version)
    check_ac_case_coverage(block, prd_block, findings, version=version, task_versions=t_versions)
    gate_pairing.check_authoring_negatives(
        block, findings, version=version, task_versions=t_versions,
        ledger_events=ledger_events, registry_entries=registry_entries, fold_case=_repo_fold_case(root))
    check_task_contracts(
        block,
        findings,
        as_if_version=as_if_version,
        root=root,
        advisories=advisories,
        today=today, debt=run_debt_data,
    )
    check_arch_pin(
        block, findings, root=root, events=ledger_events, as_if_version=version
    )
    # REQ-98 / REQ-100：影响面 hold、评审占位、复验债务（只在生效点之后判）。
    check_impact_gate(
        block, findings, root=root, events=ledger_events, as_if_version=version,
        now=now, require_review_record=require_review_record, receipt=receipt,
    )
    if version is not None and version >= 3:
        trace_findings: list[dict[str, str]] = []
        check_deliverable_trace(block, prd_block, trace_findings, resolve_target=resolve_target)
        if version >= 7:
            legacy_below7 = tuple(f"/tasks/{i}/" for i, tv in enumerate(t_versions) if tv is not None and tv < 7)
            findings.extend(
                item for item in trace_findings
                if not legacy_below7 or not item.get("path", "").startswith(legacy_below7)
            )
        else:
            # 顶层 @3–@6 图本身仍按当时的追溯门判，不能借“历史任务豁免”把整图放行。
            findings.extend(trace_findings)
        check_selfproof(
            block, prd_block, findings,
            prd_versions=prd_versions,
            referenced=referenced_drawings,
            registry_entries=registry_entries,
            as_if_version=as_if_version,
        )
        check_references(
            block,
            findings,
            referenced=referenced_drawings,
            registry_entries=registry_entries,
            milestone_after=milestone_after,
            as_if_version=as_if_version,
        )
        check_entrypoint_relabels(
            block,
            findings,
            registered_entrypoints=registered_entrypoints,
            as_if_version=as_if_version,
        )
        check_artifacts(block, findings)
    # REQ-74：重开后的写权边界与普通注册不是同一套门，事件为 ``None`` 时整段不判。
    check_reopen(block, findings, ledger_events, root)


check_all = run_checks


def check_skip_state(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    events: Iterable[dict[str, Any]] | None = None,
    cross_drawings: Mapping[str, Mapping[str, Any]] | None = None,
) -> None:
    """REQ-40：``task.skipped`` / ``task.resumed`` 的 fold 与 skipped 依赖。

    ``events`` 为 ``None`` 时没有可核验事实，整段不判；事件 fold 不了（复活
    superseded、缺 ``superseded_by`` 或授权字段）就是把 skip 语义写坏了，报
    ``E_DEPEND_SKIPPED`` 并停在结构化的拒绝上，不让坏序列静默过关。
    """
    if events is None:
        return
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    try:
        skips = fold_skips(list(events), drawing_id)
    except SkipStateError as exc:
        add(
            findings,
            "E_DEPEND_SKIPPED",
            "/ledger",
            f"skip/resume 事件无法 fold：{exc}",
        )
        return
    check_skipped_dependency(block, findings, skips, cross_drawings)


def check_steps(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    version: int | None = None,
    task_versions: Sequence[int | None] | None = None,
) -> None:
    """步骤、done_when、命令可移植性与 forbidden 形状。

    ``@7`` 起每一步还要有 ``do`` / ``intent(red|green)`` / ``expect``（REQ-117）；
    ``@6`` 及以下不判这三键的完整性，既有 red 步骤的 ``intent`` / ``expect`` 照旧。
    """
    resolved = version if version is not None else schema_version(block.get("schema"))
    for position, task in enumerate(tasks_of(block)):
        task_ver = task_versions[position] if task_versions is not None else resolved
        steps = items(task.get("steps"))
        if not steps:
            add(
                findings,
                "E_STEP_NO_RUN",
                f"/tasks/{position}/steps",
                "任务至少要有 1 个可执行步骤",
            )
        numbers = [step.get("n") for step in steps if is_int(step.get("n"))]
        if sorted(numbers) != list(range(1, len(steps) + 1)):
            add(
                findings,
                "E_STEP_NON_CONTIGUOUS",
                f"/tasks/{position}/steps",
                f"steps.n 必须是 1..{len(steps)} 连续",
            )
        run_ids: set[str] = set()
        for offset, step in enumerate(steps):
            if task_ver is not None and task_ver >= 7:
                _check_step_intent(block, step, position, offset, findings)
            run = step.get("run")
            if not run_ok(run):
                add(
                    findings,
                    "E_STEP_NO_RUN",
                    f"/tasks/{position}/steps/{offset}/run",
                    "每步必须有 run{id,cmd,expect_exit}",
                )
                continue
            run_ids.add(run["id"])
            _check_portable(run.get("cmd"), f"/tasks/{position}/steps/{offset}/run/cmd", findings)
            _check_red_step(step, run, position, offset, findings)
            if task_ver is not None and task_ver >= 7:
                _check_red_is_test(step, run, position, offset, findings)
        _check_done_when(task.get("done_when"), run_ids, position, findings)
    _check_commands(block, findings)
    _check_forbidden(block.get("forbidden"), findings)


def _real_edges(block: dict[str, Any]) -> list[str]:
    """本图唯一权威的调用边闭集（REQ-117 / REQ-119 / REQ-122 共用，R4）。

    只有三类节点算“真实边”：``architecture.entrypoints[].id``（短名与
    ``entrypoint:<id>`` 两种写法）、``architecture.wiring[].from/to``。文本里
    长着模块样的单词（``codist.demo``）、``run.cmd`` 注释里的名字都不在里面。
    """
    architecture = arch_of(block)
    edges: set[str] = set()
    for entrypoint in items(architecture.get("entrypoints")):
        entrypoint_id = entrypoint.get("id")
        if nonempty(entrypoint_id):
            edges.add(entrypoint_id)
            edges.add(f"entrypoint:{entrypoint_id}")
    for edge in items(architecture.get("wiring")):
        for side in ("from", "to"):
            node = edge.get(side)
            if nonempty(node):
                edges.add(node)
    return sorted(edges)


def _command_code(command: str) -> str:
    """去掉 shell 注释后的命令：``'#'`` 之后的文字不执行，不能算“调用了边”。"""
    text = command
    for marker in (" # ", "\t#", " #"):
        index = text.find(marker)
        if index != -1:
            text = text[:index]
    if text.startswith("#"):
        return ""
    return text.strip()


def _mentions(text: str, needle: str) -> bool:
    """``needle`` 是否作为一个独立节点名出现在 ``text`` 里。

    节点名带 ``#``（``module#symbol``）或 ``:``（``entrypoint:EP-01``）时按整串
    字面匹配，其余按词边界（不把 ``EP-01x`` 当成 ``EP-01``）。
    """
    if "#" in needle or ":" in needle:
        return needle in text
    return re.search(
        r"(?<![A-Za-z0-9_-])" + re.escape(needle) + r"(?![A-Za-z0-9_-])", text
    ) is not None


#: REQ-117：不能当作“这一步做什么”的闭集占位词。
DO_PLACEHOLDERS = frozenset(
    {"nothing", "todo", "tbd", "n/a", "na", "none", "-", "—", "...", "待定", "无"}
)
#: REQ-117：不能当作可观察结果的空话。
EXPECT_EMPTY_PHRASES = frozenset(
    {
        "maybe",
        "ok",
        "okay",
        "works",
        "pass",
        "works fine",
        "应该可以",
        "通过",
        "没问题",
        "正常",
    }
)
_RUN_ID_RE = re.compile(r"\bC-\d{2}\b")
_CODE_RE = re.compile(r"\b[EW]_[A-Z0-9_]+\b")
_SYMBOL_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_.]*#[A-Za-z_][A-Za-z0-9_.]*\b")
_EXIT_RE = re.compile(r"(退出|exit|expect_exit|返回|return)\s*[:：]?\s*-?\d+", re.I)
#: 反引号内片段算“可观察 token”的最小形态（REQ-117）：路径分隔符、已知扩展名、
#: 测试/源码/本仓前缀、退出/断言/比较/模板词、比较符或数字。``ok``/``maybe`` 不命中。
_OBSERVABLE_SPAN_RE = re.compile(
    r"(?:/|\.(?:py|md|json|toml)\b|(?:tests|src|codist)\.|\bexit\b|\bassert\b|==|"
    r"\{python\}|[<>=]|\d)",
    re.I,
)


def _observable_span(value: str) -> bool:
    """反引号里的内容是否可定位：必须命中路径/扩展名/前缀/断言/比较/数字之一。"""
    text = value.strip()
    return bool(text) and _OBSERVABLE_SPAN_RE.search(text) is not None


def _observable_expect(block: dict[str, Any], expect: str) -> bool:
    """REQ-117：green 的 expect 必须落到可定位的产物/断言/路径/退出码 token。

    只认六类可定位 token：本图真实调用边（入口/ wiring 节点）、``src/``/``tests/``
    路径、``tests.*`` 模块、``C-xx`` 运行 id、错误码、``module#symbol``、退出码，
    以及**命中可观察形态**的反引号片段（:func:`_observable_span`）。``maybe``、
    ``通过`` 这类空话，以及 ``ok`` 这种包了反引号的单词，都落到拒绝分支。
    """
    text = expect.strip()
    bare = text.strip("`").strip()
    if bare.lower() in EXPECT_EMPTY_PHRASES or bare in EXPECT_EMPTY_PHRASES:
        return False
    if any(_mentions(text, edge) for edge in _real_edges(block)):
        return True
    if REF_PATH_RE.search(text) or TEST_MODULE_RE.search(text):
        return True
    if _RUN_ID_RE.search(text) or _CODE_RE.search(text) or _SYMBOL_RE.search(text):
        return True
    if _EXIT_RE.search(text):
        return True
    for span in TECH_SPAN_RE.findall(text):
        if _observable_span(span):
            return True
    return False


def _command_prefix(command: str) -> list[str]:
    """取入口命令的 ``模块 + 子命令`` 前缀，忽略 ``{python}``、``-m`` 与可选/旗标段。"""
    tokens = command.split()
    if tokens and tokens[0] in {"{python}", "python", "python3", "py", "py.exe"}:
        tokens = tokens[1:]
    while tokens and tokens[0].startswith("-"):
        tokens = tokens[1:]
    prefix: list[str] = []
    for token in tokens:
        if token.startswith("[") or token.startswith("-") or token.startswith("--"):
            break
        prefix.append(token)
    return prefix[:2]


def _endpoint_commands(block: dict[str, Any], edge: str) -> list[str]:
    """``edge`` 作为入口时它的真实命令（``invoke`` 与 ``e2e.cmd``）。"""
    entrypoint_id = edge.split(":", 1)[1] if edge.startswith("entrypoint:") else edge
    for entrypoint in items(arch_of(block).get("entrypoints")):
        if entrypoint.get("id") != entrypoint_id:
            continue
        candidates = [entrypoint.get("invoke")]
        e2e = entrypoint.get("e2e")
        if is_dict(e2e):
            candidates.append(e2e.get("cmd"))
        return [value for value in candidates if nonempty(value)]
    return []


def _step_runs_edge(block: dict[str, Any], step: dict[str, Any], edge: str) -> bool:
    """REQ-117：red 步骤的 run 必须真的走到它点名的那条边。

    只认**去掉 shell 注释后**的命令文本：``'{python} -c "..." # codist.demo run'``
    实际执行的是 ``python -c``，注释里的入口名不算“走到了这条边”。入口边按
    ``invoke``/``e2e.cmd`` 的命令前缀比对；wiring 的 ``module#symbol`` 节点要求
    去掉注释后的命令同时出现模块与符号。
    """
    run = step.get("run")
    command = run.get("cmd") if is_dict(run) else None
    if not nonempty(command):
        return False
    code = _command_code(command)
    if not code:
        return False
    for candidate in _endpoint_commands(block, edge):
        if command_key(code) == command_key(candidate):
            return True
        prefix = _command_prefix(candidate)
        if prefix and all(_mentions(code, token) for token in prefix):
            return True
    if "#" in edge:
        module, symbol = edge.split("#", 1)
        return _mentions(code, module) and _mentions(code, symbol)
    return _mentions(code, edge)


def _check_step_intent(
    block: dict[str, Any],
    step: dict[str, Any],
    position: int,
    offset: int,
    findings: list[dict[str, str]],
) -> None:
    """REQ-117：``do`` / ``intent`` / ``expect`` 必须绑定可观察结果与真实调用边。"""
    path = f"/tasks/{position}/steps/{offset}"
    do_text = step.get("do")
    if not nonempty(do_text):
        add(findings, "E_STEP_INTENT", f"{path}/do", "每一步必须写 do：这一步做什么")
    elif do_text.strip().lower() in DO_PLACEHOLDERS or do_text.strip() in DO_PLACEHOLDERS:
        add(
            findings,
            "E_STEP_INTENT",
            f"{path}/do",
            f"do 不能是占位词 {do_text.strip()!r}；写清这一步具体做什么",
        )
    intent = step.get("intent")
    if not is_str(intent):
        add(findings, "E_STEP_INTENT", f"{path}/intent", "每一步必须写 intent：red 或 green")
    elif intent not in {"red", "green"}:
        add(
            findings,
            "E_STEP_INTENT",
            f"{path}/intent",
            f"intent 只能是 red 或 green；实际 {intent!r}",
        )
    expect = step.get("expect")
    if not nonempty(expect):
        add(
            findings,
            "E_STEP_INTENT",
            f"{path}/expect",
            "每一步必须写 expect：做完后能观察到什么",
        )
    run = step.get("run")
    expect_exit = run.get("expect_exit") if is_dict(run) else None
    if intent == "green" and is_int(expect_exit):
        if expect_exit != 0:
            add(
                findings,
                "E_STEP_INTENT",
                f"{path}/run/expect_exit",
                "intent=green 的步骤必须给出可观察的通过结果，run.expect_exit 应为 0",
            )
        if nonempty(expect) and not _observable_expect(block, expect):
            add(
                findings,
                "E_STEP_INTENT",
                f"{path}/expect",
                "intent=green 的 expect 必须落到本步真实产物"
                "（命令输出/断言对象/文件路径/退出码至少一个可定位 token），"
                "不能是 maybe/ok/works 这类空话",
            )
    if intent == "red" and is_int(expect_exit) and expect_exit == 0:
        # REQ-117 的契约码是 E_STEP_INTENT；``_check_red_step`` 的
        # E_RED_EXPECT_ZERO（REQ-42，全版本）只能作为附加码，不能代替意图码。
        add(
            findings,
            "E_STEP_INTENT",
            f"{path}/run/expect_exit",
            "intent=red 的收据是失败：run.expect_exit 必须非 0",
        )
    if intent == "red" and nonempty(expect):
        edges = _real_edges(block)
        named = [edge for edge in edges if _mentions(expect, edge)]
        if not named:
            add(
                findings,
                "E_STEP_INTENT",
                f"{path}/expect",
                "intent=red 的 expect 必须点名它打到的那条真实调用边"
                "（入口 id / entrypoint:EP-xx / wiring 节点）",
            )
        elif not any(_step_runs_edge(block, step, edge) for edge in named):
            add(
                findings,
                "E_STEP_INTENT",
                f"{path}/expect",
                "intent=red 的 expect 点名了调用边，但本步 run.cmd 没有走到它；"
                "red 必须是这条边的真实负例",
            )


#: REQ-123 的触发器闭集；与 ``drawing_arch.DECL_TRIGGERS`` 同一份权威（R4），
#: 不在这里另写一组字面量。
TRIGGER_WORDS = frozenset(DECL_TRIGGERS)

REF_PATH_RE = re.compile(r"(?<![A-Za-z0-9_./-])((?:src|tests)/[A-Za-z0-9_./-]+)")
TEST_MODULE_RE = re.compile(
    r"\btests\.([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)"
)
TECH_SPAN_RE = re.compile(r"`([^`\n]+)`")


def _resolved_version(block: dict[str, Any], version: int | None) -> int | None:
    return version if version is not None else schema_version(block.get("schema"))


def _needs_v7(block: dict[str, Any], version: int | None) -> bool:
    """六条新规则只在 ``@7`` 起生效；``@6`` 及以下（与未知版本）一律不判。"""
    resolved = _resolved_version(block, version)
    return resolved is not None and resolved >= 7


# --------------------------------------------------------------------------- #
# REQ-119：交付物文件级生产索引
# --------------------------------------------------------------------------- #


def _module_tables(
    block: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], list[tuple[str | None, str]], dict[str, str]]:
    """``模块 id → 模块``、``(id, path_prefix) 列表``、``dotted 模块名 → id``。"""
    modules = items(arch_of(block).get("modules"))
    by_id: dict[str, dict[str, Any]] = {}
    prefixes: list[tuple[str | None, str]] = []
    dotted: dict[str, str] = {}
    for module in modules:
        module_id = module.get("id")
        prefix = module.get("path_prefix")
        if nonempty(module_id):
            by_id[module_id] = module
        if nonempty(prefix):
            prefixes.append((module_id if is_str(module_id) else None, prefix))
            if prefix.startswith("src/") and prefix.endswith(".py"):
                dotted[prefix[len("src/"):-len(".py")].replace("/", ".")] = (
                    module_id if is_str(module_id) else ""
                )
    return by_id, prefixes, dotted


def _resolve_module(
    name: str, by_id: dict[str, dict[str, Any]], dotted: dict[str, str]
) -> str | None:
    if name in by_id:
        return name
    if name in dotted and dotted[name]:
        return dotted[name]
    return None


def _authority_sets(block: dict[str, Any]) -> tuple[set[str], dict[str, set[str]]]:
    """全部 ``authority_of`` 原值与 ``模块 → 符号集合``（符号按模块归属比对）。"""
    values: set[str] = set()
    by_module: dict[str, set[str]] = {}
    for task in tasks_of(block):
        declarations = task.get("declarations")
        if not is_dict(declarations):
            continue
        raw = declarations.get("authority_of")
        if not is_list(raw):
            continue
        for value in raw:
            if not nonempty(value) or "#" not in value:
                continue
            values.add(value)
            module, symbol = value.split("#", 1)
            by_module.setdefault(module, set()).add(symbol)
    return values, by_module


def _command_index(block: dict[str, Any]) -> set[str]:
    """本图入口命令、步骤命令与 wiring 命令的归一化键（REQ-119 的 command 索引）。"""
    commands: set[str] = set()

    def remember(value: Any) -> None:
        if not nonempty(value):
            return
        key = command_key(value)
        commands.add(key if key else value.strip())

    for task in tasks_of(block):
        for step in items(task.get("steps")):
            run = step.get("run")
            if is_dict(run):
                remember(run.get("cmd"))
    architecture = arch_of(block)
    for entrypoint in items(architecture.get("entrypoints")):
        remember(entrypoint.get("invoke"))
        e2e = entrypoint.get("e2e")
        if is_dict(e2e):
            remember(e2e.get("cmd"))
    for edge in items(architecture.get("wiring")):
        for key in ("e2e", "negative"):
            value = edge.get(key)
            if is_dict(value):
                remember(value.get("cmd"))
    return commands


def _command_known(value: str, commands: set[str]) -> bool:
    key = command_key(value)
    return (key if key else value.strip()) in commands


def _covers_path(created: str, ref: str) -> bool:
    """``created`` 是否覆盖 ``ref``（文件/目录都按路径前缀判，两侧都归一）。"""
    left = created.strip().rstrip("/")
    right = ref.strip().rstrip("/")
    if not left or not right:
        return False
    return right == left or right.startswith(left + "/") or left.startswith(right + "/")


def _created_paths(block: dict[str, Any]) -> list[tuple[int, str]]:
    result: list[tuple[int, str]] = []
    for index, task in enumerate(tasks_of(block)):
        declarations = task.get("declarations")
        if not is_dict(declarations):
            continue
        raw = declarations.get("created")
        if not is_list(raw):
            continue
        for item in raw:
            path = item.get("path") if is_dict(item) else item
            if nonempty(path):
                result.append((index, path))
    return result


def _normalize_test_path(path_text: str) -> str | None:
    """``kind=test`` 的路径规范化：只接受真实落在 ``tests/`` 下的相对 POSIX 路径。

    拒绝绝对路径、盘符、反斜杠与任何 ``..`` 段：``tests/../src/x.py`` 字符串前缀是
    ``tests/``，解析后却在 ``src/``，不能算测试归宿。``.`` 段按 POSIX 口径折叠。
    """
    text = path_text.strip()
    if not text or "\\" in text or "\x00" in text:
        return None
    if text.startswith("/") or re.match(r"[A-Za-z]:", text):
        return None
    parts = PurePosixPath(text).parts
    if not parts or ".." in parts:
        return None
    normalized = PurePosixPath(*parts).as_posix()
    if not normalized.startswith("tests/"):
        return None
    return normalized


def _test_ref_parts(
    ref: str,
) -> tuple[str, str | None, str | None] | None:
    """``kind=test`` 的 ref → ``(tests/ 路径, 类名, 方法名)``；非 tests 归宿返回 ``None``。

    只接受两种写法：``tests/...`` 路径（可带 ``::Class.method``）与 dotted 目标
    ``tests.test_x[.Class[.method]]``（解析到 ``tests/test_x.py``）。路径先经
    :func:`_normalize_test_path` 规范化：``src/``、绝对路径与任何带 ``..`` 的写法
    一律不是测试归宿。
    """
    text = ref.strip()
    if text.startswith("tests."):
        file_path, class_name, method = _test_module_target(text.split(".")[1:])
        normalized = _normalize_test_path(file_path)
        if normalized is None:
            return None
        return normalized, class_name, method
    path_text, _, target = text.partition("::")
    normalized = _normalize_test_path(path_text)
    if normalized is None:
        return None
    class_name: str | None = None
    method: str | None = None
    if target:
        parts = target.split(".")
        if len(parts) >= 2:
            class_name, method = parts[0], ".".join(parts[1:])
        else:
            method = parts[0]
    return normalized, class_name, method


def _is_under(path: Path, parent: Path) -> bool:
    """``path`` 是否在 ``parent`` 下；Windows 上按大小写不敏感比较。"""
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        pass
    if os.name == "nt":
        left = os.path.normcase(os.path.abspath(path))
        right = os.path.normcase(os.path.abspath(parent))
        return left == right or left.startswith(right + os.sep)
    return False


def _has_link_in_chain(base: Path, path_text: str) -> bool:
    """``base/path_text`` 的路径链上是否有 reparse point（符号链接 / junction）。

    从项目根开始逐段检查（含 ``tests`` 这一层与末段文件），任一组件是链接就判真。
    这样即使 ``tests`` 自身指向 ``src/``、或中间目录/末端文件被链接到别处，都不会
    被“解析后仍在 tests/ 下”这一层比较放行（RV-17）。
    """
    current = base
    for part in PurePosixPath(path_text).parts:
        current = current / part
        try:
            if current.is_symlink():
                return True
            checker = getattr(current, "is_junction", None)
            if checker is not None and checker():
                return True
        except OSError:
            return True
    return False


def _test_target_ok(
    ref: str,
    *,
    block: dict[str, Any],
    method: str | None,
    class_name: str | None,
    root: str | Path,
) -> tuple[str, str] | None:
    """REQ-120 督导裁决：``kind=test`` 的 ref 只认 **tests/ 归宿**。

    归宿只有三种：工作树里存在的 ``tests/`` 文件、本图 ``created`` 覆盖的
    ``tests/`` 路径、能解析到上述文件的 dotted 目标。``src/`` 路径即使存在也不算
    测试归宿（``created`` 只覆盖了某个 ``tests/`` 文件时更不算）。
    文件一旦存在，``ref::Class.method`` 指的方法必须按 AST 存在；文件尚不存在但被
    ``created`` 覆盖 → 通过（不因“还没写”拒注册）。

    返回 ``None`` 表示通过，否则返回 ``(path_text, message)``。
    """
    if not isinstance(ref, str) or not ref.strip():
        # 与 ``_deliverable_ref_ok`` 的 ``nonempty(ref)`` 同口径：畸形 ref 必须
        # 结构化拒绝，不能把 None / 123 / {} 传进 ``_test_ref_parts`` 抛异常（RV-18）。
        return (
            "E_DELIVERABLE_INDEX",
            f"kind=test 的 ref 必须是非空字符串：{ref!r}",
        )
    parts = _test_ref_parts(ref)
    if parts is None:
        return (
            "E_DELIVERABLE_INDEX",
            f"kind=test 的 {ref} 不是 tests/ 归宿：只接受 tests/ 文件、dotted tests 目标"
            "或本图 created 覆盖的 tests/ 路径",
        )
    path_text, ref_class, ref_method = parts
    class_name = ref_class if ref_class is not None else class_name
    method = ref_method if ref_method is not None else method
    target_path = Path(root) / path_text
    # 路径链上不允许 reparse point：``tests`` 自身、中间目录或末段文件被链接到
    # 别处时，必须在解析前就拒（不跟随链接的 realpath 比较，RV-17）。
    if _has_link_in_chain(Path(root), path_text):
        return (
            "E_DELIVERABLE_INDEX",
            f"kind=test 的 {path_text} 路径链上有链接/junction；"
            "测试交付物必须是 tests/ 普通目录下的真实文件",
        )
    # 物理 tests 边界锚定在已解析的项目根之下：``tests`` 自己是指向 ``src/`` 的
    # junction 时，不能把 ``tests_root`` 也跟着解析成 ``src/``（RV-17）。
    tests_root = Path(root).resolve() / "tests"
    # 无条件解析真实归宿：目录链接/junction 会把 ``tests/alias/...`` 指到 ``src/``；
    # 目标文件尚不存在时也必须判，不能等到 ``exists()`` 才解析（RV-16）。
    try:
        resolved = target_path.resolve()
    except OSError:
        resolved = target_path
    if not _is_under(resolved, tests_root):
        return (
            "E_DELIVERABLE_INDEX",
            f"kind=test 的 {path_text} 解析后不在 tests/ 下；测试交付物不能指向 src/",
        )
    if resolved.exists() and not resolved.is_file():
        return (
            "E_DELIVERABLE_INDEX",
            f"kind=test 的 {path_text} 不是文件",
        )
    exists = resolved.is_file()
    created = any(
        _covers_path(created_path, path_text)
        for _index, created_path in _created_paths(block)
    )
    if not exists and not created:
        return (
            "E_DELIVERABLE_INDEX",
            f"kind=test 的 {path_text} 既不在工作树里，也没有本图 declarations.created 覆盖",
        )
    if exists and method is not None and not _ast_has_method(
        target_path, class_name, method
    ):
        return (
            "E_DELIVERABLE_INDEX",
            f"kind=test 的 {path_text} 里按 AST 找不到"
            f"{'.' + class_name if class_name else ''}.{method}；文件存在不能代替方法存在",
        )
    return None


def _deliverable_ref_ok(
    kind: Any,
    ref: Any,
    *,
    block: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    dotted: dict[str, str],
    authorities: set[str],
    authority_by_module: dict[str, set[str]],
    entrypoints: set[str],
    commands: set[str],
    root: str | Path,
) -> bool:
    if not nonempty(ref):
        return False
    if kind == "symbol":
        if "#" not in ref:
            return False
        module, symbol = ref.split("#", 1)
        resolved = _resolve_module(module, by_id, dotted)
        if resolved is None:
            return False
        if ref in authorities or f"{resolved}#{symbol}" in authorities:
            return True
        return symbol in authority_by_module.get(resolved, set())
    if kind == "module":
        return _resolve_module(ref, by_id, dotted) is not None
    if kind == "entrypoint":
        name = ref.split(":", 1)[1] if ref.startswith("entrypoint:") else ref
        return name in entrypoints
    if kind == "command":
        return _command_known(ref, commands)
    if kind == "test":
        return _test_target_ok(
            ref, block=block, method=None, class_name=None, root=root
        ) is None
    if kind == "error_code":
        return ref.strip() in DRAWING_CODES
    return False


def check_deliverable_index(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    version: int | None = None,
    root: str | Path = ".",
    task_versions: Sequence[int | None] | None = None,
) -> None:
    """REQ-119：每个交付物必须有 ``produces`` 或 ``infrastructure{owner,reason}``。

    ``produces`` 的 ``kind+ref`` 必须指向本图真实存在的模块 / authority 符号 /
    入口 / 命令 / 测试路径；``infrastructure`` 的 ``owner`` / ``reason`` 都必须非空。
    ``kind=test`` 按督导裁决：只认 **tests/ 归宿**——存在的 ``tests/`` 文件、本图
    ``created`` 覆盖的 ``tests/`` 路径，或能解析到它们的 dotted 目标；``src/`` 路径
    一律拒。文件尚不存在但被 ``created`` 覆盖 → 通过；文件已存在但
    ``ref::Class.method`` 指的方法按 AST 不存在 → 拒。只在 ``codist/drawing@7``
    生效；``@6`` 及以下不判（既有交付物没有生产索引）。
    """
    if not _needs_v7(block, version):
        return
    by_id, _prefixes, dotted = _module_tables(block)
    authorities, authority_by_module = _authority_sets(block)
    architecture = arch_of(block)
    entrypoints = {
        entrypoint.get("id")
        for entrypoint in items(architecture.get("entrypoints"))
        if nonempty(entrypoint.get("id"))
    }
    commands = _command_index(block)
    real_owners = set(by_id) | {
        task.get("task_id") for task in tasks_of(block) if nonempty(task.get("task_id"))
    }
    for position, task in enumerate(tasks_of(block)):
        if task_versions is not None and (task_versions[position] or 0) < 7:
            continue
        for offset, deliverable in enumerate(items(task.get("deliverables"))):
            path = f"/tasks/{position}/deliverables/{offset}"
            if not has_deliverable_index(deliverable):
                add(
                    findings,
                    "E_DELIVERABLE_INDEX",
                    path,
                    "交付物必须有 produces 或 infrastructure{owner,reason}："
                    "既没有生产物也没有归属",
                )
                continue
            if "produces" in deliverable:
                produces = deliverable.get("produces")
                if not is_list(produces) or not produces:
                    add(
                        findings,
                        "E_DELIVERABLE_INDEX",
                        f"{path}/produces",
                        "produces 必须是非空对象数组 {kind,ref}",
                    )
                else:
                    for index, entry in enumerate(produces):
                        if not is_dict(entry):
                            add(
                                findings,
                                "E_DELIVERABLE_INDEX",
                                f"{path}/produces/{index}",
                                "produces 条目必须是对象 {kind,ref}",
                            )
                            continue
                        detail = ""
                        if entry.get("kind") == "test":
                            problem = _test_target_ok(
                                entry.get("ref"),
                                block=block,
                                method=None,
                                class_name=None,
                                root=root,
                            )
                            ok = problem is None
                            detail = problem[1] if problem is not None else ""
                        else:
                            ok = _deliverable_ref_ok(
                                entry.get("kind"),
                                entry.get("ref"),
                                block=block,
                                by_id=by_id,
                                dotted=dotted,
                                authorities=authorities,
                                authority_by_module=authority_by_module,
                                entrypoints=entrypoints,
                                commands=commands,
                                root=root,
                            )
                        if not ok:
                            add(
                                findings,
                                "E_DELIVERABLE_INDEX",
                                f"{path}/produces/{index}/ref",
                                detail
                                or f"produces 指向本图不存在的符号或路径："
                                f"{entry.get('kind')}:{entry.get('ref')}",
                            )
            if "infrastructure" in deliverable:
                infrastructure = deliverable.get("infrastructure")
                if not is_dict(infrastructure):
                    add(
                        findings,
                        "E_DELIVERABLE_INDEX",
                        f"{path}/infrastructure",
                        "infrastructure 必须是对象 {owner,reason}",
                    )
                    continue
                for key in sorted(INFRASTRUCTURE_KEYS):
                    if not nonempty(infrastructure.get(key)):
                        add(
                            findings,
                            "E_DELIVERABLE_INDEX",
                            f"{path}/infrastructure/{key}",
                            f"infrastructure.{key} 不能为空",
                        )
                owner = infrastructure.get("owner")
                if nonempty(owner) and owner not in real_owners:
                    add(
                        findings,
                        "E_DELIVERABLE_INDEX",
                        f"{path}/infrastructure/owner",
                        f"infrastructure.owner={owner!r} 不是本图任务或已声明模块",
                    )


# --------------------------------------------------------------------------- #
# REQ-120：引用必须由不晚于任务的 created 覆盖，测试方法按 AST 判
# --------------------------------------------------------------------------- #


def _string_leaves(value: Any, path: str):
    if is_str(value):
        yield path, value
    elif is_list(value):
        for index, item in enumerate(value):
            yield from _string_leaves(item, f"{path}/{index}")
    elif is_dict(value):
        for key in value:
            yield from _string_leaves(value[key], f"{path}/{key}")


def _step_strings(step: dict[str, Any], path: str):
    order = ("do", "expect", "action", "run")
    for key in order:
        if key in step:
            yield from _string_leaves(step[key], f"{path}/{key}")
    for key in sorted(set(step) - set(order)):
        yield from _string_leaves(step[key], f"{path}/{key}")


def _test_module_target(parts: list[str]) -> tuple[str, str | None, str | None]:
    """``tests.test_x.Class.test_m`` → ``(tests/test_x.py, Class, test_m)``。"""
    upper = next((index for index, part in enumerate(parts) if part[:1].isupper()), None)
    if upper is not None:
        module_parts = parts[:upper]
        class_name: str | None = parts[upper]
        method = parts[upper + 1] if len(parts) > upper + 1 else None
    elif len(parts) >= 2 and parts[-1].startswith("test"):
        module_parts = parts[:-1]
        class_name = None
        method = parts[-1]
    else:
        module_parts = parts
        class_name = None
        method = None
    if not module_parts:
        return "tests/__init__.py", class_name, method
    return "tests/" + "/".join(module_parts) + ".py", class_name, method


def _ast_has_method(path: Path, class_name: str | None, method: str) -> bool:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, SyntaxError):
        return False
    if class_name is None:
        # 模块级目标只能匹配 tree.body 的顶层函数；不能把类方法当成模块函数。
        return any(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == method
            for node in tree.body
        )
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name != class_name:
            continue
        # 类作用域只看该类体直接定义的函数；不递归子类/嵌套作用域。
        if any(
            isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            and child.name == method
            for child in node.body
        ):
            return True
    return False


def _existing_declared(block: dict[str, Any], ref: str, root: str | Path) -> bool:
    """``ref`` 是否属于本图声明、且工作树里真实存在的既有文件/目录。"""
    target = Path(root) / ref
    if not target.exists():
        return False
    _by_id, prefixes, _dotted = _module_tables(block)
    for _module_id, prefix in prefixes:
        if _covers_path(prefix, ref):
            return True
    for task in tasks_of(block):
        for deliverable in items(task.get("deliverables")):
            name = deliverable.get("name")
            if nonempty(name) and ("/" in name or "\\" in name) and _covers_path(name, ref):
                return True
    return False


def _step_refs(step: dict[str, Any], path: str) -> list[tuple[str, str | None, str | None, str]]:
    """一步里引用的 ``src/``/``tests/`` 路径与被引用的测试方法。"""
    found: list[tuple[str, str | None, str | None, str]] = []
    seen: set[tuple[str, str | None, str | None, str]] = set()
    for field_path, text in _step_strings(step, path):
        for raw in REF_PATH_RE.findall(text):
            ref = raw.rstrip(".,;:)]}'\"")
            method = None
            class_name = None
            marker = raw + "::"
            if marker in text:
                remainder = text.split(marker, 1)[1]
                target = remainder.split()[0] if remainder.split() else ""
                if "." in target:
                    class_name, method = target.split(".", 1)
                elif target:
                    method = target
            item = (ref, class_name, method, field_path)
            if item not in seen:
                seen.add(item)
                found.append(item)
        for parts in TEST_MODULE_RE.findall(text):
            ref, class_name, method = _test_module_target(parts.split("."))
            item = (ref, class_name, method, field_path)
            if item not in seen:
                seen.add(item)
                found.append(item)
    return found


def check_created_coverage(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    version: int | None = None,
    root: str | Path = ".",
    task_versions: Sequence[int | None] | None = None,
) -> None:
    """REQ-120 / REQ-125：步骤引用的 ``src/`` / ``tests/`` 路径必须有生产者。

    - 只认 ``declarations.created``（``authority_of`` 只是行为归属，不算创建）；
    - 创建者任务不得晚于引用任务（同一任务内不判步骤先后）；
    - 没有 created 时，只有“本图声明且工作树已存在”的既有文件才免创建；
    - 文件级判据两向都查：无 created 且不存在 → 拒；由更晚任务创建 → 拒；
    - 引用测试方法时按 AST 判它在被引用文件里真实存在，但**只对已存在的文件生效**：
      本图 ``created`` 覆盖、尚未创建的文件只判路径归属与创建顺序，方法级证据留给
      实现阶段（REQ-125 修正 REQ-120；与 ``_test_target_ok`` 的交付物口径一致）；
      豁免只认“明确不存在”，存在但非文件或存在性无法确认都不豁免。
    只在 ``codist/drawing@7`` 生效。
    """
    if not _needs_v7(block, version):
        return
    created = _created_paths(block)
    for position, task in enumerate(tasks_of(block)):
        if task_versions is not None and (task_versions[position] or 0) < 7:
            continue
        for offset, step in enumerate(items(task.get("steps"))):
            path = f"/tasks/{position}/steps/{offset}"
            for ref, class_name, method, field_path in _step_refs(step, path):
                hits = [index for index, created_path in created if _covers_path(created_path, ref)]
                if hits:
                    if min(hits) > position:
                        add(
                            findings,
                            "E_CREATED_COVERAGE",
                            field_path,
                            f"{ref} 由更晚的任务 T{min(hits) + 1:02d} 创建；"
                            "引用必须由不晚于该任务的 created 覆盖",
                        )
                elif not _existing_declared(block, ref, root):
                    add(
                        findings,
                        "E_CREATED_COVERAGE",
                        field_path,
                        f"{ref} 既没有本图 created 覆盖，也未满足既有路径的复用条件："
                        "由本图声明且在工作树中存在（仅存在不算覆盖）",
                    )
                if method is None:
                    continue
                target = Path(root) / ref
                try:
                    os.lstat(target)
                except (FileNotFoundError, NotADirectoryError):
                    # REQ-125：本图 created 覆盖、尚未创建的文件只判路径归属与创建
                    # 顺序（上面两条文件级判据已两向判过），不在这里补方法级拒绝。
                    # 只对“明确不存在”（含父路径不是目录）豁免；断链链接用 lstat
                    # 仍能看见，不会被当成未创建（r2 评审 P2）。
                    continue
                except OSError:
                    # 存在性无法确认（权限、链接循环等）：不豁免，结构化拒绝，
                    # 不能把“探测失败”当成“尚未创建”（r3 评审 P2）。
                    add(
                        findings,
                        "E_CREATED_COVERAGE",
                        field_path,
                        f"被引用的测试方法 {method} 无法证明：{ref} 的存在性无法确认",
                    )
                    continue
                if not target.is_file():
                    # 路径存在但不是普通文件（目录、断链符号链接/junction 等）：
                    # 不是“尚未创建”，保留方法级拒绝，避免既有非文件吞掉方法引用。
                    add(
                        findings,
                        "E_CREATED_COVERAGE",
                        field_path,
                        f"被引用的测试方法 {method} 无法证明：{ref} 存在但不是文件",
                    )
                    continue
                if not _ast_has_method(target, class_name, method):
                    add(
                        findings,
                        "E_CREATED_COVERAGE",
                        field_path,
                        f"{ref} 里按 AST 找不到被引用的测试方法"
                        f"{'.' + class_name if class_name else ''}.{method}；"
                        "文件存在不能代替方法存在",
                    )


# --------------------------------------------------------------------------- #
# REQ-124：技术选型只比对显式声明的 tech 集合
# --------------------------------------------------------------------------- #

_HEAD_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*(?:\+\+)?")
_HEAD_SEPARATOR = re.compile(r"\s*[+/、,，]\s*")


def _arch_names(text: str) -> set[str]:
    """ARCH 决定 / 已选 / 选项里的**名字面**（显式、可复核的提取合同）。

    名字 = 字母开头的拉丁标识符（可含数字、``_``、``.``、``-``；只允许 ``++``
    作为名字结尾，用来保留 ``C++`` 这类名字）。``+`` 默认是分隔符，所以
    ``argparse+json`` 与 ``argparse + json`` 都给出两个名字。

    名字面只认字符串开头的名字，以及用 ``+`` / ``/`` / ``,`` / ``、`` 显式连接的
    后继名字：``Python 3.12（只用标准库）`` → ``python``；``portalocker，不采用
    flock`` → 只有 ``portalocker``。说明性散文（否定、理由、括号里的排除项）
    不进入已选面，不做整句分词。
    """
    stripped = text.strip()
    first = _HEAD_NAME.match(stripped)
    if first is None:
        return set()
    names = {first.group().lower()}
    position = first.end()
    while True:
        separator = _HEAD_SEPARATOR.match(stripped, position)
        if separator is None:
            break
        following = _HEAD_NAME.match(stripped, separator.end())
        if following is None:
            break
        names.add(following.group().lower())
        position = following.end()
    return names


def _load_pinned_arch(block: dict[str, Any], root: str | Path) -> dict[str, Any] | None:
    pin = arch_of(block).get("arch")
    if not is_dict(pin):
        return None
    arch_id, revision = pin.get("arch_id"), pin.get("revision")
    if not is_str(arch_id) or not is_int(revision):
        return None
    text = arch_snapshot.body_for(root, arch_id, revision)
    if text is None:
        return None
    parsed, problems = arch_schema.parse(text)
    if parsed is None or problems:
        return None
    return parsed


def _tech_declarations(block: dict[str, Any]) -> list[tuple[str, str]]:
    """显式声明面：图纸层 ``/tech`` 与任务层 ``/tasks/N/tech``。

    返回 ``(声明路径, 值)``。没有声明就返回空列表——“未声明不判此条”，
    不是默认拒绝。结构层已保证字符串数组；这里对直接调用仍做防御性判型，
    形状错误归 ``drawing_schema.check_structure``，语义层不重复报。
    """
    layers: list[tuple[str, Any]] = [("/tech", block.get("tech"))]
    for position, task in enumerate(tasks_of(block)):
        layers.append((f"/tasks/{position}/tech", task.get("tech")))
    declarations: list[tuple[str, str]] = []
    for path, value in layers:
        for index, entry in enumerate(value if is_list(value) else []):
            if is_str(entry) and entry.strip():
                declarations.append((f"{path}/{index}", entry.strip()))
    return declarations


def _tech_selected_sets(
    arch: dict[str, Any],
) -> tuple[
    set[str],
    set[str],
    list[tuple[int, str, list[tuple[str, frozenset[str]]]]],
]:
    """ARCH 的已选面：``technology[].decision`` 与 ``build_buy[]`` 的 chosen / options。

    返回 ``(整名字符串, 名字, 行)``；行是 ``(序号, chosen, [(未选项, 名字)])``。
    “名字”由 :func:`_arch_names` 提取（决定开头的名字 + 显式 `+`/`/` 列表），
    说明性散文里的词不算已选。``options`` 里与 ``chosen`` 相同的那一项不算“未选项”。
    """
    selected_strings: set[str] = set()
    selected_names: set[str] = set()
    for item in items(arch.get("technology")):
        decision = item.get("decision")
        if nonempty(decision):
            selected_strings.add(decision.strip().lower())
            selected_names.update(_arch_names(decision))
    rows: list[tuple[int, str, list[tuple[str, frozenset[str]]]]] = []
    for index, row in enumerate(items(arch.get("build_buy"))):
        chosen = row.get("chosen")
        if is_str(chosen):
            chosen_text = chosen.strip()
        elif is_dict(chosen) and is_str(chosen.get("id")):
            chosen_text = chosen["id"].strip()
        else:
            chosen_text = ""
        chosen_norm = chosen_text.lower()
        if chosen_text:
            selected_strings.add(chosen_norm)
            selected_names.update(_arch_names(chosen_text))
        options: list[tuple[str, frozenset[str]]] = []
        for option in row.get("options") if is_list(row.get("options")) else []:
            if not nonempty(option):
                continue
            option_norm = option.strip().lower()
            if chosen_norm and option_norm == chosen_norm:
                continue
            options.append((option_norm, frozenset(_arch_names(option))))
        rows.append((index, chosen_norm, options))
    return selected_strings, selected_names, rows


def check_tech_subset(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    version: int | None = None,
    root: str | Path = ".",
    arch_block: dict[str, Any] | None = None,
) -> None:
    """REQ-124：``tech`` 的显式声明必须是已注册 ARCH 已选集合的子集。

    判定面只有声明：图纸层 ``tech`` 与任务层 ``tasks[].tech``，path 是
    ``/tech/N`` 与 ``/tasks/N/tech/M``。**不读** ``do`` / ``expect`` /
    ``criterion`` / ``run.cmd`` 等自然语言文本；未声明 ``tech`` 的图纸不判此条。

    已选集合 = ``technology[].decision`` 与 ``build_buy[].chosen``（整名字符串，
    或 :func:`_arch_names` 从决定开头提取的名字面：开头名字 + 用 ``+`` / ``/`` /
    ``,`` / ``、`` 显式连接的名字；说明性散文与否定项不算已选）。已登记的值直接
    放行；未登记的值若命中 ``build_buy[].options`` 的未选项、且同一行已有
    ``chosen`` → “同一能力出现两种实现”，其余未命中 → 未登记。拒绝码沿用
    ``E_TECH_SUBSET``。只对 ``@7`` 生效（``@6`` 及以下不回溯）。
    """
    if not _needs_v7(block, version):
        return
    declarations = _tech_declarations(block)
    if not declarations:
        return
    if arch_block is not None:
        arch = arch_block
    else:
        arch = _load_pinned_arch(block, root)
        if arch is None:
            add(
                findings,
                "E_TECH_SUBSET",
                "/architecture/arch",
                "读不到本图钉住的 ARCH 选型，无法判定显式声明的 tech 是否越出已选集合",
            )
            return
    selected_strings, selected_names, rows = _tech_selected_sets(arch)
    for path, value in declarations:
        norm = value.lower()
        # 已登记的值先放行：同一个库可能同时出现在某行的 chosen 与另一行的
        # options 里，不能因为“某行的未选项也含这个名字”把已登记的技术误判成双实现。
        if norm in selected_strings or norm in selected_names:
            continue
        dual_rows = {
            index
            for index, chosen, options in rows
            if chosen
            and any(
                norm == option or norm in option_names
                for option, option_names in options
            )
        }
        if dual_rows:
            add(
                findings,
                "E_TECH_SUBSET",
                path,
                f"{value}：同一能力出现两种实现（已选方案与未选方案并存）",
            )
        else:
            add(
                findings,
                "E_TECH_SUBSET",
                path,
                f"{value} 没有命中 ARCH technology[].decision 或 build_buy[].chosen",
            )


# --------------------------------------------------------------------------- #
# REQ-122：wiring 按每个入口各自的 BFS 判可达
# --------------------------------------------------------------------------- #


def _wiring_node_ok(
    node: Any,
    entrypoints: set[str],
    modules: set[str],
) -> bool:
    if not nonempty(node):
        return False
    if node.startswith("entrypoint:"):
        return node.split(":", 1)[1] in entrypoints
    if node in entrypoints:
        return True
    if "#" in node:
        return node.split("#", 1)[0] in modules
    return node in modules


def check_wiring_reachable(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    version: int | None = None,
) -> None:
    """REQ-122：每个声明模块/节点由某个入口经至少一条边到达；每个入口至少一条出边。

    按**每个入口各自的 BFS** 判，不以全图连通代替；入口自身不计入可达。
    节点全集 = 所有 wiring ``from``/``to``；模块全集 = ``architecture.modules[]``。
    只在 @7 生效。
    """
    if not _needs_v7(block, version):
        return
    architecture = arch_of(block)
    entrypoint_items = items(architecture.get("entrypoints"))
    entrypoints = {
        item.get("id") for item in entrypoint_items if nonempty(item.get("id"))
    }
    module_items = items(architecture.get("modules"))
    modules = {
        item.get("id") for item in module_items if nonempty(item.get("id"))
    }
    wiring = items(architecture.get("wiring"))
    known_paths: set[str] = set()
    unknown_reported: set[str] = set()
    for index, edge in enumerate(wiring):
        for side in ("from", "to"):
            node = edge.get(side)
            if _wiring_node_ok(node, entrypoints, modules):
                known_paths.add(node)
                continue
            if node in unknown_reported:
                continue
            unknown_reported.add(node)
            add(
                findings,
                "E_WIRING_UNREACHABLE",
                f"/architecture/wiring/{index}/{side}",
                f"{side}={node} 不在 entrypoints 或 modules 里；声明的节点必须可解析",
            )
    # 每个入口至少一条出边。
    for index, entrypoint in enumerate(entrypoint_items):
        entrypoint_id = entrypoint.get("id")
        if not nonempty(entrypoint_id):
            continue
        forms = {entrypoint_id, f"entrypoint:{entrypoint_id}"}
        if not any(edge.get("from") in forms for edge in wiring):
            add(
                findings,
                "E_WIRING_UNREACHABLE",
                f"/architecture/entrypoints/{index}",
                f"入口 {entrypoint_id} 没有任何出边；入口必须有至少一条 wiring",
            )
    # 每个入口各自的 BFS；入口自身不计入可达。
    adjacency: dict[str, list[str]] = {}
    for edge in wiring:
        source, target = edge.get("from"), edge.get("to")
        if _wiring_node_ok(source, entrypoints, modules) and _wiring_node_ok(
            target, entrypoints, modules
        ):
            adjacency.setdefault(source, []).append(target)
    reachable: set[str] = set()
    for entrypoint_id in sorted(entrypoints):
        for start in (entrypoint_id, f"entrypoint:{entrypoint_id}"):
            seen: set[str] = set()
            queue = [start]
            while queue:
                node = queue.pop()
                for target in adjacency.get(node, []):
                    if target in seen:
                        continue
                    seen.add(target)
                    queue.append(target)
            reachable |= seen
    entrypoint_nodes = set(entrypoints) | {
        f"entrypoint:{entrypoint_id}" for entrypoint_id in entrypoints
    }
    required = known_paths - entrypoint_nodes
    reported_nodes: set[str] = set()
    reported_modules: set[str] = set()
    for index, edge in enumerate(wiring):
        for side in ("from", "to"):
            node = edge.get(side)
            if node not in required or node in reachable or node in reported_nodes:
                continue
            reported_nodes.add(node)
            if is_str(node) and "#" in node:
                reported_modules.add(node.split("#", 1)[0])
            add(
                findings,
                "E_WIRING_UNREACHABLE",
                f"/architecture/wiring/{index}/{side}",
                f"{node} 无法从任何入口经至少一条边到达",
            )
    # 声明模块全集：每个模块至少有一个节点（模块自身或 module#symbol）被某个入口 BFS 触达。
    reached_modules: set[str] = set()
    for node in reachable:
        if not is_str(node):
            continue
        if "#" in node:
            reached_modules.add(node.split("#", 1)[0])
        elif node in modules:
            reached_modules.add(node)
    for index, module in enumerate(module_items):
        module_id = module.get("id")
        if not nonempty(module_id) or module_id in reached_modules:
            continue
        if module_id in reported_modules:
            continue  # 已在具体节点路径点名，避免同一事实两条 finding
        add(
            findings,
            "E_WIRING_UNREACHABLE",
            f"/architecture/modules/{index}",
            f"声明模块 {module_id} 没有任何节点从入口可达；补 wiring 或删掉该模块",
        )


# --------------------------------------------------------------------------- #
# REQ-123：touches 触发器闭集
# --------------------------------------------------------------------------- #


def check_triggers(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    version: int | None = None,
    task_versions: Sequence[int | None] | None = None,
) -> None:
    """REQ-123：``touches`` 只能是闭集词；空允许（纯文档任务）。只在 @7 生效。"""
    if not _needs_v7(block, version):
        return
    for position, task in enumerate(tasks_of(block)):
        if task_versions is not None and (task_versions[position] or 0) < 7:
            continue
        touches = task.get("touches")
        if not is_list(touches):
            continue
        for offset, value in enumerate(touches):
            if is_str(value) and value in TRIGGER_WORDS:
                continue
            add(
                findings,
                "E_TRIGGER_UNKNOWN",
                f"/tasks/{position}/touches/{offset}",
                f"touches 只能是闭集词；实际 {value!r}"
                "（模块名不是触发器，空 touches 才允许）",
            )


# --------------------------------------------------------------------------- #
# M6 判据（@7 起）：wiring 负例绑错误码；每条 AC case 必须被步骤点名
# --------------------------------------------------------------------------- #

#: 复用同一条 ``negative.cmd`` 时允许的显式说明字样（只认字面，不做语义判定）。
NEGATIVE_REUSE_MARKERS = ("同一条命令", "shared-by-design")

#: ``expect`` 里点名 case 的形态：``AC-149/c2`` 或 ``AC-149 c2``，大小写不敏感。
#: case id 只认 ``cN``（PRD 的 ``verify.cases[].id`` 就是 ``c1``、``c2``…），
#: 这样 ``AC-149 has ...`` 这类散文不会被误读成“点了一条 case”。
#: 边界用**ASCII 标识符**而不是 ``\b``：``证明AC-149/c1`` / ``AC-149/c1通过`` 里
#: 中文字符也是 Unicode 单词字符，``\b`` 会把这两种合法点名挡掉。
_CASE_MENTION_RE = re.compile(
    r"(?<![A-Za-z0-9_])(AC-\d+)\s*(?:/|\s)\s*(c\d+)(?![A-Za-z0-9_])",
    re.IGNORECASE,
)


def _case_mentions(text: Any) -> list[tuple[str, str]]:
    """``expect`` 文本 → ``[(AC-xx, cN)]``（AC 大写、case 小写，便于比对）。"""
    if not is_str(text):
        return []
    return [
        (ac_id.upper(), case_id.lower())
        for ac_id, case_id in _CASE_MENTION_RE.findall(text)
    ]


def _reuse_explained(edge: dict[str, Any]) -> bool:
    """``negative_case`` 是否显式说明“同一条命令能证明两条边”。"""
    text = edge.get("negative_case")
    return is_str(text) and any(marker in text for marker in NEGATIVE_REUSE_MARKERS)


def check_wiring_negative_codes(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    *,
    known_codes: frozenset[str],
    version: int | None = None,
) -> None:
    """M6：每条 wiring 的 ``negative`` 必须绑一个全仓错误码闭集里的 ``error_code``。

    ``negative.cmd`` 只证明“某个坏输入被拒”，不证明它打到哪条边。绑 ``error_code``
    后，负例才能与拒绝码对上；允许集合 = ``code_registry.KNOWN_REJECT_CODES``
    （drawing / prd / ledger / closure 等既有码表的并集），不再只限图纸码。
    两条 ``to`` 不同的 wiring 复用**完全相同**的
    ``negative.cmd`` 时给一条 ``W_WIRING_NEGATIVE_REUSED``（warning，不 block），
    在任一条的 ``negative_case`` 里写「同一条命令」或 ``shared-by-design`` 即消警告。
    缺 ``negative`` 整体仍由 ``E_WIRING_NO_NEGATIVE`` 报，本条不重复。只对 @7 生效。
    """
    if not _needs_v7(block, version):
        return
    groups: dict[str, list[tuple[int, dict[str, Any]]]] = {}
    for index, edge in enumerate(items(arch_of(block).get("wiring"))):
        negative = edge.get("negative")
        if not is_dict(negative):
            continue
        path = f"/architecture/wiring/{index}/negative/error_code"
        code = negative.get("error_code")
        if not nonempty(code):
            add(
                findings,
                "E_WIRING_NO_NEGATIVE_CODE",
                path,
                "每条 wiring 的 negative 必须写 error_code：这条负例证明哪个拒绝码",
            )
        elif not is_known(code.strip(), known_codes):
            add(
                findings,
                "E_WIRING_NEGATIVE_CODE_UNKNOWN",
                path,
                f"negative.error_code={code.strip()!r} 不在全仓错误码闭集"
                "（drawing / prd / ledger / closure）里；写本图真实会返回的码",
            )
        command = negative.get("cmd")
        if nonempty(command):
            groups.setdefault(command.strip(), []).append((index, edge))
    for command, members in groups.items():
        if len({edge.get("to") for _index, edge in members}) < 2:
            continue
        if any(_reuse_explained(edge) for _index, edge in members):
            continue
        first = members[0][0]
        indexes = [index for index, _edge in members]
        add(
            findings,
            "W_WIRING_NEGATIVE_REUSED",
            f"/architecture/wiring/{first}/negative/cmd",
            f"wiring {indexes} 的 to 不同却复用同一条 negative.cmd（{command}）；"
            "换一条能区分这两条边的输入，或在 negative_case 里写「同一条命令」/"
            "shared-by-design 说明为什么这一条命令能同时证明两条边",
        )


def _case_unknown_reason(
    ac_norm: str,
    case_norm: str,
    claimed: set[str],
    ac_index: dict[str, dict[str, Any]],
) -> str | None:
    """点名 ``AC-xx/cN`` 为什么不属于本任务；``None`` 表示合法或整条跳过。"""
    ac = ac_index.get(ac_norm)
    if ac is not None and _verify_kind(ac) == "manual":
        return None  # manual 没有 cases：整条跳过，不判、不报
    if ac_norm not in claimed:
        return f"{ac_norm} 不是本任务认领的 AC（case 可能属于别的任务）"
    if ac is None:
        return f"{ac_norm} 在 PRD 里不存在"
    if _verify_kind(ac) != "cases":
        return f"{ac_norm} 的 verify.kind 不是 cases，没有 case {case_norm}"
    known = {case_id.lower() for case_id in _case_ids(ac)}
    if case_norm not in known:
        return f"{ac_norm} 没有 case {case_norm}"
    return None


def check_ac_case_coverage(
    block: dict[str, Any],
    prd_block: Any,
    findings: list[dict[str, str]],
    *,
    version: int | None = None,
    task_versions: Sequence[int | None] | None = None,
) -> None:
    """M6：任务认领的每条 cases 型 AC，每个 case 都要被**本任务某一步的 expect** 点名。

    正向：``traces.ac_refs`` 里的每条 AC，其 ``verify.kind=cases`` 的每个
    ``cases[].id`` 必须出现在该任务某步的 ``expect`` 里，形态 ``AC-149/c2`` 或
    ``AC-149 c2``（大小写不敏感）。缺哪条报 ``E_AC_CASE_UNPROVEN``，path 指到
    ``/tasks/<i>/traces/ac_refs/<j>``。
    反向：某步 ``expect`` 点名的 case 必须属于该任务认领的 AC 且真实存在，否则报
    ``E_STEP_CASE_UNKNOWN``，path 指到该步 ``expect``。
    ``verify.kind=manual``（没有 cases）的 AC 整条跳过：不判、不报。只对 @7 生效。
    """
    if not _needs_v7(block, version):
        return
    ac_index = _ac_index(prd_block)
    for position, task in enumerate(tasks_of(block)):
        if task_versions is not None and (task_versions[position] or 0) < 7:
            continue
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        claimed = _claimed_acs(task)
        claimed_norm = {ac_id.upper() for ac_id in claimed}
        mentioned: set[tuple[str, str]] = set()
        for offset, step in enumerate(items(task.get("steps"))):
            for ac_norm, case_norm in _case_mentions(step.get("expect")):
                mentioned.add((ac_norm, case_norm))
                reason = _case_unknown_reason(ac_norm, case_norm, claimed_norm, ac_index)
                if reason is None:
                    continue
                add(
                    findings,
                    "E_STEP_CASE_UNKNOWN",
                    f"/tasks/{position}/steps/{offset}/expect",
                    f"任务 {task_id} 的这步点名了 {ac_norm}/{case_norm}，但{reason}；"
                    "expect 只能点名本任务认领且真实存在的 case",
                )
        for offset, ac_id in enumerate(claimed):
            ac_norm = ac_id.upper()
            ac = ac_index.get(ac_norm)
            if ac is None:
                continue  # E_TRACE_UNKNOWN 已报，这里不重复
            if _verify_kind(ac) == "manual":
                continue  # manual 整条跳过
            for case_id in _case_ids(ac):
                if (ac_norm, case_id.lower()) in mentioned:
                    continue
                add(
                    findings,
                    "E_AC_CASE_UNPROVEN",
                    f"/tasks/{position}/traces/ac_refs/{offset}",
                    f"任务 {task_id} 认领的 {ac_id} 的 case {case_id} 没有任何一步 expect 点名；"
                    f"在证明它的步骤 expect 里写 `{ac_id}/{case_id}`",
                )


def _check_red_step(
    step: Any,
    run: dict[str, Any],
    position: int,
    offset: int,
    findings: list[dict[str, str]],
) -> None:
    """``intent=red`` 的收据是失败且原因匹配（REQ-42），退出 0 与缺原因都不算。"""
    if not is_dict(step) or step.get("intent") != "red":
        return
    if run.get("expect_exit") == 0:
        add(
            findings,
            "E_RED_EXPECT_ZERO",
            f"/tasks/{position}/steps/{offset}/run/expect_exit",
            "intent=red 的收据是失败，expect_exit 不能是 0",
        )
    if not nonempty(step.get("expect")):
        add(
            findings,
            "E_RED_NO_EXPECT",
            f"/tasks/{position}/steps/{offset}/expect",
            "intent=red 必须写 expect 说明失败原因，否则证明不了“原因匹配”",
        )


#: REQ-117 的补充判据：red 必须是**测试命令**，不是“跑一次 CLI 看退出码”。
#: 只认两种形态：``-m unittest``（含 ``tests.test_x.Case``）与 ``tests/``/``tests.``
#: 开头的测试探针路径。这是**形式约束**：命令里写了 ``unittest`` 不代表目标存在或
#: 真的断言了代码——目标可解析性由 ``E_CREATED_COVERAGE`` / 收口执行分别兜住。
_RED_TEST_CMD_RE = re.compile(r"-m\s+unittest\b|(?:^|[\s=])tests[./]")
#: red 的 ``expect`` 必须点名一条断言：``AssertionError`` / ``assert`` /
#: ``self.assert*`` / 一个 ``test_*`` 方法名，四者之一。同样是形式约束。
_RED_ASSERTION_RE = re.compile(r"assert|test_[A-Za-z0-9_]+", re.IGNORECASE)


def _check_red_is_test(
    step: Any,
    run: dict[str, Any],
    position: int,
    offset: int,
    findings: list[dict[str, str]],
) -> None:
    """``@7`` 起：``intent=red`` 必须是真红（测试命令 + 点名断言），不是入口负例。

    入口负例（``{python} -m codist.ledger append --dry-run --event 坏夹具``）
    只能证明 CLI 拒绝了一个坏输入；它不证明任何被测行为，不能当 red 收据。
    本判据只看**形式**：``run.cmd`` 含 ``-m unittest`` 或 ``tests/``/``tests.``
    探针路径，``expect`` 含 ``AssertionError``/``assert``/``test_*`` 之一。
    目标是否真实存在、断言是否成立由 ``E_CREATED_COVERAGE`` 与收口执行负责。
    """
    if not is_dict(step) or step.get("intent") != "red":
        return
    path = f"/tasks/{position}/steps/{offset}/run"
    problems: list[str] = []
    raw = run.get("cmd")
    # 去掉 shell 注释后再判：``{python} -m codist.foo # -m unittest`` 里的注释不执行。
    command = _command_code(raw) if nonempty(raw) else ""
    if not command or _RED_TEST_CMD_RE.search(command) is None:
        problems.append(
            "run.cmd 不是测试命令：必须含 `-m unittest` 或 `tests/`/`tests.` "
            "测试探针；跑一次 CLI 看退出码不算红"
        )
    expect = step.get("expect")
    if nonempty(expect) and _RED_ASSERTION_RE.search(expect) is None:
        problems.append(
            "expect 没有点名断言：必须含 AssertionError / assert / self.assert / "
            "test_* 方法名之一，只写退出码不算证明"
        )
    if problems:
        add(findings, "E_STEP_RED_NOT_TEST", path, "；".join(problems))


def _check_done_when(
    value: Any, run_ids: set[str], position: int, findings: list[dict[str, str]]
) -> None:
    if not is_dict(value):
        add(findings, "E_DONE_WHEN_NO_FAIL", f"/tasks/{position}/done_when", "缺 done_when.fail")
        return
    fail = value.get("fail")
    if not is_list(fail) or not fail or not all(nonempty(item) for item in fail):
        add(
            findings,
            "E_DONE_WHEN_NO_FAIL",
            f"/tasks/{position}/done_when/fail",
            "fail 至少 1 条“看着绿但不算过”的断言",
        )
    evidence = value.get("evidence")
    if not is_list(evidence) or not evidence:
        add(
            findings,
            "E_FIELD_MISSING",
            f"/tasks/{position}/done_when/evidence",
            "done_when.evidence 至少列出 1 个 step 的 run.id",
        )
    elif is_list(evidence):
        for offset, ref in enumerate(evidence):
            if ref not in run_ids:
                add(
                    findings,
                    "E_EVIDENCE_UNKNOWN",
                    f"/tasks/{position}/done_when/evidence/{offset}",
                    f"引用了不存在的 run.id：{ref}",
                )


def _check_commands(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    arch = arch_of(block)
    for position, entrypoint in enumerate(items(arch.get("entrypoints"))):
        _check_portable(
            entrypoint.get("invoke"),
            f"/architecture/entrypoints/{position}/invoke",
            findings,
        )
        e2e = entrypoint.get("e2e")
        _check_portable(
            e2e.get("cmd") if is_dict(e2e) else None,
            f"/architecture/entrypoints/{position}/e2e/cmd",
            findings,
        )
    for position, edge in enumerate(items(arch.get("wiring"))):
        for key in ("e2e", "negative"):
            value = edge.get(key)
            _check_portable(
                value.get("cmd") if is_dict(value) else None,
                f"/architecture/wiring/{position}/{key}/cmd",
                findings,
            )


def _portable(command: str) -> bool:
    tokens = command.split()
    if not tokens or tokens[0] != "{python}":
        return False
    if "~" in command:
        return False
    for token in tokens:
        if token.startswith("/") or token.startswith("\\") or re.search(r"[A-Za-z]:[\\/]", token):
            return False
        if ".." in token.split("/"):
            return False
    return True


def _check_portable(command: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not nonempty(command):
        return
    if not _portable(command):
        add(
            findings,
            "E_CMD_NOT_PORTABLE",
            path,
            "命令必须以 {python} 开头，路径用仓库相对 POSIX，不含盘符、绝对路径、~ 或裸 python/pytest",
        )


def _check_forbidden(value: Any, findings: list[dict[str, str]]) -> None:
    if not is_list(value):
        return
    for offset, item in enumerate(value):
        if not _repo_relative(item):
            add(
                findings,
                "E_FORBIDDEN_INVALID",
                f"/forbidden/{offset}",
                "forbidden 只能是仓库相对 POSIX glob（无盘符、无前导 /、无 ..）",
            )


def _repo_relative(value: Any) -> bool:
    if not nonempty(value) or "\\" in value or "~" in value:
        return False
    if value.startswith("/") or re.match(r"[A-Za-z]:", value):
        return False
    return all(part not in ("", ".", "..") for part in value.split("/"))


# ---------------------------------------------------------------- 重开（REQ-74）

#: 重开后允许新增的任务类别。``fix`` 是重开前就有的旧拼写，重开后必须写
#: ``fix-only`` 或 ``repair``，让“这是冻结后的修复”在机器块里可判。
REOPEN_TASK_KINDS = frozenset({"repair", "fix-only"})


@dataclass(frozen=True, slots=True)
class ReopenState:
    """一张图在事件流水里的收口/重开状态快照（按事件顺序，不按 seq 猜）。"""

    closed: bool
    reopened: bool
    closed_revision: int | None
    reopen_count: int
    closed_event: Mapping[str, Any] | None
    reopened_event: Mapping[str, Any] | None


def reopen_state(
    block: Mapping[str, Any], events: Iterable[dict[str, Any]] | None
) -> ReopenState:
    """``drawing.closed`` / ``drawing.reopened`` 的最后一次先后关系。

    只看本图 ``drawing_id`` 的事件；``reopened`` 表示“最近一次收口之后又发生了重开”，
    也就是本图重新取得写权。重开次数用于 REQ-39 的预算（默认 3）。
    """
    drawing_id = block.get("drawing_id") if is_dict(block) else None
    if not is_str(drawing_id):
        return ReopenState(False, False, None, 0, None, None)
    last_close: tuple[int, Mapping[str, Any]] | None = None
    last_reopen: tuple[int, Mapping[str, Any]] | None = None
    reopens = 0
    for index, event in enumerate(events or ()):
        if not is_dict(event):
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("drawing_id") != drawing_id:
            continue
        # 账本事件带 seq；测试/调用方给的事件可能没有 seq，退回列表顺序。
        # 取**最大** order，而不是最后一个元素：列表顺序与 seq 不一致时也要按 seq 判。
        order = event.get("seq") if is_int(event.get("seq")) else index
        if event.get("type") == "drawing.closed":
            if last_close is None or order >= last_close[0]:
                last_close = (order, payload)
        elif event.get("type") == "drawing.reopened":
            if last_reopen is None or order >= last_reopen[0]:
                last_reopen = (order, payload)
            reopens += 1
    reopened = last_reopen is not None and (
        last_close is None or last_reopen[0] > last_close[0]
    )
    revision = last_close[1].get("revision") if last_close is not None else None
    return ReopenState(
        closed=last_close is not None,
        reopened=reopened,
        closed_revision=revision if is_int(revision) else None,
        reopen_count=reopens,
        closed_event=last_close[1] if last_close is not None else None,
        reopened_event=last_reopen[1] if last_reopen is not None else None,
    )


def _task_map(tasks: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for task in items(tasks):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id not in result:
            result[task_id] = task
    return result


def _canonical(value: Any) -> str:
    """字段比较口径：键序无关、数组顺序有关；缺失与 ``null`` 视为同一形状。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _validated_payloads(
    events: Iterable[dict[str, Any]] | None, drawing_id: str, revision: int
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for event in events or ():
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if (
            is_dict(payload)
            and payload.get("drawing_id") == drawing_id
            and payload.get("revision") == revision
        ):
            result.append(payload)
    return result


def _closed_tasks(
    root: str | Path,
    events: Iterable[dict[str, Any]] | None,
    drawing_id: str,
    revision: int | None,
) -> dict[str, dict[str, Any]] | None:
    """收口 revision 的已注册任务表；产物缺失/不可信时返回 ``None``（fail-closed）。

    只认 ``drawings/<id>.rev<rev>.json``，并且字节 ``sha256`` 与 ``drawing_hash`` 都必须
    对得上该 ``(id, rev)`` 的 ``drawing.validated``，不能拿改过的产物当“收口版本”。
    """
    if not is_int(revision):
        return None
    path = Path(root) / "drawings" / f"{drawing_id}.rev{revision}.json"
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return None
    if (
        not is_dict(data)
        or data.get("drawing_id") != drawing_id
        or data.get("revision") != revision
        or not is_str(data.get("drawing_hash"))
    ):
        return None
    digest = sha256_hex(raw)
    payloads = _validated_payloads(events, drawing_id, revision)
    if not any(
        payload.get("json_hash") == digest
        and payload.get("drawing_hash") == data["drawing_hash"]
        for payload in payloads
    ):
        return None
    return _task_map(data.get("tasks"))


def _accepted_task_ids(
    events: Iterable[dict[str, Any]] | None, drawing_id: str
) -> set[str]:
    """已受理任务（``task.accepted``）；缺 ``drawing_id`` 时按 plan_model 的旧口径归本图。"""
    result: set[str] = set()
    for event in events or ():
        if not is_dict(event) or event.get("type") != "task.accepted":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        task_id = payload.get("task_id")
        if not is_str(task_id):
            task_id = (event.get("object") or {}).get("id") if is_dict(event.get("object")) else None
        owner = payload.get("drawing_id")
        if is_str(task_id) and owner in (None, drawing_id):
            result.add(task_id)
    return result


def _authentic_closed_handover(
    root: str | Path,
    events: Iterable[dict[str, Any]] | None,
    drawing_id: str,
    revision: int | None,
) -> list[dict[str, Any]] | None:
    """旧收口事件没有 ``handover`` 快照时，从**已注册正文**补回写权去向。

    只认 ``drawing_hash`` 与该 ``(id, rev)`` 的 ``drawing.validated`` 相符的正文：
    ``drawings/<id>.md``（未升版）或 ``drawings/archive/<id>.rev<rev>.md``（历史快照）。
    两处都拿不到可信正文时返回 ``None``，由调用方 fail-closed。
    """
    if not is_int(revision):
        return None
    payloads = _validated_payloads(events, drawing_id, revision)
    if not payloads:
        return None
    candidates = [
        Path(root) / "drawings" / f"{drawing_id}.md",
        Path(root) / "drawings" / "archive" / f"{drawing_id}.rev{revision}.md",
    ]
    for path in candidates:
        try:
            block, errors = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if block is None or errors:
            continue
        if block.get("drawing_id") != drawing_id or block.get("revision") != revision:
            continue
        try:
            digest = drawing_hash(block)
        except (TypeError, ValueError, KeyError):
            continue
        if not any(payload.get("drawing_hash") == digest for payload in payloads):
            continue
        return [
            {
                "module": entry.module,
                "to_drawing": entry.to_drawing,
                "to_task": entry.to_task,
                "capability_ref": entry.capability_ref,
            }
            for entry in handover_entries(block)
        ]
    return None


def _reclaim_modules(
    block: Mapping[str, Any],
    state: ReopenState,
    events: Iterable[dict[str, Any]] | None,
    root: str | Path,
    drawing_id: str,
) -> tuple[dict[str, Mapping[str, Any]], bool]:
    """收口时已交给别的图/任务的模块 → ``(移交条目, 是否可证)``。

    首选收口事件里的 ``handover`` 快照；旧事件没有快照时只从**已注册正文**补，
    补不到就返回 ``verified=False``，由调用方 fail-closed（不拿本图自述当依据）。
    """
    handed: dict[str, Mapping[str, Any]] = {}
    snapshot = state.closed_event.get("handover") if is_dict(state.closed_event) else None
    source: list[Any]
    if isinstance(snapshot, list):
        source = snapshot
        verified = True
    else:
        historical = _authentic_closed_handover(
            root, events, drawing_id, state.closed_revision
        )
        if historical is None:
            return handed, False
        source = historical
        verified = True
    try:
        registered = registered_ids(root)
    except (OSError, RuntimeError, ValueError):  # pragma: no cover - 防御性
        registered = set()
    for item in source:
        if not is_dict(item):
            continue
        module, target = item.get("module"), item.get("to_drawing")
        # 只有承接图已注册，移交才真的生效（与 ownership 的规则一致）。
        if is_str(module) and is_str(target) and target != drawing_id and target in registered:
            handed.setdefault(module, item)
    return handed, verified


def _approved_reclaims(
    events: Iterable[dict[str, Any]] | None, drawing_id: str, revision: int | None
) -> set[str]:
    """账本里为“收回已移交模块”发出的 operator 批准（``operator.override``）。

    形状：``payload.scope = {drawing_id, module[, revision]}``，且 ``reason`` /
    ``capability_ref`` 非空。只认**最近一次重开之后**的批准（之前的批准已用掉/过期）。
    图内自述的 ``capability_ref`` 不是批准事实，只有账本事件才是。
    """
    events = list(events or ())
    reopen_order: int | None = None
    for index, event in enumerate(events):
        if not is_dict(event) or event.get("type") != "drawing.reopened":
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("drawing_id") != drawing_id:
            continue
        order = event.get("seq") if is_int(event.get("seq")) else index
        reopen_order = order if reopen_order is None else max(reopen_order, order)
    approved: set[str] = set()
    for index, event in enumerate(events):
        if not is_dict(event) or event.get("type") != "operator.override":
            continue
        order = event.get("seq") if is_int(event.get("seq")) else index
        if reopen_order is not None and order <= reopen_order:
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        scope = payload.get("scope")
        if not is_dict(scope) or scope.get("drawing_id") != drawing_id:
            continue
        scoped_revision = scope.get("revision")
        if is_int(scoped_revision) and scoped_revision != revision:
            continue
        module = scope.get("module")
        if not is_str(module) or not module.strip():
            continue
        if not is_str(payload.get("reason")) or not payload["reason"].strip():
            continue
        if not is_str(payload.get("capability_ref")) or not payload["capability_ref"].strip():
            continue
        approved.add(module)
    return approved


def _check_reclaim(
    block: Mapping[str, Any],
    findings: list[dict[str, str]],
    state: ReopenState,
    events: Iterable[dict[str, Any]] | None,
    root: str | Path,
) -> None:
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    handed, verified = _reclaim_modules(block, state, events, root, drawing_id)
    modules = modules_of(dict(block))
    if not verified:
        if modules:
            add(
                findings,
                "E_REOPEN_OWNER_RECLAIM",
                "/handover",
                "收口事件没有写权去向快照，且找不到该收口 revision 的可信正文；"
                "无法证明重开后没有抢回已交模块。先补 handover 快照或写 operator 新移交记录",
            )
        return
    if not handed:
        return
    current = handover_entries(dict(block))
    by_module: dict[str, list[Any]] = {}
    for entry in current:
        by_module.setdefault(entry.module, []).append(entry)
    approved = _approved_reclaims(events, drawing_id, state.closed_revision)
    for module in sorted(modules):
        if module not in handed:
            continue
        target = handed[module].get("to_drawing")
        # handover_map 的口径是“同一模块后写的覆盖先写的”：只看最后一条生效条目。
        entries = by_module.get(module, [])
        effective = entries[-1] if entries else None
        if effective is not None and effective.to_drawing != drawing_id:
            # 仍把写权留在别的图（无论承接图是谁）就不是抢回。
            continue
        # 显式收回必须两件齐：账本里的 operator 批准 + 指回本图的新 handover。
        if effective is not None and module in approved:
            continue
        add(
            findings,
            "E_REOPEN_OWNER_RECLAIM",
            f"/architecture/modules/{module}",
            f"模块 {module} 已移交给 {target}，重开的图不能直接抢回；"
            "要收回必须写新的 handover（to_drawing=本图）并留一条 "
            "operator.override（scope={drawing_id, module}，含 reason/capability_ref）",
        )


def check_reopen(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    events: Iterable[dict[str, Any]] | None = None,
    root: str | Path = ".",
) -> None:
    """REQ-74 的重开后写权边界：repair/fix-only、已受理不可改、不抢回已交模块。

    ``events`` 为 ``None`` 时整段不判（调用方没有可核验的账本事实）。``root`` 只用于
    读收口 revision 的已注册产物与 ``handover``；不看进程 cwd。
    """
    if events is None:
        return
    state = reopen_state(block, events)
    if not state.reopened:
        return
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    previous = _closed_tasks(root, events, drawing_id, state.closed_revision)
    accepted = _accepted_task_ids(events, drawing_id)
    current = _task_map(block.get("tasks"))
    if previous is None:
        add(
            findings,
            "E_REOPEN_ACCEPTED_CHANGED",
            "/tasks",
            f"读不到收口版本 {drawing_id} rev{state.closed_revision} 的已注册产物，"
            "无法证明重开后没有改写已受理任务",
        )
    else:
        for task_id in sorted(accepted):
            if task_id not in current:
                add(
                    findings,
                    "E_REOPEN_ACCEPTED_CHANGED",
                    "/tasks",
                    f"已受理任务 {task_id} 在重开后的图纸里被删掉；已受理任务不能删",
                )
        positions = {
            task.get("task_id"): position
            for position, task in enumerate(items(block.get("tasks")))
            if is_str(task.get("task_id"))
        }
        for task_id, task in current.items():
            position = positions.get(task_id)
            if task_id not in previous:
                kind = task.get("kind")
                if kind not in REOPEN_TASK_KINDS:
                    add(
                        findings,
                        "E_REOPEN_TASK_KIND",
                        f"/tasks/{position}/kind",
                        f"重开后新增任务 {task_id} 的 kind={kind!r}；"
                        "重开只允许加 repair / fix-only 任务",
                    )
                continue
            if task_id not in accepted:
                continue
            previous_task = previous[task_id]
            changed = sorted(
                key
                for key in set(previous_task) | set(task)
                if _canonical(previous_task.get(key)) != _canonical(task.get(key))
            )
            if changed:
                add(
                    findings,
                    "E_REOPEN_ACCEPTED_CHANGED",
                    f"/tasks/{position}",
                    f"已受理任务 {task_id} 的 {' / '.join(changed)} 与收口版本不同；"
                    "重开后被受理任务整体冻结（traces/断言/步骤/交付物都不能改）",
                )
    _check_reclaim(block, findings, state, events, root)

