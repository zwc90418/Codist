"""rev21 注记的事实修正（astra C8-D r1 的 P2-2/P2-4/P3-1、P2-1 的诚实标注）。"""

from __future__ import annotations

import json
from pathlib import Path

P = Path(r"F:\codist\arch\ARCH-0001.md")

REPLACEMENTS = [
    (
        "- **例外清零**：`arch/layers-allowlist.json` 由 49 条清空（32 条是本版修掉的模型错误，17 条已在\n"
        "  C8-B 里搬代码归还）；`arch/clock-allowlist.json` 由 12 条清空（4 条时间戳写入收敛进 `clock.py`，\n"
        "  8 条判定读钟已改为入口注入）；`arch/ratchet.json` 的 46 条存量不再有到期日（增长仍拒、新文件超线\n"
        "  仍拒）。",
        "- **例外清零**：`arch/layers-allowlist.json` 由 49 条清空，去向是 **32 条补层图 + 10 条改归层 +\n"
        "  7 条搬代码**（C8-B）；`arch/clock-allowlist.json` 由 12 条清空（4 条时间戳写入收敛进 `clock.py`，\n"
        "  8 条判定读钟已改为入口注入）；`arch/ratchet.json` 的 46 条存量不再有到期日——**超过登记基线且无\n"
        "  覆盖该行数的审批才拒**，新文件超 400 行仍拒。",
    ),
    (
        "> **rev21 起**：`service → io` 已按 §3 的允许表写进机器块（`service.depends_on = [\"domain\", \"io\"]`），\n"
        "> 上表 V1/V2/V4/V6/V7/V10/V11 里涉及 `checklist`/`drawing_relations`/`drawing_task`/`review_model`/\n"
        "> `sources_model`/`drawing_arch_pin` 的条目随归层失效；V5 的读钟已在 C8-C 改为入口注入。\n"
        "> `arch/layers-allowlist.json` 已清空，任何新的越层导入都会直接报 `E_ARCH_LAYER_IMPORT`。",
        "> **rev21 起**：`service → io` 已按 §3 的允许表写进机器块（`service.depends_on = [\"domain\", \"io\"]`），\n"
        "> 上表 V1/V2/V4/V6/V7/V10/V11 里涉及 `checklist`/`drawing_relations`/`drawing_task`/`review_model`/\n"
        "> `sources_model`/`drawing_arch_pin` 的条目随归层失效；V5 的读钟已在 C8-C 改为入口注入。\n"
        "> `arch/layers-allowlist.json` 已清空：**静态** `import`/`from ... import` 的越层会直接报\n"
        "> `E_ARCH_LAYER_IMPORT`；动态加载（运行时按名字解析模块）不在静态扫描范围内，见本节「静态门的边界」。\n"
        ">\n"
        "> **静态门的边界（rev21 如实登记）**：`arch_layers.scan_imports` 只认 `Import`/`ImportFrom`。\n"
        "> 运行时按字符串加载模块（例如检查器绑定）看不见，需要评审兜底。\n"
        ">\n"
        "> **仍欠的直接读盘**（归 service 后尚未改成经 io）：`checklist`、`drawing_relations`、`sources_model`、\n"
        "> `review_model`、`drawing_arch_pin` 里仍有 `read_text`/`read_bytes` 调用。这是 V5「检查器读盘只经\n"
        "> CheckContext」的存量债，不是本版新增；本版只修「导入方向」，没有把读盘搬走。owner: supervisor，\n"
        "> 到期：M4 收口前。",
    ),
    (
        "> 范围：`src/codist/*.py` 全部 67 个模块（不含 `__init__.py`），逐行手工核对文件清单；\n"
        "> 每个模块恰好一个组件 + 一个合法层。M3 计划模块见 §2.2、M7 计划模块见 §2.3，不能拿本表当“已实现”。",
        "> 范围：下表是 rev18 时逐行核对过的 **67 个模块**快照（不含 `__init__.py`）；rev21 起机器块\n"
        "> `modules` 才是完整权威（103 个 `existing` 全部登记），本表只补了 rev21 改动过的四行归层，\n"
        "> 其余差额待补表。每个模块恰好一个组件 + 一个合法层。M3 计划模块见 §2.2、M7 计划模块见 §2.3。",
    ),
]


def main() -> None:
    text = P.read_text(encoding="utf-8")
    for old, new in REPLACEMENTS:
        assert old in text, old[:40]
        text = text.replace(old, new, 1)
    P.write_text(text, encoding="utf-8")

    # confirmation 里把 4 个新模块列全
    start = text.index("```codist-arch") + len("```codist-arch")
    end = text.index("\n```", start)
    body = text[start:end].lstrip("\n")
    block = json.loads(body)
    reason = block["confirmation"]["reason"]
    old_reason = "同时钉 PRD rev34"
    assert old_reason in reason
    block["confirmation"]["reason"] = reason.replace(
        "同时钉 PRD rev34",
        "新增 IO 模块 clock、drawing_inputs、drawing_readers、plan_inputs 并归层；同时钉 PRD rev34",
    )
    P.write_text(text[:start] + "\n" + json.dumps(block, ensure_ascii=False, indent=2) + text[end:], encoding="utf-8")
    print("note fixed; bytes:", len(P.read_bytes()))


if __name__ == "__main__":
    main()
