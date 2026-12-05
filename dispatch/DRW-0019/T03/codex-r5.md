结论：fail  
P0: 0 / P1: 2 / P2: 0 / P3: 2

本轮只读，未修改文件、写账本或运行测试套件。独立内存探针对照了真实 argparse 与正式 `check_skills()`：r4 的原始复现已修复，但以下边界仍未关闭。

## P0（阻断，必须修）

无。

## P1

- **父层 `--help` 仍被误拒，r4 P1-1 未完全关闭。**  
  位置：[doctor.py:945](/F:/codist/src/codist/doctor.py:945)、[doctor.py:950](/F:/codist/src/codist/doctor.py:950)。  
  复现：`{python} -m codist.prd --help`、`{python} -m codist.drawing registry --help`、`{python} -m codist.sources --help`。真实 parser 均退出 **0**，正式检查却报“需要子命令”。原因是子命令完整性检查先于 help 特例，父层永远到不了该特例。**AC-48 仍误阻断工具支持的命令。** 应允许合法路径上的 help 省略后续子命令，同时保留未知路径与非法开关检查；不能见到 help 就直接放行。

- **arity 无条件跳过 token，会吞掉非法开关。**  
  位置：[doctor.py:532](/F:/codist/src/codist/doctor.py:532)。  
  复现：`{python} -m codist.sources --root --frobnicate check`、`{python} -m codist.plan --root --frobnicate`。真实 parser 均退出 **2**；检查器却把 `--frobnicate` 当作 `--root` 的值跳过，正式 `check_skills()` 返回空 findings。**AC-48 的非法开关漏检仍存在，不属于已接受的未知条件并集边界。** 应按 argparse 的参数边界消费值，不能仅凭 arity 跳过后续 token；补缺值后紧跟未知开关的正式入口对照断言。

## P2

无。

## P3（记录，不阻断）

- [receipt.md:178](/F:/codist/dispatch/DRW-0019/T03/receipt.md:178)：保留红色探针裁决 A。已披露固定失败不证明“实现前真实失败”，正确性由 green 证据承担。
- [receipt.md:174](/F:/codist/dispatch/DRW-0019/T03/receipt.md:174)：未知条件两分支并集边界已补齐披露；内存探针确认两侧开关均入树。按既定记录保留，不升级。

其余重点复核通过：`--no-strict` 与叶子层 help 正常；`prd frobnicate --help` 仍判漂移；未知开关默认 arity 0 的直接样例未漏判；前置 `--root .`、`--root=.`、`--json` 的合法命令通过，r4 两个假子命令样例拒绝。

规则四态、内存注入的确认阻塞与幂等、进度两次派生逐字节一致且未取墙钟均通过；PROGRESS 字节及修改时间未变。六片检查通过，人工 AC 保持 open，能力表原 359 项未变、仅追加 7 项。27 条证据哈希全部匹配，三个负例首行码及退出码正确；现存日志为 **76 tests / OK、2714 tests / OK**，本轮未重跑。