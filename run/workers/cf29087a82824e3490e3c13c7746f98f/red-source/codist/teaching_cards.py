"""派发前的候选骨架和作战卡检查；不签名、不注册、不写账本。"""

from __future__ import annotations

from itertools import takewhile
from pathlib import Path
from typing import Any, Mapping

from . import drawing_schema, worker_config
from .declarations import DECLARATION_KEYS, LATEST_SCHEMA, SCHEMA_VERSIONS, V7_OPTIONAL_KEYS


def _slots(required, types):
    blanks = {drawing_schema.is_str: str, drawing_schema.is_list: list, drawing_schema.is_dict: dict}
    factories = {key: blanks.get(predicate) for key, predicate, _label in types}
    return {key: factories[key]() if factories.get(key) else None for key in required}


def _pin(facts: Mapping[str, Any], kind: str) -> dict[str, Any]:
    pin = facts.get(kind)
    if not (isinstance(pin, dict) and drawing_schema.nonempty(pin.get("id"))
            and drawing_schema.is_int(pin.get("revision")) and pin["revision"] > 0
            and drawing_schema.is_arch_hash(pin.get("hash"))):
        raise ValueError(f"缺少有效的已注册 {kind.upper()} id/rev/hash；先完成上游注册")
    return pin


def skeleton(facts: Mapping[str, Any], route: Mapping[str, Any], axes: Mapping[str, Any]) -> dict[str, Any]:
    """形状取自图纸校验器，派发/评审元数据不混入图纸的封闭字段。"""
    prd, arch = _pin(facts, "prd"), _pin(facts, "arch")
    scope = {"req_refs": [], "ac_refs": []}
    block = _slots(drawing_schema.TOP_REQUIRED, drawing_schema._TOP_TYPES)
    architecture = _slots(drawing_schema.ARCH_REQUIRED, drawing_schema._ARCH_TYPES)
    task = _slots(drawing_schema.TASK_REQUIRED, drawing_schema._TASK_TYPES)
    prd_pin = {"id": prd["id"], "rev": prd["revision"], "hash": prd["hash"]}
    architecture["arch"] = {"arch_id": arch["id"], "revision": arch["revision"], "hash": arch["hash"]}
    task["traces"] = {"prd": dict(prd_pin), **{key: [] for key in scope}}
    task["deliverables"] = []
    block.update(
        schema=next(name for name, version in SCHEMA_VERSIONS.items() if version == LATEST_SCHEMA),
        drawing_id=axes["artifact_id"], revision=axes["revision"],
        milestone=facts.get("milestone") or "", prd=prd_pin, scope=scope,
        architecture=architecture, tasks=[task],
    )
    return {
        "mode": axes["mode"], "stage": route["stage"], "drawing": block,
        "task_declaration_keys": sorted(DECLARATION_KEYS.keys() | V7_OPTIONAL_KEYS.keys()),
    }


MAX_LINES = 60
MAX_PITFALLS = 5
MAX_LINE_CHARS = 8192
MARKDOWN_SPACE = " \t\r\n"
SAFETY = (
    "安全阀：只按本卡与派工书做，不自行扩范围。示例仅作结构参考，冲突以校验器的 code/fix 为准，不猜参数。"
    "同一门禁连续修 2 次未解或触及越权即停手并 propose，交督导裁定。"
)
REDLINE = "禁止写集红线：派工书未授权的路径一律不写；不改已注册制品、台账、current_task 或评审报告。"
FLOW = "## 标准四步命令流"
PITFALLS = "## 实证坑"
NEXT = "{python} -m codist.next --json"
CHECK_REVIEW = "{python} -m codist.review check <评审报告>"
SOURCES = "{python} -m codist.sources index --project <项目>"
STEPS = {
    "arch": (("{python} -m codist.arch check <ARCH草稿>",),
             ("{python} -m codist.review run --type arch --artifact <ARCH草稿>",), (CHECK_REVIEW,)),
    "code": (("<图纸原样验证命令>",),
             ("{python} -m codist.review run --type code --task <图纸ID/任务ID>",), (CHECK_REVIEW,)),
    "management": (("{python} -m codist.milestones check <里程碑草稿>",
                    "{python} -m codist.drawing check --stage list <图纸草稿>"),
                   ("{python} -m codist.review run --type milestones --artifact <里程碑草稿>",
                    "{python} -m codist.review run --type drawing --artifact <图纸草稿>"), (CHECK_REVIEW,)),
    "requirements": ((SOURCES,),
                     ("{python} -m codist.sources check --prd <PRD草稿>",),
                     ("{python} -m codist.prd check <PRD草稿>",)),
}


def _finding(code: str, path: str, line: int, message: str, fix: str) -> dict[str, str]:
    return {"code": code, "path": f"{path}:{line}", "message": message, "fix": fix}


