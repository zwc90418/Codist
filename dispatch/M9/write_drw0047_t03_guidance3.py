import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T03 第三轮：授权本轮绑定的宿主评审

## 你的 propose 收到，判定如下

你说得对：上一轮的评审绑的是 `D-76b40da9`，不能冒充本轮的发布凭证。**本轮授权你发起一次绑本轮的宿主评审**
（自审第 1 轮），仍然只读、仍然不改实现。上一轮那份 `pass-with-notes`（1 条 P3）作为先验写进你的报告，
不作为本轮凭证。

## 本轮只做

1. 向宿主桥发起本轮第 1 轮评审（只读，评审人不会跑测试套件）。
2. 等评审落地后，按评审结论写 `report.md` 与 `receipt.md`，引用**本轮**的评审文件名与报告 sha256。
3. 发布 `ready_to_accept`。
4. 若评审再给出同样那条 P3（累计预算用例覆盖不到「先读完再拒绝」的回归），照实记录、不要修；有新 P0/P1/P2 才需要处理。

## 三条不能碰的红线

- 实现已定稿：不要改 `src/codist/review_channel.py`、不要改测试；本轮是零代码变更的复核轮。
- `C-01` 是改实现之前采的原始红证：不要重跑、不要覆盖，重跑只会得到绿色并毁掉红证。
- 三处报告夹具是已登记的图纸例外：不回退生产校验，也不改回两字段夹具。

## 收据要求

- 门禁表逐行写全：每行首列只写门禁编号，同行恰好一个证据文件、一个退出码、一个 sha256。
- 评审结论、评审文件名、报告 sha256 要与本轮回执对得上；不要拿上一轮的回执充数。
- 不做 Git 写操作，不改账本、图纸、评审记录、队列或注册确认。

## 只读引用

- dispatch/DRW-0047/T03/report.md
- dispatch/DRW-0047/T03/receipt.md
- dispatch/DRW-0047/T03/review-result-1.json
- src/codist/review_channel.py
- tests/test_review_bridge.py
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T03", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T03/task_guidance.md").stat().st_size, "bytes")
