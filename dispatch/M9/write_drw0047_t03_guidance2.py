import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T03 第二轮：只写报告，不再改实现

## 上一轮为什么判失败

不是你的写越界。宿主侧收尾审计在整仓扫描时，撞上 5 个不可读的临时目录（`codist-host-code-*` 与
`codist-probe-*`，都是测试跑快照时留下的），把「扫不动」当成违规上报，于是判了 `BLOCK_WORKER_DENYLIST`。
审计记录里 `changes` 是空数组，没有任何真实改动。那些目录已由督导移出仓库，扫描现在是干净的。

你写不出报告的直接原因也查清了：那轮结束时报告文件确实存在，但你的会话读不到它。这一轮督导已核对过
那份评审：结论 `pass-with-notes`，只有 1 条 **P3**（累计预算用例覆盖不到「先读完再拒绝」的回归），
不阻断。P3 照实记进报告即可，不用修。

## 本轮只做三件事

1. 复核门禁证据仍然对得上：`run` 目录里的 C-01 到 C-05 五份输出、退出码、sha256。
2. 写 `report.md`（首行 `STATUS: done`）与收据，把网关表逐行写全：每行首列只写门禁编号，
   同行恰好一个证据文件、一个退出码、一个 sha256。
3. 发布 `ready_to_accept`。

## 红证的铁律

`C-01` 是**实现改动之前**采到的红证，必须原样引用、原样保留。现在代码已经修好，重跑它只会得到绿色，
那会毁掉红证并让验收卡死。照抄上一轮表里的 C-01 行（退出码 1，sha `b29d3171…`），不要覆盖那个文件。

## 不要做的事

- 不要再改 `src/codist/review_channel.py` 或测试；实现已定稿（1402 行，净减 8，既有断言 623 条逐字保留）。
- 不要重采 C-01；不要为了「跑绿」去动任何证据文件。
- 不要回退三处报告夹具（图纸例外已登记）。
- 不做 Git 写操作，不改账本、图纸、评审记录。

## 只读引用

- dispatch/DRW-0047/T03/blocked.md
- src/codist/review_channel.py
- tests/test_review_bridge.py
- run/inbox/77315252459549ec88d34860541b2d86.done.json
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T03", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T03/task_guidance.md").stat().st_size, "bytes")
