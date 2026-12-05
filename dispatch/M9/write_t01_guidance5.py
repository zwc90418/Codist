import json
import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")

from codist import supervisor_preview

TEXT = """# DRW-0045/T01 只补红证与报告（代码已收敛，不许改实现）

## 本班职责

上一轮代码已收敛：自审第 2 轮 `pass-with-notes`（0 个 P0、0 个 P1），四条目标项全部核销，绿门禁全通过。
督导卡在最后一个机器判据上：报告里没有**可机器核对**的红证记录行。本轮只做两件事——
把红证落成可核对的形状、把报告改成可核对的形状；**`src/` 与 `tests/` 一行都不许改**。

## 一、红证落地（不许重新跑红、不许改字节、不许改时刻）

1. 取**首次派工**那次运行的红证日志（见只读引用里那条 `c01.log`，退出 1，说明新用例在实现之前是红的），
   逐字节复制到本任务目录下的 `run/C-01.out`。复制必须保留原始修改时刻（例如用 `shutil.copy2`），
   严禁用编辑器重写、严禁改内容、严禁把时刻改成现在。
2. 这份文件的原意是证明「先红后绿」：它必须早于本次改动涉及的所有实现文件。三份实现文件的最后修改
   时刻都晚于它，所以顺序成立；如果你发现不成立，停下来写清哪份文件破坏了顺序，不要篡改时刻。
3. 机器会核对：文件字节的 sha256、退出码、以及「早于实现」三件事。退出码按首次红跑记为 1。

## 二、报告改形（只动这一处）

报告里的红证行必须让机器读得出来，规则是：同一行里首列**只有一个门禁编号**，同一行里恰好一个
`run/*.out` 路径、一个退出码、一个 64 位十六进制摘要；编号那一列不能带任何括号说明。

示例形状（内容按你的真实数据填）：`| C-01 | run/C-01.out | 1 | <完整 sha256> |`

- 报告的其余内容保持上一轮结论：自审 `pass-with-notes`、四条目标项已核销、绿门禁证据不变。
- 说明性文字可以另起段落写，但不要把括号说明塞回编号列。
- 摘要取值要与回执里 C-01 那条一致；回执按本轮门禁结果重新生成。

## 三、门禁与收尾

- 照常跑绿门禁 C-02、C-03、C-04 并落证据；C-01 只登记上面那份历史红证，不要重新执行。
- 自审走桥，轮次 1 到 3；代码没有改动，若评审因「无改动」无法出报告，把评审的拒绝原因原样写进
  报告并停下，不要为了凑评审去改实现。
- 写报告后按正常路径收尾（ready_to_accept）。不许改判据、不许改断言、不许动写集外文件。

## 只读引用

- run/workers/ca92d493986741f7abd1e0b2dcf0072a/c01.log
- run/workers/b1a1fb65c90446919c0d049ee12a477c/receipt.json
- reviews/D-f4f5c2117e25450fbc5a100f297896c4-r2.json
- src/codist/review_channel.py
- tests/test_review_bridge.py
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0045", "T01", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0045/T01/task_guidance.md").stat().st_size, "bytes")