def _card_findings(path: str, role: str, lines: list[str]) -> list[dict[str, str]]:
    missing, invalid = "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE"
    if len(lines) > MAX_LINES:
        return [_finding(invalid, path, MAX_LINES + 1, f"作战卡超过 {MAX_LINES} 行",
                         f"删除或合并多余行，把整张卡缩至 {MAX_LINES} 行以内")]
    steps = tuple(
        f"{index}. " + " 或 ".join(f"`{command}`" for command in commands)
        for index, commands in enumerate(((NEXT,), *STEPS[role]), 1)
    )
    rows = [(number, line.rstrip(MARKDOWN_SPACE)) for number, line in enumerate(lines, 1)
            if line.strip(MARKDOWN_SPACE)]
    for number, text in rows:
        prefix, _, explanation = text.partition("：")
        prose = explanation if prefix in steps else text
        if "<" in prose or text.lstrip(MARKDOWN_SPACE).startswith(("```", "~~~")):
            return [_finding(invalid, path, number, "作战卡不允许用 HTML 或围栏包裹内容",
                             "去掉注释、HTML 或围栏；尖括号只用于标准命令中的占位符")]
    first = 1 if rows and rows[0][1].startswith("# ") else 0
    start = rows[first][0] if len(rows) > first else len(lines) + 1
    paragraph = list(takewhile(bool, (line.rstrip(MARKDOWN_SPACE) for line in lines[start - 1:])))
    if paragraph != [SAFETY]:
        return [_finding(missing, path, start, "首段缺固定防带偏安全阀", f"将首段替换为下文，之后留空行：{SAFETY}")]

    findings = []
    flow = [index for index, (_, text) in enumerate(rows) if text == FLOW]
    pits = [index for index, (_, text) in enumerate(rows) if text == PITFALLS]
    redline = rows[first + 1:flow[0] if flow else len(rows)]
    if not redline or redline[0][1] != REDLINE:
        line = redline[0][0] if redline else start + 1
        findings.append(_finding(missing, path, line, "缺禁止写集红线", f"紧接安全阀后的首行原样写入：{REDLINE}"))

    flow_fix = f"将命令流替换为：\n{FLOW}\n" + "\n".join(steps)
    if not flow:
        findings.append(_finding(missing, path, start, "缺标准四步命令流", flow_fix))
    else:
        end = next((index for index in range(flow[0] + 1, len(rows))
                    if rows[index][1].startswith("## ")), len(rows))
        body = rows[flow[0] + 1:end]
        bad = next((line for index, (line, text) in enumerate(body)
                    if index >= len(steps) or text.partition("：")[0] != steps[index]), None)
        if len(flow) != 1 or len(body) != len(steps) or bad is not None:
            findings.append(_finding(invalid, path, bad or rows[flow[-1]][0], "命令流不是本卡标准四步", flow_fix))

    if not pits:
        findings.append(_finding(missing, path, len(lines) + 1, "缺实证坑小节", f"加上「{PITFALLS}」并逐条用 - 列出实证坑"))
    else:
        body = rows[pits[0] + 1:]
        bad = next((line for line, text in body if not text.startswith("- ")), None)
        if bad is not None or len(body) > MAX_PITFALLS:
            line = bad if bad is not None else body[MAX_PITFALLS][0]
            findings.append(_finding(invalid, path, line, "实证坑不是不超过 5 条的列表",
                                     "把实证坑放在末节，每行一条以 - 开头；只保留最有用的 5 条"))
    return findings


def _check_file(base: Path, relative: str, role: str) -> list[dict[str, str]]:
    try:
        with (base / relative).open(encoding="utf-8") as stream:
            lines = []
            for number in range(1, MAX_LINES + 2):
                line = stream.readline(MAX_LINE_CHARS + 1)
                if not line:
                    break
                if len(line) > MAX_LINE_CHARS and number <= MAX_LINES:
                    return [_finding("E_FIELD_OUT_OF_RANGE", relative, number, "单行过长",
                                     f"将该行缩至 {MAX_LINE_CHARS} 字符以内")]
                lines.append(line)
    except (OSError, UnicodeError):
        return [_finding("E_FIELD_MISSING", relative, 1, "缺少可读的 UTF-8 作战卡",
                         f"在 {relative} 放置该类型的 UTF-8 作战卡")]
    return _card_findings(relative, role, lines)


def check_worker_cards(root: str | Path) -> list[dict[str, str]]:
    base = Path(root)
    expected = {f"worker/{role}.md": role for role in worker_config._TYPE_MAP}
    found = {path.relative_to(base).as_posix() for path in (base / "worker").glob("*.md")}
    findings = []
    for relative in sorted(expected.keys() | found):
        if relative not in expected:
            findings.append(_finding("E_FIELD_OUT_OF_RANGE", relative, 1, "未知 worker 类型",
                                     "移出 worker/ 或改为已登记类型的作战卡"))
        else:
            findings.extend(_check_file(base, relative, expected[relative]))
    return findings
