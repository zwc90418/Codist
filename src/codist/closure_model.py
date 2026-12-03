"""收口判据（DRW-0003/T02 D-01）：L0 覆盖闭包、L1 执行闭包与证据摘要。

本模块是 domain 层纯函数：不读文件、不跑子进程、不取墙钟；输入由 io 层
（``codist.closure``）收集后传入。判据只有两向：

- **L0** 只判“里程碑 REQ 被已注册图的 ``scope.req_refs`` 覆盖、AC 被某个已注册
  任务的 ``traces.ac_refs`` 认领”。不判反向（单图 scope ⊆ 里程碑 REQ 集归
  REQ-65），也不判证据内容对不对。
- **L1** 只判“图上声明的证据能不能跑出期望退出码”。任务证据按
  ``done_when.evidence`` 找同 id 的 ``step.run{cmd,expect_exit}``；AC 证据按
  ``verify.kind`` 分三路：``command`` 比对退出码、``file`` 判路径与包含串、
  ``manual`` 只认人工记录或 ``ac_deferred``。

``deferred`` / ``ac_deferred`` 计入覆盖但记 ``deferred``，绝不计已验证；没有记录
就是缺口。红转绿控制（M1 修前 ``expect_exit=1``、修后实际 0）只有在**同一任务的
同一条命令**上存在 ``expect_exit=0`` 的配对证据时才放行，并记 ``pair_id``；没有
配对的非零期望仍严格相等（``expect_exit=2`` 的夹具负例就是这种）。
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterable, Mapping, Sequence

from . import closure_policy, gate_pairing
from .canonical import canonical_bytes, sha256_hex
from .codes import finding

E_MILESTONE_NOT_READY = "E_MILESTONE_NOT_READY"
#: AC-141 的拒绝码：``verify`` 的形状/边界不合法，属于已登记的 PRD 语义码。
E_AC_UNVERIFIABLE = "E_AC_UNVERIFIABLE"
#: ``manual`` 必须写清的三个字段：为什么机器判不了 / 谁判 / 何时判（到期）。
MANUAL_POLICY_FIELDS: tuple[str, ...] = ("why", "judge", "due")
#: AC-141 的三条契约规则名（R1 棘轮基线的 ``rule`` 闭集，见
#: :mod:`codist.prd_contract_baseline`）。判据在这里产出规则名，基线模块只消费
#: 它——基线不靠解析中文 message 反推规则。
RULE_MANUAL_FIELDS = "manual_fields"
RULE_TWO_CRITERIA = "two_criteria"
RULE_READONLY_COMMAND = "readonly_command"
MANUAL_POLICY_LABELS: dict[str, str] = {
    "why": "为什么机器判不了",
    "judge": "谁判",
    "due": "何时判/到期",
}
#: criterion 里点名的 unittest 目标；同一个 ``command`` 验收点名两个以上目标时，
#: 一条命令实际只能跑其中一个，等于让一条命令承载两个判据（AC-141/c1）。
_TEST_TARGET = re.compile(r"tests\.[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*")
#: AC-141/c1 的“两个判据”文字标记：一条 criterion 同时出现“合法通过”与“非法拒绝”
#: 的措辞时，即使只点名一个测试入口，也已经是两个判据（一个测试方法内部可以同时
#: 断言正反两面，但 contract 要求每个判据各自有 case 与退出码）。
_POSITIVE_MARKERS: tuple[str, ...] = ("通过", "成功", "合法", "放行")
_NEGATIVE_MARKERS: tuple[str, ...] = (
    "不通过", "未通过", "不合法", "拒绝", "被拒", "失败", "非法",
)
#: AC-141/c4：已登记为只读的 CLI 入口。key 是模块，value 是允许的子命令集合；
#: ``None`` 表示该模块全部子命令只读。**未登记 = 无法证明只读 → 拒（fail-closed）**，
#: 不再用“没命中写 token”当放行理由。只读是能力表，不是关键词猜测。
_READONLY_CLI: dict[str, frozenset[str] | None] = {
    "codist.doctor": None,
    "codist.next": None,
    "codist.evaluate": None,
    "codist.portability": frozenset({"check"}),
    "codist.flow": frozenset({"check"}),
    "codist.sources": frozenset({"check", "index"}),
    "codist.milestones": frozenset({"check", "propose"}),
    "codist.prd": frozenset({"check"}),
    "codist.ledger": frozenset({"verify"}),
    "codist.drawing": frozenset({"check", "audit", "registry"}),
    "codist.arch": frozenset({"check", "rebuild"}),
    "codist.review_debt": frozenset({"check"}),
    "codist.prd_revision": frozenset({"scan"}),
    "codist.claims": frozenset({"check"}),
    "codist.scope_drift": frozenset({"check"}),
    "codist.impact": frozenset({"status", "diff", "check", "prd-candidates"}),
}


def _criterion_markers(criterion: str) -> tuple[list[str], list[str]]:
    """把 criterion 拆成正/反标记；先去掉否定词组，避免“不通过”同时命中“通过”。

    “输入校验不通过”只有一个否定结论，不能因为子串里有“通过”就被判成两个判据。
    否定词组按长度倒序移除（``不通过`` 先于 ``通过``、``不合法`` 先于 ``合法``），
    剩余文本里再找正向标记。
    """
    remaining = criterion
    negative: list[str] = []
    for word in sorted(_NEGATIVE_MARKERS, key=len, reverse=True):
        if word in remaining:
            negative.append(word)
            remaining = remaining.replace(word, " ")
    positive = [word for word in _POSITIVE_MARKERS if word in remaining]
    return positive, negative


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _items(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _unique(values: Iterable[Any]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if isinstance(value, str) and value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _gap(level: str, subject: str, detail: str) -> dict[str, Any]:
    return {"level": level, "gap": True, "code": E_MILESTONE_NOT_READY,
            "subject": subject, "detail": detail}


def unreachable_ac_gaps(items: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """AC 严格门（REQ-64）：注册侧只报 warning，收口侧是 block 并点名 AC。

    ``items`` 由 io 层的 ``prd_consistency.unreachable_acs`` 收集（AC 的
    ``verify.cmd`` 解析不到模块或测试文件）；本函数只做投影，不读盘。
    """
    return [
        {"level": "L1", "gap": True, "code": "E_AC_UNREACHABLE",
         "subject": _text(item.get("ac_id")), "detail": _text(item.get("message"))}
        for item in items if isinstance(item, Mapping)
    ]


def _self_skipped(level: str, subject: str) -> dict[str, Any]:
    """自指证据（``codist.closure`` 自己）**必须**是缺口，不许静默放行（codex P1）。

    "没跑"不能等于"跑过且通过"：closure 的 M1/M2 证据里若含 ``closure check/confirm``，
    这条收据就不可复跑；正确的补救是改图纸的证据（去掉自指）或显式例外合同，
    不是把 gap 设 False。这里保留 ``self_skipped`` 标记，供投影与人工定位。
    """
    return {"level": level, "gap": True, "self_skipped": True, "subject": subject,
            "code": E_MILESTONE_NOT_READY,
            "detail": f"{subject} 是自指命令（closure 不能复跑自己），未执行；不得当作已验证"}


def _deferred(level: str, subject: str, entry: Mapping[str, Any], kind: str) -> dict[str, Any]:
    return {
        "level": level, "gap": False, "deferred": True, "kind": kind,
        "subject": subject, "owner": entry.get("owner"),
        "due_milestone": entry.get("due_milestone"),
        "destination": entry.get("destination"),
        "detail": f"{subject} 由 {kind}_deferred 计入覆盖，未验证",
    }


def _sort(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(findings, key=lambda item: (
        str(item.get("level")), 0 if item.get("gap") else 1,
        str(item.get("subject")), str(item.get("detail")),
    ))


def milestone_reqs(plan: Mapping[str, Any]) -> tuple[str, list[str]]:
    """从 plan 视图取里程碑 id 与它的 REQ 列表（有序、去重）。"""
    milestone = _text(plan.get("milestone"))
    mapping = plan.get("requirement_milestone")
    if not milestone:
        raise ValueError("plan 缺少 milestone")
    if not isinstance(mapping, dict):
        raise ValueError("plan 缺少 requirement_milestone")
    reqs = sorted(
        req for req, assigned in mapping.items()
        if isinstance(req, str) and assigned == milestone
    )
    return milestone, reqs


def milestone_acs(prd: Mapping[str, Any], req_ids: Sequence[str]) -> tuple[list[str], list[str]]:
    """返回 (缺 REQ 列表, 里程碑 AC 列表)；AC 按 PRD 的 acceptance 顺序去重。"""
    requirements = {
        item.get("req_id"): item for item in _items(prd.get("requirements"))
        if isinstance(item, dict) and isinstance(item.get("req_id"), str)
    }
    missing = [req for req in req_ids if req not in requirements]
    acs: list[str] = []
    for req in req_ids:
        node = requirements.get(req)
        if node is None:
            continue
        acs.extend(ac for ac in _items(node.get("acceptance")) if isinstance(ac, str))
    return missing, _unique(acs)


def _drawing_req_refs(drawings: Sequence[Mapping[str, Any]]) -> set[str]:
    result: set[str] = set()
    for block in drawings:
        scope = block.get("scope")
        values = scope.get("req_refs") if isinstance(scope, Mapping) else None
        result.update(value for value in _items(values) if isinstance(value, str))
    return result


def _task_ac_refs(drawings: Sequence[Mapping[str, Any]]) -> set[str]:
    result: set[str] = set()
    for block in drawings:
        for task in _items(block.get("tasks")):
            traces = task.get("traces") if isinstance(task, Mapping) else None
            values = traces.get("ac_refs") if isinstance(traces, Mapping) else None
            result.update(value for value in _items(values) if isinstance(value, str))
    return result


def deferred_index(deferred: Mapping[str, Any], field: str, key: str) -> dict[str, Any]:
    """``deferred[]``/``ac_deferred[]`` → 条目索引；同一条目可覆盖多个 REQ。"""
    index: dict[str, Any] = {}
    for entry in _items(deferred.get(field)):
        if not isinstance(entry, Mapping):
            continue
        value = entry.get(key)
        values = [value] if isinstance(value, str) else _items(value)
        for item in values:
            if isinstance(item, str):
                index.setdefault(item, entry)
    return index


def l0_closure(
    plan: Mapping[str, Any],
    prd: Mapping[str, Any],
    drawings: Sequence[Mapping[str, Any]],
    deferred: Mapping[str, Any],
) -> list[dict[str, Any]]:
    """L0 覆盖闭包。``plan`` 形如 ``{"milestone": "M1", "requirement_milestone": {...}}``。"""
    milestone, req_ids = milestone_reqs(plan)
    findings: list[dict[str, Any]] = []
    if not req_ids:
        findings.append(_gap("L0", milestone, f"里程碑 {milestone} 在 plan 里没有任何 REQ"))
    missing, ac_ids = milestone_acs(prd, req_ids)
    for req in missing:
        findings.append(_gap("L0", req, f"{req} 不在 PRD 机器块里"))
    covered_reqs = _drawing_req_refs(drawings)
    covered_acs = _task_ac_refs(drawings)
    deferred_reqs = deferred_index(deferred, "deferred", "req_refs")
    deferred_acs = deferred_index(deferred, "ac_deferred", "ac_id")
    for req in req_ids:
        if req in covered_reqs:
            continue
        entry = deferred_reqs.get(req)
        if entry is not None:
            findings.append(_deferred("L0", req, entry, "req"))
        elif req not in missing:
            findings.append(_gap(
                "L0", req, f"{req} 没有被任何已注册图的 scope.req_refs 覆盖"))
    for ac in ac_ids:
        if ac in covered_acs:
            continue
        entry = deferred_acs.get(ac)
        if entry is not None:
            findings.append(_deferred("L0", ac, entry, "ac"))
        else:
            findings.append(_gap(
                "L0", ac, f"{ac} 没有被任何已注册图的任务 traces.ac_refs 认领"))
    return _sort(findings)


def _task_key(drawing: Any, task: Any, evidence_id: Any) -> str:
    return f"{_text(drawing)}/{_text(task)}/{_text(evidence_id)}"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _task_findings(
    task: Mapping[str, Any],
    results: Mapping[str, Any],
    findings: list[dict[str, Any]],
    *, policy_id: str = closure_policy.CURRENT_POLICY_ID, basis: Mapping[str, Any] | None = None, ctx: tuple[Any, ...] | None = None,
) -> None:
    closure_policy.resolve_policy(policy_id)
    drawing, task_id = task.get("drawing"), task.get("task")
    evidence = [item for item in _items(task.get("evidence")) if isinstance(item, Mapping)]
    label = f"{_text(drawing)}/{_text(task_id)}"
    if not evidence:
        findings.append(_gap("L1", label, f"{label} 没有 done_when.evidence"))
        return
    for step_id in _items(task.get("duplicate_step_ids")):
        findings.append(_gap("L1", f"{label}/{step_id}", f"step.run.id 重复：{step_id}"))
    ids = [_text(item.get("id")) for item in evidence]
    for duplicate in sorted({value for value in ids if ids.count(value) > 1}):
        findings.append(_gap("L1", f"{label}/{duplicate}", f"证据 id 重复：{duplicate}"))
    evaluated_reds: set[str] = set()
    for item in evidence:
        evidence_id = _text(item.get("id"))
        subject = f"{label}/{evidence_id}"
        cmd, expect = _text(item.get("cmd")), item.get("expect_exit")
        if not cmd or not _is_int(expect):
            findings.append(_gap(
                "L1", subject, f"{subject} 缺少 step.run 或命令/expect_exit 为空"))
            continue
        result = results.get(_task_key(drawing, task_id, evidence_id))
        if isinstance(result, Mapping) and result.get("self_skipped"):
            findings.append(_self_skipped("L1", subject))
            continue
        actual = result.get("actual_exit") if isinstance(result, Mapping) else None
        if isinstance(result, Mapping) and result.get("isolation_violation"):
            findings.append(_gap("L1", subject, _text(result.get("actual_code"))))
        elif not _is_int(actual):
            findings.append(_gap("L1", subject, f"{subject} 未执行或执行失败（无退出码）"))
        elif (policy_id == closure_policy.CURRENT_POLICY_ID and item.get("intent") == "red" and not _text(item.get("expect_code"))) or (expect != 0 and actual == 0):
            evaluated_reds.add(evidence_id)
            findings.append(gate_pairing.evaluate_red_flip(
                policy_id, item, evidence, task=task, subject=subject, actual=actual, basis=basis, task_results=results, ctx=ctx))
        elif actual == expect:
            expected_code = _text(item.get("expect_code"))
            actual_code = _text(result.get("actual_code")) if isinstance(result, Mapping) else ""
            if expected_code and actual_code != expected_code:
                findings.append(_gap("L1", subject, f"{subject} 的 stderr 首行码是 {actual_code!r}，声明 expect_code={expected_code!r}；REQ-75 要求码也相等"))
            elif is_narrow_green(cmd, expect, expected_code) and (result.get("runner_passed") is False or (policy_id == closure_policy.CURRENT_POLICY_ID and result.get("runner_passed") is not True)):
                findings.append(_gap("L1", subject, f"{subject} 的精确单例测试未产出有效 runner 通过摘要（拒绝 skip/空输出/多用例汇总假绿）"))
        else:
            findings.append(_gap("L1", subject, f"{subject} 实际退出 {actual}，期望 {expect}"))
    gate_pairing.check_pinned_red_refs(policy_id, task, basis, evaluated_reds, findings)


def is_narrow_green(cmd: Any, expect: Any, expect_code: Any) -> bool:
    return _is_int(expect) and expect == 0 and not _text(expect_code) and gate_pairing.narrow_assertion_key(cmd) is not None
def command_passed(result: Any, expect: Any, expect_code: Any, *, cmd: Any = None, strict_narrow: bool = True) -> bool:
    if not (isinstance(result, Mapping) and not result.get("self_skipped") and not result.get("isolation_violation")
            and not result.get("timeout") and _is_int(expect) and _is_int(actual := result.get("actual_exit"))
            and actual == expect and (not _text(expect_code) or result.get("actual_code") == _text(expect_code))):
        return False
    if not is_narrow_green(cmd, expect, expect_code): return True
    return result.get("runner_passed") is True if strict_narrow else result.get("runner_passed") is not False


def case_results(ac: Mapping[str, Any], result: Any) -> dict[str, Any]:
    """REQ-116：声明与执行事实 → 按声明顺序输出收据与缺口，不执行命令。

    result 含 setup 收据列表及按 ID 索引的 case 收据。setup 任一条失败则全部 case
    记为未执行；否则逐条判定。延期的验收由调用方先拦下。
    """
    ac_id = _text(ac.get("ac_id"))
    setup = [step for step in _items(ac.get("setup")) if isinstance(step, str)]
    cases = [case for case in _items(ac.get("cases")) if isinstance(case, Mapping)]
    raw = result if isinstance(result, Mapping) else {}
    setup_raw = _items(raw.get("setup"))
    case_raw = raw.get("cases") if isinstance(raw.get("cases"), Mapping) else {}

    entries: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    failed_setup: str | None = None
    for index, cmd in enumerate(setup):
        executed = setup_raw[index] if index < len(setup_raw) else None
        executed = executed if isinstance(executed, Mapping) else None
        actual = executed.get("actual_exit") if executed is not None else None
        ok = command_passed(executed, 0, None, cmd=cmd)
        entries.append({
            "kind": "setup", "scope": "ac", "ac": ac_id, "id": f"{ac_id}/setup#{index + 1}", "cmd": cmd, "expect_exit": 0,
            "actual_exit": actual, "executed": _is_int(actual), "ok": ok,
            "actual_code": executed.get("actual_code") if executed is not None else None,
            "output_sha256": executed.get("output_sha256") if executed is not None else None,
            "raw_output_sha256": (executed or {}).get("raw_output_sha256"), "timeout": bool((executed or {}).get("timeout")),
        })
        if not ok:
            failed_setup = f"{ac_id}/setup#{index + 1}"
            reason = (f"{failed_setup} 的精确单例测试未产出有效 runner 通过摘要；setup 失败，一条 case 都不执行，{ac_id} 不通过"
                      if _is_int(actual) and actual == 0 and not (executed or {}).get("isolation_violation")
                      else f"{failed_setup} 实际退出 {actual!r}，期望 0；setup 失败，一条 case 都不执行，{ac_id} 不通过")
            findings.append(_gap("L1", failed_setup, reason))
            break

    blocked = failed_setup is not None
    unexecuted: list[str] = []
    for position, case in enumerate(cases):
        case_id = _text(case.get("id"))
        name = case_id or f"#{position + 1}"
        label = f"{ac_id}/{name}"
        cmd, expect = _text(case.get("cmd")), case.get("expect_exit")
        executed = case_raw.get(case_id) if case_id else None
        executed = executed if isinstance(executed, Mapping) else {}
        actual, actual_code = executed.get("actual_exit"), _text(executed.get("actual_code"))
        ran = _is_int(actual)
        violation = bool(executed.get("isolation_violation"))
        expected_code = _text(case.get("expect_code"))
        ok = not blocked and command_passed(executed, expect, expected_code or None, cmd=cmd)
        entries.append({
            "kind": "case", "scope": "ac", "ac": ac_id, "id": label, "cmd": cmd, "expect_exit": expect, "expect_code": case.get("expect_code"),
            "actual_exit": actual, "actual_code": executed.get("actual_code"), "executed": (not blocked) and ran, "ok": ok,
            "output_sha256": executed.get("output_sha256"), "raw_output_sha256": executed.get("raw_output_sha256"), "timeout": bool(executed.get("timeout")),
        })
        if not case.get("expect_code"): entries[-1]["code_undeclared"] = True
        if blocked: unexecuted.append(name); continue
        if not _is_int(expect): findings.append(_gap("L1", label, f"{label} 的 expect_exit 不是整数，无法判定；{ac_id} 不通过"))
        elif not _is_int(actual): findings.append(_gap("L1", label, f"case {name} 未执行或结果缺失（无退出码）；{ac_id} 不通过，不得默认算过"))
        elif violation: findings.append(_gap("L1", label, actual_code))
        elif actual != expect: findings.append(_gap("L1", label, f"case {name} 实际退出 {actual}，期望 {expect}；{ac_id} 不通过"))
        elif expected_code and actual_code != expected_code: findings.append(_gap("L1", label, f"case {name} 的 stderr 首行码是 {actual_code!r}，声明 expect_code={expected_code!r}；{ac_id} 不通过"))
        elif not ok: findings.append(_gap("L1", label, f"case {name} 的精确单例测试未产出有效 runner 通过摘要（拒绝 skip/空输出/缺字段假绿）；{ac_id} 不通过"))

    if blocked:
        findings.append(_gap(
            "L1", f"{ac_id}/cases",
            f"setup 失败：{'、'.join(unexecuted) or '无'} 一条 case 都没有执行；{ac_id} 不通过"))
    elif not cases:
        findings.append(_gap("L1", ac_id, f"{ac_id} 的 cases 声明为空，无法逐条执行"))
    return {"entries": entries, "findings": findings}


def _policy_finding(rule: str, path: str, message: str) -> dict[str, Any]:
    """构造一条 AC-141 policy finding，并带上稳定的 ``rule`` 名。

    ``rule`` 是 R1 棘轮基线匹配 ``(ac_id, rule)`` 的唯一依据：它由判据自己产出，
    基线模块不解析 message 文本。finding 的四个契约字段不变，``rule`` 是附加的
    机器定位信息。
    """
    item = finding(E_AC_UNVERIFIABLE, path, message)
    item["rule"] = rule
    return item


def _policy_ac(
    ac: Mapping[str, Any],
) -> tuple[str, str, Mapping[str, Any]]:
    """取 ``(ac_id, criterion, verify)``；也接受直接传 ``verify`` 字典。"""
    if not isinstance(ac, Mapping):
        return "", "", {}
    verify = ac.get("verify")
    criterion = _text(ac.get("criterion"))
    if isinstance(verify, Mapping):
        return _text(ac.get("ac_id")), criterion, verify
    if "kind" in ac:
        return _text(ac.get("ac_id")), criterion, ac
    return _text(ac.get("ac_id")), criterion, {}


def _abbreviated(args: list[str], full: str) -> bool:
    """argparse 允许长选项缩写；只读判定不猜缩写，缩写一律按“判不了”拒。"""
    return any(
        token.split("=", 1)[0].startswith("--")
        and token.split("=", 1)[0] != full
        and full.startswith(token.split("=", 1)[0])
        for token in args
    )


def _readonly_violation(cmd: str) -> str | None:
    """AC-141/c4：返回“不能证明只读”的具体原因；只读命令返回 ``None``。

    判定是**只读能力表**，不是写 token 黑名单：``unittest`` 与
    :data:`_READONLY_CLI` 登记的模块/子命令才放行；其余（含 argparse 缩写、
    ``-c`` 任意代码、未登记模块）一律按 fail-closed 拒。显式只读开关：
    ``plan --check``、``drawing check --stage list``（取最后一个
    ``--stage``/``--stage=``）、``drawing registry rebuild --check``、
    ``arch rebuild --dry-run``、``review render --check``。
    """
    tokens = cmd.split()
    if len(tokens) < 3 or tokens[0] != "{python}" or tokens[1] != "-m":
        return "命令不是 {python} -m <module> … 形式，无法证明只读"
    module = tokens[2]
    args = tokens[3:]
    if module == "codist" and args and not args[0].startswith("-"):
        module = f"codist.{args[0]}"
        args = args[1:]
    if module == "unittest":
        return None
    if module == "codist":
        if args in (["--help"], ["-h"]):
            return None
        return "codist（未登记为只读入口）"
    if module not in _READONLY_CLI:
        return f"{module}（未登记为只读入口）"
    allowed = _READONLY_CLI[module]
    subcommand = args[0] if args and not args[0].startswith("-") else ""
    if allowed is not None and subcommand not in allowed:
        return f"{module} {subcommand or '（无子命令）'}（未登记为只读入口）"
    if module == "codist.drawing" and subcommand == "check":
        if _abbreviated(args, "--stage"):
            return "codist.drawing check（--stage 缩写不可判）"
        stage = None
        for position, token in enumerate(args):
            if token == "--stage" and position + 1 < len(args):
                stage = args[position + 1]
            elif token.startswith("--stage="):
                stage = token.split("=", 1)[1]
        if stage != "list":
            return "codist.drawing check（缺 --stage list）"
    if module == "codist.drawing" and subcommand == "registry":
        if _abbreviated(args, "--check"):
            return "codist.drawing registry rebuild（--check 缩写不可判）"
        action = args[1] if len(args) > 1 and not args[1].startswith("-") else ""
        if action != "rebuild":
            return "codist.drawing registry（只登记 rebuild --check）"
        if "--check" not in args:
            return "codist.drawing registry rebuild（缺 --check）"
    if module == "codist.arch" and subcommand == "rebuild":
        if _abbreviated(args, "--dry-run"):
            return "codist.arch rebuild（--dry-run 缩写不可判）"
        if "--dry-run" not in args:
            return "codist.arch rebuild（缺 --dry-run）"
    if module == "codist.review" and subcommand == "render":
        if _abbreviated(args, "--check"):
            return "codist.review render（--check 缩写不可判）"
        if "--check" not in args:
            return "codist.review render（缺 --check）"
    return None


def _two_criteria_findings(
    ac_id: str, criterion: str, verify: Mapping[str, Any], path: str
) -> list[dict[str, Any]]:
    """AC-141/c1：一条命令承载「合法通过 + 非法拒绝」两个判据时拒绝并点名。

    机器可证的形式（不是语义理解，是契约可核的结构）：

    - ``kind=command`` 的 criterion 点名了两个以上不同的 ``tests.…`` 目标，但
      ``verify`` 只有一条命令：这条命令最多只能跑其中一个目标，另一个判据没有
      执行入口；
    - ``kind=command`` 的 criterion 同时出现“合法通过”与“非法拒绝”的措辞：即使
      只点名一个测试入口，这也是两个判据；一个测试方法内部可以同时断言正反两面，
      但契约要求每个判据各自有 case 与退出码；
    - ``kind=cases`` 里同一条 ``cmd`` 同时被声明成 ``expect_exit=0``（合法通过）
      与 ``expect_exit≠0``（非法拒绝）：同一个命令被要求同时给出两种结论。

    两层都点名 AC、命令/目标与 case 编号，避免只报“有一条验收不合法”。
    """
    label = ac_id or "该验收"
    findings: list[dict[str, Any]] = []
    kind = _text(verify.get("kind"))
    if kind == "command":
        targets = _unique(_TEST_TARGET.findall(criterion))
        positive, negative = _criterion_markers(criterion)
        if len(targets) >= 2:
            findings.append(_policy_finding(
                RULE_TWO_CRITERIA,
                f"{path}/cmd",
                f"{label} 是单条 command 验收，但 criterion 点名了两个以上不同的测试目标"
                f"（{'、'.join(targets)}）；一条命令只能承载单条只读判据。"
                "要同时判「合法通过」与「非法拒绝」，请改用 cases：每条 case 一条命令、"
                "各自有 id 与 expect_exit",
            ))
        elif positive and negative:
            findings.append(_policy_finding(
                RULE_TWO_CRITERIA,
                f"{path}/cmd",
                f"{label} 是单条 command 验收，但 criterion 同时写了"
                f"「合法通过」（{'、'.join(positive)}）与「非法拒绝」（{'、'.join(negative)}）"
                "两个判据；一条命令只能承载单条只读判据。"
                "要同时判正反两面，请改用 cases：每条 case 一条命令、各自有 id 与 expect_exit",
            ))
        return findings
    if kind != "cases":
        return findings
    groups: dict[str, list[tuple[int, str, Any]]] = {}
    for index, case in enumerate(_items(verify.get("cases"))):
        if not isinstance(case, Mapping):
            continue
        cmd = _text(case.get("cmd"))
        if not cmd:
            continue
        groups.setdefault(cmd, []).append(
            (index, _text(case.get("id")), case.get("expect_exit"))
        )
    for cmd, entries in groups.items():
        passed = [entry for entry in entries if entry[2] == 0]
        rejected = [
            entry for entry in entries if _is_int(entry[2]) and entry[2] != 0
        ]
        if not (passed and rejected):
            continue
        names = "、".join(name or f"#{index + 1}" for index, name, _ in entries)
        expectations = "、".join(
            f"{name or '#' + str(index + 1)}={value!r}"
            for index, name, value in entries
        )
        findings.append(_policy_finding(
            RULE_TWO_CRITERIA,
            f"{path}/cases/{rejected[0][0]}/cmd",
            f"{label} 的 case {names} 共用同一条命令 {cmd!r}，同时承载"
            f"「合法通过」（expect 0）与「非法拒绝」（expect {rejected[0][2]!r}）"
            f"两个判据（{expectations}）；一条命令只能承载单条只读判据，"
            "请拆成两条独立命令，或让每个判据各有一条自己的 case",
        ))
    return findings


def _manual_policy_findings(
    ac_id: str, verify: Mapping[str, Any], path: str
) -> list[dict[str, Any]]:
    """AC-141/c2–c3：manual 缺 why / judge / due 逐项拒绝并点名。"""
    label = ac_id or "该验收"
    findings: list[dict[str, Any]] = []
    for field in MANUAL_POLICY_FIELDS:
        value = verify.get(field)
        if isinstance(value, str) and value.strip():
            continue
        findings.append(_policy_finding(
            RULE_MANUAL_FIELDS,
            f"{path}/{field}",
            f"{label} 的 manual 验收缺 {field}（{MANUAL_POLICY_LABELS[field]}）；"
            "manual 只用于机器判不了、且写明为什么判不了（why）、谁判（judge）、"
            "何时判/到期（due）的条目。给不出这三项就改成可执行的 command 或 cases",
        ))
    return findings


def _readonly_findings(
    ac_id: str, verify: Mapping[str, Any], path: str
) -> list[dict[str, Any]]:
    """AC-141/c4：``command`` 只承载单条**只读**判据；写操作一律拒并点名 token。"""
    cmd = _text(verify.get("cmd"))
    if not cmd:
        return []  # 缺 cmd 由 prd_checks 的形状检查报，不在这里重复
    token = _readonly_violation(cmd)
    if token is None:
        return []
    label = ac_id or "该验收"
    return [_policy_finding(
        RULE_READONLY_COMMAND,
        f"{path}/cmd",
        f"{label} 的 command 不能证明只读：{token}（{cmd!r}）；"
        "command 只承载单条只读判据。把写操作/未登记入口放进 setup 或夹具，"
        "验收命令改成 verify/check/list 这类已登记只读命令",
    )]


def case_and_manual_policy(
    ac: Mapping[str, Any], path: str = "/verify"
) -> list[dict[str, Any]]:
    """AC-141 的 command / manual 边界：纯判定，不读盘、不跑命令、不取墙钟。

    ``ac`` 是 PRD 的验收条目（``{ac_id, criterion, verify}``），也接受直接传
    ``verify`` 字典。返回 PRD finding 列表：空列表即通过。

    - c1 一条命令承载两个判据（合法通过 + 非法拒绝）→ 拒并点名是哪条
      （见 :func:`_two_criteria_findings` 的两种机器可证形式）；
    - c2 ``manual`` 缺 ``why`` → 拒；
    - c3 ``manual`` 缺 ``judge`` 或 ``due`` → 逐项拒；
    - c4 只承载单条只读判据的 ``command`` → 通过；未登记为只读的入口或写操作
      → 拒（见 :func:`_readonly_violation`；可移植性仍归 ``prd_checks``）；
    - c5 ``why`` / ``judge`` / ``due`` 齐全的 ``manual`` → 通过。

    判定只有一份：``prd_schema.check_cases_contract`` 在 ``prd check`` 的每次
    遍历里调用本函数，测试与生产走同一条路径；这里不做“存量 AC 豁免/降级”。
    """
    ac_id, criterion, verify = _policy_ac(ac)
    if not verify:
        return []
    findings = _two_criteria_findings(ac_id, criterion, verify, path)
    kind = _text(verify.get("kind"))
    if kind == "command":
        findings.extend(_readonly_findings(ac_id, verify, path))
    if kind == "manual":
        findings.extend(_manual_policy_findings(ac_id, verify, path))
    return findings


def _ac_findings(
    ac: Mapping[str, Any],
    results: Mapping[str, Any],
    findings: list[dict[str, Any]],
) -> None:
    ac_id = _text(ac.get("ac_id"))
    if ac.get("deferred"):
        findings.append(_deferred("L1", ac_id, ac, "ac"))
        return
    kind = _text(ac.get("kind"))
    if kind == "cases":
        findings.extend(case_results(ac, results.get(ac_id))["findings"])
    elif kind == "command":
        cmd, expect = _text(ac.get("cmd")), ac.get("expect_exit")
        if not cmd or not _is_int(expect):
            findings.append(_gap("L1", ac_id, f"{ac_id} 的 command 证据缺少 cmd/expect_exit"))
            return
        result = results.get(ac_id)
        if isinstance(result, Mapping) and result.get("self_skipped"):
            findings.append(_self_skipped("L1", ac_id))
            return
        actual = result.get("actual_exit") if isinstance(result, Mapping) else None
        if isinstance(result, Mapping) and result.get("isolation_violation"):
            findings.append(_gap("L1", ac_id, _text(result.get("actual_code"))))
        elif not _is_int(actual):
            findings.append(_gap("L1", ac_id, f"{ac_id} 未执行或执行失败（无退出码）"))
        elif actual != expect:
            findings.append(_gap("L1", ac_id, f"{ac_id} 实际退出 {actual}，期望 {expect}"))
        else:
            expected_code = _text(ac.get("expect_code"))
            actual_code = _text(result.get("actual_code")) if isinstance(result, Mapping) else ""
            if expected_code and actual_code != expected_code:
                findings.append(_gap("L1", ac_id, f"{ac_id} 的 stderr 首行码是 {actual_code!r}，声明 expect_code={expected_code!r}；REQ-75 要求码也相等"))
            elif is_narrow_green(cmd, expect, expected_code) and result.get("runner_passed") is not True:
                findings.append(_gap("L1", ac_id, f"{ac_id} 的精确单例测试未产出有效 runner 通过摘要（拒绝 skip/空输出/多用例假绿）"))
    elif kind == "manual":
        if ac.get("manual_status") != "verified":
            findings.append(_gap(
                "L1", ac_id, f"{ac_id} 没有有效的人工记录（谁/何时/依据缺失或已过期）"))
    elif kind == "file":
        path, contains = _text(ac.get("path")), _text(ac.get("contains"))
        result = results.get(ac_id)
        if not path or not contains:
            findings.append(_gap("L1", ac_id, f"{ac_id} 的 file 证据缺少 path/contains"))
        elif not (isinstance(result, Mapping) and result.get("actual") is True):
            findings.append(_gap(
                "L1", ac_id, f"{path} 不存在或不包含 {contains!r}"))
    else:
        findings.append(_gap("L1", ac_id, f"{ac_id} 的证据种类 {kind!r} 不可判定"))


def l1_closure(
    inputs: Mapping[str, Any], results: Mapping[str, Any], *,
    policy_id: str = closure_policy.CURRENT_POLICY_ID,
    task_policies: Mapping[str, str] | None = None,
    task_bases: Mapping[str, Mapping[str, Any] | None] | None = None,
) -> list[dict[str, Any]]:
    """L1 执行闭包。``inputs`` 声明该跑什么，``results`` 是 io 层跑出来的事实。"""
    closure_policy.resolve_policy(policy_id)
    for pid in (task_policies or {}).values():
        closure_policy.resolve_policy(pid)
    findings: list[dict[str, Any]] = []
    task_results = results.get("tasks") if isinstance(results, Mapping) else {}
    ac_results = results.get("acs") if isinstance(results, Mapping) else {}
    task_results = task_results if isinstance(task_results, Mapping) else {}
    ac_results = ac_results if isinstance(ac_results, Mapping) else {}
    ctx = (results.get("red_evidence") if isinstance(results, Mapping) and isinstance(results.get("red_evidence"), Mapping) else None, set(), set(), gate_pairing.collect_red_exec_ids(_items(inputs.get("tasks")), task_results))
    for task in _items(inputs.get("tasks")):
        if isinstance(task, Mapping):
            key = f"{_text(task.get('drawing'))}/{_text(task.get('task'))}"
            _task_findings(task, task_results, findings, policy_id=(task_policies or {}).get(key, policy_id),
                           basis=(task_bases or {}).get(key), ctx=ctx)
    for ac in _items(inputs.get("acs")):
        if isinstance(ac, Mapping):
            _ac_findings(ac, ac_results, findings)
    return _sort(findings)


def evidence_entries(
    inputs: Mapping[str, Any],
    results: Mapping[str, Any],
    deferred: Mapping[str, Any],
    findings: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """把本轮复跑结果投影成证据清单；红转绿控制带上 ``pair_id``。"""
    flipped = {f.get("subject"): f for f in findings if f.get("red_control_flipped")}
    task_results = results.get("tasks") if isinstance(results, Mapping) else {}
    ac_results = results.get("acs") if isinstance(results, Mapping) else {}
    entries: list[dict[str, Any]] = []
    for task in _items(inputs.get("tasks")):
        for item in _items(task.get("evidence")):
            key = _task_key(task.get("drawing"), task.get("task"), item.get("id"))
            result = (task_results or {}).get(key) or {}
            entry = {
                "kind": "command", "scope": "task", "drawing": task.get("drawing"),
                "task": task.get("task"), "id": item.get("id"), "cmd": item.get("cmd"),
                "expect_exit": item.get("expect_exit"),
                "expect_code": item.get("expect_code"),
                "actual_exit": result.get("actual_exit"),
                "actual_code": result.get("actual_code"),
                "output_sha256": result.get("output_sha256"),
                "content_sha256": result.get("content_sha256"),
                "raw_output_sha256": result.get("raw_output_sha256"), "timeout": bool(result.get("timeout")),
            }
            if not item.get("expect_code"):
                entry["code_undeclared"] = True
            if result.get("isolated"):
                entry["isolated"] = True
                entry["isolation_reason"] = "会改写真账本/生成物；在仓库副本上复跑"
            for flag in ("self_skipped", "isolation_violation"):
                if result.get(flag): entry[flag] = True
            if "runner_passed" in result: entry["runner_passed"] = result.get("runner_passed")
            if key in flipped:
                entry["red_control_flipped"] = True
                entry["pair_id"] = flipped[key].get("pair_id")
                entry["expect"] = flipped[key].get("expect")
                entry["actual"] = flipped[key].get("actual")
            entries.append(entry)
    for ac in _items(inputs.get("acs")):
        ac_id = ac.get("ac_id")
        if ac.get("deferred"):
            entries.append({
                "kind": "deferred", "scope": "ac", "id": ac_id,
                "owner": ac.get("owner"), "due_milestone": ac.get("due_milestone"),
                "destination": ac.get("destination"),
            })
            continue
        if ac.get("kind") == "cases":
            # REQ-116：逐条 case 的编号、实际/期望退出码与结论都进收据，setup 也进。
            entries.extend(case_results(ac, (ac_results or {}).get(ac_id))["entries"])
        elif ac.get("kind") == "command":
            result = (ac_results or {}).get(ac_id) or {}
            entry = {
                "kind": "command", "scope": "ac", "id": ac_id, "cmd": ac.get("cmd"),
                "expect_exit": ac.get("expect_exit"),
                "expect_code": ac.get("expect_code"),
                "actual_exit": result.get("actual_exit"),
                "actual_code": result.get("actual_code"),
                "output_sha256": result.get("output_sha256"),
                "content_sha256": result.get("content_sha256"),
                "raw_output_sha256": result.get("raw_output_sha256"), "timeout": bool(result.get("timeout")),
            }
            if not ac.get("expect_code"):
                entry["code_undeclared"] = True
            if result.get("isolated"):
                entry["isolated"] = True
                entry["isolation_reason"] = "会改写真账本/生成物；在仓库副本上复跑"
            for flag in ("self_skipped", "isolation_violation"):
                if result.get(flag): entry[flag] = True
            if "runner_passed" in result: entry["runner_passed"] = result.get("runner_passed")
            entries.append(entry)
        elif ac.get("kind") == "file":
            result = (ac_results or {}).get(ac_id) or {}
            entries.append({
                "kind": "file", "scope": "ac", "id": ac_id, "path": ac.get("path"),
                "contains": ac.get("contains"), "actual": bool(result.get("actual")),
                "actual_exit": result.get("actual_exit"),
                "output_sha256": result.get("output_sha256"),
                "content_sha256": result.get("output_sha256"),
            })
        elif ac.get("kind") == "manual":
            verified = ac.get("manual_status") == "verified"
            entries.append({
                "kind": "manual", "scope": "ac", "id": ac_id,
                "status": ac.get("manual_status"), "actual": verified,
                "actual_exit": 0 if verified else 1,
            })
        else:
            entries.append({
                "kind": "command", "scope": "ac", "id": ac_id, "cmd": None,
                "expect_exit": None, "actual_exit": None, "output_sha256": None,
            })
    for entry in _items(deferred.get("deferred")):
        if not isinstance(entry, Mapping):
            continue
        for req in _items(entry.get("req_refs")):
            if isinstance(req, str):
                entries.append({
                    "kind": "deferred", "scope": "req", "id": req,
                    "owner": entry.get("owner"),
                    "due_milestone": entry.get("due_milestone"),
                    "destination": entry.get("destination"),
                })
    return entries


def _digest(projected: list[dict[str, Any]]) -> str:
    projected.sort(key=lambda item: json.dumps(
        item, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    return sha256_hex(canonical_bytes(projected))


def legacy_evidence_digest(entries: Sequence[Mapping[str, Any]]) -> str:
    """Frozen pre-M10 event comparison; never used to mint a new event."""
    return _digest([{
        "kind": _text(entry.get("kind")), "drawing": _text(entry.get("drawing")),
        "task": _text(entry.get("task")), "id": _text(entry.get("id")),
        "cmd": entry.get("cmd"), "expect_exit": entry.get("expect_exit"),
        "actual_exit": entry.get("actual_exit"), "self_skipped": bool(entry.get("self_skipped")),
        "output_sha256": entry.get("output_sha256"),
    } for entry in entries])


def summary_entries(entries: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    fields = ("kind", "scope", "drawing", "task", "id", "ac", "cmd", "case", "status", "executed",
              "expect_exit", "actual_exit", "expect_code", "actual_code", "actual", "ok",
              "red_control_flipped", "pair_id", "self_skipped", "isolation_violation", "timeout", "owner", "due_milestone",
              "code_undeclared", "isolated", "destination", "path", "contains", "expect", "table", "subject", "due",
              "finding_code", "finding_hash", "review_id", "decision_by", "authorization_seq",
              "review_grant_seq", "artifact", "conclusion", "review_digest", "rerun_digest", "waiver_seq", "finding",
              "code", "ruling", "reason", "adjudication_seq", "grant_seq")
    return [{key: entry[key] for key in fields if key in entry and (key != "actual_code" or entry.get("expect_code"))}
            for entry in entries]


def finding_hash(item: Mapping[str, Any]) -> str:
    return sha256_hex(canonical_bytes({k: item.get(k) for k in ("level", "code", "subject", "detail")}))
def _is_verified_entry(entry: Mapping[str, Any], *, strict_narrow: bool = True) -> bool:
    kind = entry.get("kind")
    if kind in ("deferred", "evidence_waiver", "ratchet_exception", "gate_adjudication") or entry.get("self_skipped") or entry.get("isolation_violation"): return False
    if kind in ("setup", "case"): return entry.get("ok") is True and entry.get("executed") is True
    if kind in ("file", "manual"): return entry.get("actual") is True
    return kind == "command" and command_passed(entry, entry.get("expect_exit"), entry.get("expect_code") or None, cmd=entry.get("cmd"), strict_narrow=strict_narrow)
def r1_exceptions(tables: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = [{"kind": "ratchet_exception", "table": "arch/ratchet.json", "subject": k, "owner": r.get("owner"), "due": r.get("due")}
            for k, r in sorted((tables["ratchet"]["rows"] or {}).items()) if isinstance(r, Mapping) and "due" in r]
    return rows + [{"kind": "ratchet_exception", "table": rel, "subject": f"{rel}#{i}", "owner": r.get("owner"), "due": r.get("due")}
                   for tk, rel in (("layers", "arch/layers-allowlist.json"), ("clock", "arch/clock-allowlist.json"))
                   for i, r in enumerate(tables[tk]["rows"] or ()) if isinstance(r, Mapping) and "due" in r]
def format_three_columns(cols: Mapping[str, Any]) -> list[str]:
    return (["三栏统计：verified {verified} / 性质豁免 {waived} / R1 限期例外 {ratchet_exceptions}".format(**cols["counts"])]
            + [f"- [性质豁免] {w.get('finding_code')} ({(w.get('finding') or {}).get('subject')}) review={w.get('review_id')} by={w.get('decision_by')} auth_seq={w.get('authorization_seq')} waiver_seq={w.get('waiver_seq')}" for w in cols.get("waived") or ()]
            + [f"- [R1 例外] {r.get('table')} {r.get('subject')} owner={r.get('owner')} due={r.get('due')}" for r in cols.get("ratchet_exceptions") or ()])
def three_column_report(summary: Sequence[Mapping[str, Any]], waived: Sequence[Mapping[str, Any]],
                        ratchet_exceptions: Sequence[Mapping[str, Any]], *,
                        full_entries: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any]:
    verified = ([dict(row) for raw, row in zip(full_entries, summary, strict=True) if _is_verified_entry(raw, strict_narrow=True)]
                if full_entries is not None else [dict(entry) for entry in summary if _is_verified_entry(entry, strict_narrow=False)])
    w_list, r_list = [dict(item) for item in waived], [dict(item) for item in ratchet_exceptions]
    return {"verified": verified, "waived": w_list, "ratchet_exceptions": r_list,
            "counts": {"verified": len(verified), "waived": len(w_list), "ratchet_exceptions": len(r_list)}}
DIGEST_BASIS = "decision@2"
def decision_summary(entries: Sequence[Mapping[str, Any]], columns: Mapping[str, Any],
                     adjudicated: Sequence[Mapping[str, Any]] = ()) -> list[dict[str, Any]]:
    return summary_entries([*entries, *columns["waived"], *columns["ratchet_exceptions"], *adjudicated])
def historical_digest_basis(stored: str | None, current: str, legacy: str | None) -> str | None:
    return DIGEST_BASIS if stored == current else "legacy" if stored is not None and stored == legacy else None

def evidence_digest(entries: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]] = ()) -> str:
    """Versioned decision facts only; command output and path text remain forensic."""
    return _digest([{"basis": DIGEST_BASIS}, *summary_entries(entries), *(
        {key: item.get(key) for key in ("level", "gap", "code", "subject")}
        for item in findings)])
