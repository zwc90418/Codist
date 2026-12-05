"""把 F01 的裁定一接到 prompt 末尾（幂等），并把 dry_run.py 补进写集与机器头。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXTRA = ["src/codist/dry_run.py"]

ADD = """## 督导裁定一（消除依赖环：解析器落 `dry_run.py`，不是 `drawing_audit.py`）

R1–R4 都指到同一件事：**`drawing_relations → drawing_audit → drawing_relations` 是生产依赖环**，
延迟导入不消除它（R2 明令禁止环）。我的写集安排有问题，改口如下：

1. **解析器落到 `src/codist/dry_run.py`**（现在 293 行，余量 107）：它本来就 import
   `drawing_parse` / `drawing_schema` / `ledger_store` / `worker_runtime`，**不** import
   `drawing_relations` 或 `drawing_audit`，所以 `drawing_relations → dry_run` 是**单向**。
   干跑记录的**生产者**与**解析者**放同一个模块也符合"一个事实一个权威"。
2. `src/codist/drawing_audit.py` 里**不要**留下解析器，也不许为了它新增对 `drawing_relations` 的引用；
   把它改回 HEAD 的行为（除非你另有在此文件内的合法改动，回执要说明）。
3. `src/codist/drawing_relations.py` 改为从 `dry_run` 导入解析器；**上限仍是 400**（现在 341），
   但**不许**把解析逻辑复制回本文件。
4. **换行按生产者的真实写法切**：`dry_run` 写记录用的是 `\\n`，所以解析必须按 `"\\n"` 切，
   **不许用 `splitlines()`**——它会在 U+2028 处拆行，把一条合法 JSON 元数据拆坏（R4 的 P1 就是这个）。
5. **结论与处置的边界**（R3 的三条 P2）：
   - 零缺口结论「无缺口，未处置项为 0.」**不许**判红；「存在未处置项 N」（N>0）必须判红；
     `0.5` 也要有拒绝用例（小数不是 0）。
   - `criteria_map` 这类**元数据字符串**里的"有缺口时应拒绝注册""未处置"不许被当成结论；
     按生产者的元数据边界跳过。
   - 补 producer→consumer 用例：用 `dry_run` 真实产出的记录（含 U+2028 元数据、含 0 缺口）证明不误报。

其余不变：R1 的 hash 绑定、R2 的缺口解析 fail-closed、R3 的结论与解析矛盾即红、R4 的处置完整性；
`tests.test_drawing_relations` 与 `test_m5b_checks` / `test_artifact_closure` / `test_alignment_flow` /
`test_gate_liveness` 全绿；`arch check` 无阻塞；不写 Git/账本。自评审 P0/P1/P2 清零再写 `STATUS: done`。
**最后一条聊天消息就是回执本体**。
"""

prompt = ROOT / "dispatch/M8/REPAIR-01/F01/prompt.md"
order_path = ROOT / "dispatch/M8/REPAIR-01/F01/order.json"
order = json.loads(order_path.read_text(encoding="utf-8"))
for extra in EXTRA:
    if extra not in order["write"]:
        order["write"].append(extra)
order_path.write_text(json.dumps(order, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

lines = prompt.read_text(encoding="utf-8").split("\n")
for index, line in enumerate(lines[:5]):
    if "<!-- preflight:" in line:
        lines[index] = line.replace(" -->", "," + ",".join(EXTRA) + " -->")
text = "\n".join(lines)
if "督导裁定一" not in text:
    text = text.rstrip("\n") + "\n\n" + ADD
prompt.write_text(text, encoding="utf-8", newline="\n")
(ROOT / "dispatch/M8/REPAIR-01/F01/ruling-1.md").write_text(ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size, "| write", order["write"])
