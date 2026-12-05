**FAIL。** 最重要的问题是：`wake_packet.json` 已被取走时，代码仍可能发送唤醒，并把一个并非来自磁盘文件的哈希记为推送成功。本次仅做只读检查，未修改文件，未运行测试或门禁。

**阻断项**
- **P0｜判据 1–4、6：定向绿灯无法按派工书原命令复现。** `dispatch/M9/HOST-GOAL/prompt.md:69` 引用了仓库中不存在的 `tests.test_worker_channel`；下一行写的是 `codist.dispatch check-config`，实际入口是 `codist.supervisor check-config`。`dispatch/M9/HOST-GOAL/run/gates.log:398` 截断了实际单测模块清单。日志能证明有一次 119 项全绿，不能让下一位按合同重放同一组检查。应补录实际完整命令及对应退出码，不覆盖原日志。
- **P1｜判据 6：缺文件时仍发送摘要。** `src/codist/supervisor_wake.py:80` 在文件不存在或路径是悬空符号链接时，绕过 `_read()`，改为哈希内存中的 `packet`。异步推送前文件若已被消费，仍会调用 `send_prompt`；若文件已被替换，又可能把旧包的 `at`、`trigger` 与新文件的哈希拼在一起。应只从一次安全读取取证，确认是待推送的包，否则走已有的 `push_fallback`。`tests/test_delegation_anchor.py:195` 写入的恰是回退算法会生成的字节，无法区分两种哈希来源。
- **P1｜判据 6：单参数 push 替身并非完全兼容。** `src/codist/supervisor_wake.py:106` 用属性真值决定传几个参数。普通单参数函数仍可用，但 `Mock(side_effect=push_one_arg)` 会自动产生真值属性 `_bind_root`，从而被传入两个参数；`TypeError` 随后被捕获并误记为投递失败。应只认可明确设置的标记，并补单参数替身断言。
- **P1｜判据 1：空值键丢失仍可绿。** `tests/test_delegation_anchor.py:72` 用 `data.get()` 比较原值；空队列中删掉 `updated_at` 或 `active`，该断言仍把缺键当成 `None`。应直接比较包含锚点在内的完整预期对象。
- **P1｜判据 2：最终 stdout 记录的字段名没有被验证。** `tests/test_delegation_anchor.py:126` 只在整段 stdout 中查找字段**值**。即使最终记录删掉或改错两个键名，只保留值，测试仍绿。应截取最终记录，断言两个完整的 `key=value`；`.channel.json` 的键值断言可保留。
- **P1｜判据 4：测试没有锁定“其余内容不变”。** `tests/test_delegation_anchor.py:170` 只检查旧首句前缀和几个段名；删掉下一句禁止自行验收的指令，测试仍绿。本次生产 diff 确实只加了首行，但应把去掉首行后的完整提示词与同一夹具的基线逐字比较。

**已核实**
- 判据 5：评审期间出现的账本、图纸及 `tests/support.py` 等改动已归入独立提交 `3aa12a1`，未计作 R1 越权。R1 实现差异为指定的 9 个已跟踪文件及 1 个新测试；未见硬编码机器路径、真实凭据或隐藏 AST。`QueueState.document()` 与 wake schema 均未改。
- 五个文件实际行数：`supervisor.py` 396、`worker.py` 400、`supervisor_wake.py` 351、`supervisor_queue.py` 367、`doctor.py` 1061，均未超限。日志中的 `doctor.py lines=1007` 不是当前物理行数。
- 假 HTTP、假 probe、假 push 均接到了实际调用边界。正常文件路径下，显式 root 和 `WakeService` 绑定 root 均有效；缺任一所需 `DSH_*` 变量仍返回 `None`。规则版本为 2，STALE 夹具仍断言版本 1，坏 digest 用当前版本隔离验证 DRIFT。模板两条新硬规矩齐全，可执行示例无裸 `codex exec`。
- 已有收据确实记录了 5 FAIL、随后定向 104 项和 119 项全绿、`supervisor check-config` 退出 0，以及两轮各 13 道 M8 门禁全部退出 0。这些记录与上述未覆盖分支并不矛盾。

P0: 1, P1: 5, P2: 0, P3: 0  
结论：**FAIL**