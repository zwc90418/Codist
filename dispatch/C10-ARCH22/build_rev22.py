"""生成 ARCH rev22 草稿（不写 arch/，只写 dispatch/C10-ARCH22/ 下的草稿）。

用法：python dispatch/C10-ARCH22/build_rev22.py
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(".")
SOURCE = ROOT / "arch" / "ARCH-0001.md"
TARGET = ROOT / "dispatch" / "C10-ARCH22" / "ARCH-0001.rev22.draft.md"

NEW_MODULES = [
    {"id": "checklist_inputs", "component": "gates", "layer": "io", "status": "existing"},
    {"id": "review_inputs", "component": "review", "layer": "io", "status": "existing"},
    {"id": "sources_inputs", "component": "spec-sources", "layer": "io", "status": "existing"},
]

CONFIRMATION = {
    "by": "supervisor",
    "at": "2026-11-20T04:50:00+08:00",
    "capability_ref": "operator@2026-11-20T00:45+08:00:C10-clear-debt",
    "reason": (
        "C10：按操作员 2026-11-20「M7 之前串行清债、必要时自行签字」的授权，"
        "把 checklist/drawing_relations/sources_model/review_model/drawing_arch_pin 的直接读盘"
        "迁到 io 入口（新增 checklist_inputs/review_inputs/sources_inputs 三个 io 模块），"
        "并把 §2.1 编号表补到 106 个 existing 模块；不新增需求、不删模块与 ADR、层图不变。"
    ),
}

CHANGELOG = """## rev22 变更说明（C10：五模块读盘清零 + §2.1 补到全量）

> 本版不新增需求、不删模块与 ADR；只做两件事：① 把 `checklist`、`drawing_relations`、
> `sources_model`、`review_model`、`drawing_arch_pin` 的直接读盘迁到 io 入口；
> ② §2.1 编号表从 rev18 的 67 行补齐到 **106 个 existing 模块**。新增 3 个 io 模块
> （`checklist_inputs`、`review_inputs`、`sources_inputs`），分别归 gates / review / spec-sources。
> 依据：操作员 2026-11-20「M7 之前串行清债」；债登记见 `docs/TODO.md`。

- **读盘清零**：五个 `service` 模块的 `read_text`/`read_bytes` 全部改经 io；新增 3 个 io 模块，
  并复用 `drawing_readers`/`drawing_inputs`/`plan_inputs`/`arch_snapshot`。判定结果逐字不变
  （差分收据见 `dispatch/C10-A1/`、`dispatch/C10-B1/`）。原 §4 的「仍欠的直接读盘」到期语句
  「M4 收口前」随本版作废。
- **§2.1 补表**：67 → 106 行；组件/层以机器块 `modules` 为准；标题与说明同步。
- **仍欠**：`D-C8-RATCHET-BASELINE`（rev23 前）；其余债的处置见 `docs/TODO.md`。

"""


def load_block(text: str) -> tuple[re.Match[str], dict]:
    match = re.search(r"^```codist-arch\n(.*?)\n```$", text, re.S | re.M)
    if match is None:
        raise SystemExit("ARCH-0001.md 里没有 codist-arch 机器块")
    return match, json.loads(match.group(1))


def table_rows(block: dict) -> list[str]:
    existing = {m["id"]: m for m in block["modules"] if m.get("status") == "existing"}
    rows: list[str] = []
    number = 0
    for component in block["components"]:
        cid = component["id"]
        for module_id in sorted(k for k, v in existing.items() if v["component"] == cid):
            number += 1
            rows.append(f"| {number} | `{module_id}` | {cid} | {existing[module_id]['layer']} | — |")
    return rows


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    match, block = load_block(text)
    if block.get("revision") != 21:
        raise SystemExit(f"预期 rev21，实际 {block.get('revision')}")
    known = {m["id"] for m in block["modules"]}
    for module in NEW_MODULES:
        if module["id"] not in known:
            block["modules"].append(module)
    block["revision"] = 22
    block["confirmation"] = CONFIRMATION
    block["modules"].sort(key=lambda m: m["id"])

    # 保留旧表里的“现状/债”注释（按模块 id），其余用 —。
    old = text.split("### 2.1 ")[1]
    old = old[: old.find("\n## ")]
    notes = {
        m.group(1): m.group(2).strip()
        for m in re.finditer(r"^\| \d+ \| `([^`]+)` \| [^|]+ \| [^|]+ \| (.*?) \|$", old, re.M)
    }
    rows = []
    number = 0
    for line in table_rows(block):
        number += 1
        module_id = re.match(r"\| \d+ \| `([^`]+)`", line).group(1)
        note = notes.get(module_id, "—")
        rows.append(re.sub(r"\| — \|$", f"| {note} |", line))

    table = "\n".join(rows)
    section = f"""### 2.1 现状 106 模块 → 组件 / 层（编号表与机器块一致）

