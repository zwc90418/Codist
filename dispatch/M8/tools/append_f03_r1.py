"""把 F03 的裁定一接到 prompt 末尾（幂等），并把两处授权补进 order.json 与机器头。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXTRA = ["src/codist/arch_impact.py", "tests/test_impact_cone.py"]

ADD = """## 督导裁定一（两处窄授权，其余不变）

R2 的那条 P1 与已知阻塞都成立，**授权两处**（只这两处，别顺手改别的）：

1. **`src/codist/arch_impact.py`**（窄改）：无候选块（candidate-less）的 `@1` 派工门必须使用调用方已经核验过的
   **注册图纸钉子**，不许因为"没有候选块"就退化成"既没有候选也没有钉子"而误 hold。
   **不许**改 `@2` 的锥快照语义、不许放宽 stale/不可核验钉子的拦截（那些照旧 hold）。
   同时按 reviewer 的要求在 **`tests/test_alignment_flow.py`** 补一条**公开派工路径**回归：
   受影响的当前钉目标放行；过期/不可核验的受影响目标仍被 hold。
2. **`tests/test_impact_cone.py:799`**（迁移旧断言）：钉头候选的 amend 仍应退出 2，但理由必须是
   **独立的 `E_ALIGNMENT_REQUIRED /scope`**，并且**断言 `E_IMPACT_HOLD` 不再出现**。
   不许删这条用例、不许改成只看退出码；同文件里其余的 dispatch / milestone 断言照旧。

判据不变：四条必测 + 定向回归全绿（`tests.test_alignment_flow`、`tests.test_arch_impact_gate`、
`tests.test_impact_cone`、`tests.test_impact_matrix`、`tests.test_drawing_amend`、`tests.test_drawing_arch_pin`）、
`impact_points.py` **≤ 400**（现在 396）、`arch check` 无阻塞、不写 Git/账本。
自评审跑到 `pass`（P0/P1/P2 全零）再写 `STATUS: done`；**最后一条聊天消息就是回执本体**。
"""

prompt = ROOT / "dispatch/M8/REPAIR-01/F03/prompt.md"
text = prompt.read_text(encoding="utf-8")
order_path = ROOT / "dispatch/M8/REPAIR-01/F03/order.json"
order = json.loads(order_path.read_text(encoding="utf-8"))
for extra in EXTRA:
    if extra not in order["write"]:
        order["write"].append(extra)
order_path.write_text(json.dumps(order, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
first, _, rest = text.partition("\n")
if EXTRA[0] not in first:
    first = first.replace(" -->", "," + ",".join(EXTRA) + " -->")
    text = first + "\n" + rest
if "督导裁定一" not in text:
    text = text.rstrip("\n") + "\n\n" + ADD
prompt.write_text(text, encoding="utf-8", newline="\n")
(ROOT / "dispatch/M8/REPAIR-01/F03/ruling-1.md").write_text(ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size, "| write", order["write"])
