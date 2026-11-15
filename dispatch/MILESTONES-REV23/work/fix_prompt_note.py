"""把 `prompt.md` 里上一轮追加的「定稿补记」整段替换为按最新证据写的版本。

只动 worker 自己追加的那一节（从 `## 定稿补记` 到文件末尾）；派工合同原文与「更正」段
（`check` ≠ ARCH 确认门）一字不动，只在新补记里声明它被取代。
"""

from __future__ import annotations

from pathlib import Path

PATH = Path("dispatch/MILESTONES-REV23/prompt.md")
MARKER = "\n---\n\n## 定稿补记"

NEW = """
## 定稿补记（worker 补记 / ANNOTATION）：pin 定为 PRD rev33 / ARCH rev19；ARCH 门现为 `none`

本节**取代**上文「更正」段的证据描述与「major hold 未清」结论——那两句对应当天的
rev32/rev18、以及 rev33/rev19 尚无影响面记录时的中间状态，现在都不代表当前事实。
`check` 不调用 `arch_gate_report` 这条结构结论仍然成立。

**pin（= 运行时最新已注册版本，以打印为准）**

| pin | 值 | 来源 |
|---|---|---|
| `prd` | `PRD-0001` rev `33` / `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5` | 账本 `prd.registered` seq244（内容与 rev32 逐字相同，只改 `revision`/`confirmation`） |
| `arch` | `ARCH-0001` rev `19` / `9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d` | 账本 `arch.registered` seq245（只把 PRD pin 换到 rev33，组件/模块/层/ADR 同 rev18） |

复核：`registered_content_hash('.','prd','PRD-0001',33)` = `133accf16225…`、
`registered_content_hash('.','arch','ARCH-0001',19)` = `9377c816663a…`，与机器块逐字一致。
`arch.rev=18` 现在会报 `E_MS_ARCH_STALE`，不能再钉。

**影响面与 ARCH 确认门（最新，已重采 `run/05-arch-gate.json|.txt`）**

- `(PRD-0001 rev33, ARCH-0001 rev19)` 的影响面记录已注册：
  `arch/impacts/PRD-0001.rev33__ARCH-0001.rev19.json`，`level=none`
  （两版之间 REQ/AC/组件/模块/层/ADR 无内容差异，`evidence.diff` 全为空集、
  `verified_content=true`）。
- `arch_gate_report` 现在两个 case 都是 `findings=[]`：
  不注入 `now` → `gate={"kind":"none","impact":"none"}`；注入示例时点 → 同样
  `gate={"kind":"none","impact":"none"}`。
- 因此：**没有 major hold，也不需要 M5C/M6 的 grant**。`GRANT-M5C-M6-2026-11-12` 与
  「hold 未清」只作历史（上一条补记写的正是那个中间状态）。
- `confirm` 仍由督导跑，并按**真实确认时点**重判，至少复核本节 `gate=none` 仍是当时的 gate。

**其他**

- 四条验收命令（check / propose / arch check / doctor）已在定稿 pin 上重跑并全绿
  （`run/gates.log`）。
- 按 rev32/rev18 评审的三轮记录**作废**，归档在 `superseded-rev32-pin/`（含旧 `report.md`
  与旧题面）；其中的文本修复都保留在定稿版本里。
- 本任务按**定稿字节**重评，评审记录绑定稿字节。
"""


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    index = text.index(MARKER)
    PATH.write_text(text[:index] + NEW, encoding="utf-8")
    print("rewrote 定稿补记；此前长度", len(text), "现长度", len(PATH.read_text(encoding='utf-8')))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
