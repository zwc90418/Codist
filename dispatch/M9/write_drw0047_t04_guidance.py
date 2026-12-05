import pathlib
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, "src")
from codist import supervisor_preview

TEXT = """# DRW-0047/T04 收尾：修 F-07（替换包收据重试）

## 本班职责

T02 已验收，评审留了一条 P2 没修：`F-07`。本班只修这一条，不动 T02 已验的其它分支。

## 一、F-07 是什么

`src/codist/supervisor.py:117` 的 `pend_ok` 与 `owned` 先要求「磁盘上的包与本次要写的包逐字相等」。替换场景下：

1. 先把新包 blk2 写进 `wake_packet.json`；
2. 紧接着写收据 `wake-delivered.json`，这一步失败；
3. 恢复时磁盘上已经是 blk2、收据仍指向 blk1；重试既过不了「包字节相等」，替换身份也匹配不上旧的，
   于是报 `unrelated wake_packet.json already exists`（conflict），这条路径再也回收不了。

## 二、怎么修（评审给的方向）

不要再要求重建出来的包字节相等。改成按**磁盘包的 sha256 + block_id + target + 替换身份**核对持久化意图：
三者都对得上，就直接补交磁盘那个包的收据，让恢复路径能继续走。只动这一处判断，别改回执字段、别加开关。

## 三、硬边界

- `src/codist/supervisor.py` 现在正好 400 行、上限 400：**净增必须 ≤0**，用替换既有条件的方式改。
- 本图禁写的两个督导模块（唤醒与预检）一个字都不能动。
- 既有断言一条不删、不放宽；只许新增用例。
- 先红后绿：先加一条第二笔写入失败的用例，跑出红证，再改实现。
- 不做 Git 写操作，不改账本、图纸、评审记录、队列或注册确认。

## 四、门禁与证据

- C-13（红）：`py -m unittest tests.test_supervisor_authority tests.test_supervisor_adhoc tests.test_next tests.test_supervisor_wake`
  退出 1，新增用例失败；
- C-14（绿）：`py -m unittest tests.test_supervisor_wake` 退出 0，套件全绿；
- C-15（绿）：`py -m codist.arch check` 按图纸 C-15 的完整命令与参数跑，退出 0、findings 为空。

红证必须早于被改实现文件的最后修改时间，落在本任务目录的 `run/` 下；每个门禁行首列只写门禁编号，
同行恰好一个证据文件、一个退出码、一个 sha256。

## 五、写 code bundle 时注意（上一轮踩过）

`code-bundle.json` 的 `code_facts.arch_check.output` 与 `code_facts.tests.gates[].output` 请写成
**任务目录下的稳定证据路径**（例如 `dispatch/DRW-0047/T04/run/C-13.out`），不要写成按 run id 分层的
worker 运行目录路径。写成后者时，评审会按老 run 认 worker 通道，判不出独立性，验收会被 `E_CAPABILITY` 拒。
`files`、`diff_hash`、`changed`、`declared` 与源码绑定必须与工作树逐字节对得上。

## 六、评审与收尾

自评审走宿主桥、第 1 轮；评审落地后再写 `report.md` 与 `receipt.md`，引用本轮回执与报告 sha256，
然后发布 `ready_to_accept`。若报告打不开（宿主评审产物的 DACL 有时受限），用桥回执字段记账即可，
findings 分类留给督导验收复核；不要凭猜写结论。
"""

root = pathlib.Path(".").resolve()
now = datetime.now(ZoneInfo("Asia/Shanghai"))
receipt = supervisor_preview.write_task_guidance(root, "DRW-0047", "T04", TEXT, now=now)
print(receipt)
print("written:", (root / "dispatch/DRW-0047/T04/task_guidance.md").stat().st_size, "bytes")
