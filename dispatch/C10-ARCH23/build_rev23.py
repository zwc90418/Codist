"""生成 ARCH rev23 草稿（不写 arch/，只写 dispatch/C10-ARCH23/）。

用法：python dispatch/C10-ARCH23/build_rev23.py
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(".")
SOURCE = ROOT / "arch" / "ARCH-0001.md"
TARGET = ROOT / "dispatch" / "C10-ARCH23" / "ARCH-0001.rev23.draft.md"
BASELINE = "arch/ratchet-baselines/ARCH-0001.rev23.json"
BASELINE_SHA = "c1fc5ccf76d74b502dd02ab692a580f895a32150a2ba3c1d01ef4143a856bba4"

NEW_MODULES = [
    {"id": "ratchet_inputs", "component": "spec-arch", "layer": "io", "status": "existing"},
]

#: 读盘后由 domain 改为 service（与 rev21 对 checklist 等同口径）。
RELAYER = {"arch_ratchet": "service"}

CONFIRMATION = {
    "by": "supervisor",
    "at": "2026-11-20T07:00:00+08:00",
    "capability_ref": "operator@2026-11-20T00:45+08:00:C10-clear-debt#ratchet-anchor",
    "reason": (
        "C10：按操作员 2026-11-20「M7 之前串行清债」授权，把规模棘轮基线锚定到已注册 ARCH "
        "快照的 prose marker + 固定基线快照 + 已验证账本的 grant.recorded；"
        "新增 ratchet_inputs(io) 供锚读取；不新增需求、不删模块/组件/ADR、层图不变、"
        "PRD pin 不变，ledger 事件 schema 不变。"
    ),
}

MARKER = (
    f"<!-- codist-ratchet-baseline@1 path={BASELINE} sha256={BASELINE_SHA} -->"
)

CHANGELOG = f"""## rev23 变更说明（C10：规模棘轮基线锚定，关闭 D-C8-RATCHET-BASELINE）

> 不新增需求、不删模块/ADR/组件；新增 1 个 io 模块 `ratchet_inputs`（spec-arch），
> 并把 `arch_ratchet` 由 `domain` 改归 `service`（它现在读盘再判定）。
> 并在散文区加唯一 marker 指向固定基线快照 `{BASELINE}`。
> `arch check`/`arch register` 只信已注册 ARCH 快照 + 已验证账本的 `grant.recorded`；
> 工作区 `arch/ratchet.json` 只作候选。@1–@4 只读兼容，ledger 事件 schema 不变。

{MARKER}

- **基线锚**：marker 是 `codist-ratchet-baseline@1` 单行；缺失/重复/路径越界/非小写 64 hash/
  文件缺失/字节 hash 不符一律 block。
- **授权**：基线变化必须带 supervisor-only `grant.recorded`，`reason` 是规范化 JSON
  （parent/new sha256、changes、目标 ARCH revision）；`capability_ref` 指向 `grant.recorded#<seq>`。
- **首份建锚**：当前 46 条 + 5 条既有额度固定为 rev23 基线；既有 4 条
  `W_ARCH_RATCHET_APPROVED` 逐字保留，不新增 warning。
- **拒绝**：同改动抬 `lines`、伪造/过期/错对象授权、删档重建、父子并发、同 revision 换内容。
- **影响面**：机器块只新增 1 个 io 模块；既有模块、层、PRD pin、组件集合不变。

"""


def load_block(text: str) -> tuple[re.Match[str], dict]:
    match = re.search(r"^```codist-arch\n(.*?)\n```$", text, re.S | re.M)
    if match is None:
        raise SystemExit("ARCH-0001.md 里没有 codist-arch 机器块")
    return match, json.loads(match.group(1))


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    _, block = load_block(text)
    if block.get("revision") != 22:
        raise SystemExit(f"预期 rev22，实际 {block.get('revision')}")
    known = {m["id"] for m in block["modules"]}
    for module in NEW_MODULES:
        if module["id"] not in known:
            block["modules"].append(module)
    for item in block["modules"]:
        if item["id"] in RELAYER:
            item["layer"] = RELAYER[item["id"]]
    block["revision"] = 23
    block["confirmation"] = CONFIRMATION
    block["modules"].sort(key=lambda m: m["id"])

    # §2 组件汇总表按新机器块重算。
    comp_start = text.index("| 组件 | 职责 | 现状模块 | 计划模块")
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

    # §2.1 表全量重排。
    old = text.split("### 2.1 ")[1]
    old = old[: old.find("\n## ")]
    notes = {
        m.group(1): m.group(2).strip()
        for m in re.finditer(r"^\| \d+ \| `([^`]+)` \| [^|]+ \| [^|]+ \| (.*?) \|$", old, re.M)
    }
    rows = []
    number = 0
    for component in block["components"]:
        cid = component["id"]
        for module_id in sorted(
            m["id"] for m in block["modules"]
            if m["status"] == "existing" and m["component"] == cid
        ):
            number += 1
            layer = next(m["layer"] for m in block["modules"] if m["id"] == module_id)
            note = notes.get(module_id, "—")
            if module_id == "ratchet_inputs":
                note = "C10：棘轮基线锚的 io 入口"
            rows.append(f"| {number} | `{module_id}` | {cid} | {layer} | {note} |")

    section = f"""### 2.1 现状 107 模块 → 组件 / 层（编号表与机器块一致）

> 范围：下表是 rev23 时逐行核对过的 **107 个 existing 模块**（不含 `__init__.py`；`planned` 见 §2.3），
> 与机器块 `modules` 一一对应。每个模块恰好一个组件 + 一个合法层。M3 计划模块见 §2.2、
> M7 计划模块见 §2.3。

| # | 模块 | 组件 | 层 | 现状/债 |
|---|---|---|---|---|
{chr(10).join(rows)}
"""
    start = text.index("### 2.1 ")
    end = text.index("\n## ", start)
    text = text[:start] + section + text[end:]

    # §9 棘轮段落补 rev23 状态。
    anchor = "所以本表仍是人工可复核数据，不是机器门。"
    if anchor not in text:
        raise SystemExit("找不到 §9 棘轮段落")
    note = (
        "\n\n> **rev23 更新**：`arch check` 的规模棘轮已接锚（C10）：判定从已注册 ARCH 快照的\n"
        "> `codist-ratchet-baseline@1` marker + 固定基线快照 + 已验证账本的 `grant.recorded` 取事实；\n"
        "> 工作区 `arch/ratchet.json` 只作候选。同改动抬 `lines`、伪造/过期/错对象授权、删档重建、\n"
        "> 父子并发与同 revision 换内容都被拒绝；证据见 `dispatch/C10-ARCH23/`。\n"
    )
    text = text.replace(anchor, anchor + note, 1)

    header = "# ARCH-0001\n\n"
    if not text.startswith(header):
        raise SystemExit("ARCH header 形状不符")
    text = header + CHANGELOG + text[len(header):]

    # 机器块替换。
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