> 范围：下表是 rev22 时逐行核对过的 **106 个 existing 模块**（不含 `__init__.py`；`planned` 见 §2.3），
> 与机器块 `modules` 一一对应。每个模块恰好一个组件 + 一个合法层。M3 计划模块见 §2.2、
> M7 计划模块见 §2.3。

| # | 模块 | 组件 | 层 | 现状/债 |
|---|---|---|---|---|
{table}
"""
    # 组件汇总表也按本版机器块重算，避免 §2 的“合计 67”与 §2.1 的 106 自相矛盾。
    comp_start = text.index("| 组件 | 职责 | 现状模块 | M3 计划 |")
    comp_end = text.index("\n### 2.1 ")
    old_table = text[comp_start:comp_end]
    duties = {
        m.group(1): m.group(2).strip()
        for m in re.finditer(r"^\| `([^`]+)` \| (.*?) \| \d+ \|", old_table, re.M)
    }
    existing = Counter(m["component"] for m in block["modules"] if m["status"] == "existing")
    planned = Counter(m["component"] for m in block["modules"] if m["status"] == "planned")
    comp_lines = ["| 组件 | 职责 | 现状模块 | 计划模块（§2.2/§2.3） |", "|---|---|---|---|"]
    for component in block["components"]:
        cid = component["id"]
        comp_lines.append(
            f"| `{cid}` | {duties.get(cid, '—')} | {existing[cid]} | {planned[cid] or '—'} |"
        )
    comp_lines.append(
        f"| **合计** | | **{sum(existing.values())}** | **{sum(planned.values())}** |"
    )
    comp_note = (
        "\n> `worker-runtime`/`agent-channels`/`submit-gate` 的现状模块为 0，计划模块见 §2.3；\n"
        f"> 合计的 **{sum(existing.values())}** 是本版机器块 `existing` 的计数，"
        f"{sum(planned.values())} 个 `planned` 不计入。\n"
    )
    text = text[:comp_start] + "\n".join(comp_lines) + comp_note + text[comp_end:]

    start = text.index("### 2.1 ")
    end = text.index("\n## ", start)
    text = text[:start] + section + text[end:]

    debt_old = re.search(
        r"> \*\*仍欠的直接读盘\*\*.*?到期：M4 收口前。\n", text, re.S
    )
    if debt_old is None:
        raise SystemExit("找不到 §4 的“仍欠的直接读盘”段")
    debt_new = (
        "> **直接读盘已清零（rev22，C10）**：`checklist`、`drawing_relations`、`sources_model`、\n"
        "> `review_model`、`drawing_arch_pin` 的 `read_text`/`read_bytes` 已迁到 io 入口\n"
        "> （新增 `checklist_inputs`/`review_inputs`/`sources_inputs`，并复用 `drawing_readers`/\n"
        "> `drawing_inputs`/`plan_inputs`/`arch_snapshot`）。V5「检查器读盘只经 CheckContext」的\n"
        "> 存量债到此关闭；原到期语句「M4 收口前」随本版作废。\n"
    )
    text = text[: debt_old.start()] + debt_new + text[debt_old.end():]

    header = "# ARCH-0001\n\n"
    if not text.startswith(header):
        raise SystemExit("ARCH header 形状不符")
    text = header + CHANGELOG + text[len(header):]

    # 最后替换机器块（用修改后的 block 重新序列化，验证来回一致）。
    new_block = json.dumps(block, ensure_ascii=False, indent=2)
    match, _ = load_block(text)
    text = text[: match.start(1)] + new_block + text[match.end(1):]

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text, encoding="utf-8", newline="\n")
    print("draft:", TARGET)
    print("modules:", len(block["modules"]),
          "existing:", sum(1 for m in block["modules"] if m["status"] == "existing"))
    print("table rows:", number)


if __name__ == "__main__":
    main()
