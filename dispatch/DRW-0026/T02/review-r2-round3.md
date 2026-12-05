**结论：T02 r2 不建议验收。** 代码／测试侧仍有 **3 条 P1、5 条 P2**，未发现 P0。影响最大的是：缺少可验机器块的已闭图仍可能通过阶段门禁；字节摘要不符的里程碑计划补审可能被销账；已由新版验收清掉的延期债可能被迟到的旧事件重新挂账。

本轮只读源码、图纸、PRD 和评审记录，未修改文件、未运行测试套件。以下均为静态复现路径，不是实跑结果。四个生产文件均未超过 400 行。

**Round 2 逐项复核**

| 上轮项 | 结论 | 核对结果 |
|---|---|---|
| R2-P1-1 | 部分关闭 | 活跃 M10 图、未闭环 pending、队列与账本 pin 冲突均会拒绝；损坏队列仍有一条放行路径，见 ④。 |
| R2-P1-2 | 未关闭 | 未激活、无注册里程碑的 M9 图已拒绝；已闭图缺可验块仍可能被跳过，见 ①。 |
| R2-P1-3 | 已关闭 | `src/codist/ledger_close.py:83` 直接比较确认事件摘要与计划内容哈希；缺摘要即拒绝，未再合成摘要，并调用督导的 `exhaustion`。 |
| R2-P1-4 | 实现已关闭 | `src/codist/ledger_close.py:61` 与 `src/codist/ledger_view.py:93` 都忽略无归属的裸生命周期事件。`tests/test_ledger_query.py:1599` 覆盖了该投影分支，但传入的是手工拼接事件流，不是从磁盘读取的历史验证链。 |
| R2-P1-5 | 部分关闭 | 未来 rev2 不能再让错误的 rev1 字节摘要通过；但当前工作稿仍能反向制造历史欠账，且新增测试没有验证摘要分支，见 ⑤、⑧。 |
| R2-P1-6 | 部分关闭 | rev2 欠账仍在表中时，迟到的 rev1 `skipped` 不再删除或覆盖它；销账后的版本记忆及恢复提示仍有问题，见 ③、⑥。 |
| R2-P2-1 | 已关闭 | `src/codist/ledger_close.py:36` 依次检查工作稿、归档的 id、rev、机器块哈希；同版工作稿哈希不符会继续尝试归档。 |
| R2-P2-2 | 未关闭 | 新反例有独立 rev1 欠账，也省略了注册里程碑，但真实工作稿使篡改归档仍不可达，见 ⑦。 |
| R2-P2-3 | 识别已修，销账未修 | `milestones/PLAN` 的 `unreviewed` 条目已能列出；`reviewed` 条目却可能未经字节核验就消失，见 ②。 |
| R2-P2-4 | 已关闭 | `src/codist/ledger_close.py:259` 在集合成员判断前拒绝非字符串 `schema`；`tests/test_ledger_query.py:1614` 明确断言指定错误码、退出 2、stdout 为空。 |
| R2-P2-5 | 已关闭 | `src/codist/ledger_close.py:223` 按 `(from, to)` 拒绝重复边；反例的两行字段均合法，只改变理由，确实命中查重判据。 |
| R2-P2-6 | 督导遗留 | W-05 合同冲突单列，不计入代码／测试 finding；报告落盘状态见末段。 |

**剩余及新增 Findings**

1. **P1｜缺可验块的已闭图仍可放行。** `src/codist/ledger_close.py:149`；合同：`DRW-0026/W-03`、`AC-195/c2`。让已闭图 A 独自覆盖 M9，再加入已闭图 B：B 的注册写有 `milestone="M10"`，但工作稿和归档均不可验。B 的空块先回退到注册里程碑，随即因不是 M9 而 `continue`，到不了第 151 行的缺块拒绝。结果是仍打开 L4 债表，不符合“已闭图缺可验块一律拒绝”。

2. **P1｜错误的计划补审摘要可以销债。** `src/codist/ledger_close.py:288`、`src/codist/ledger_close.py:295`；合同：`AC-195/c2`、`R4`。对已确认的 `PLAN/rev1` 建立 `reviewed` 债项，提供一份其他字段、上游 pin 均合法的 `@2` 报告，仅将制品 `sha256` 换为不匹配的 64 位摘要。新增索引使注册查找成功，但 `src/codist/review_debt.py:114` 没有 `milestones` 快照布局，`src/codist/review_debt.py:946` 因路径为空跳过字节校验；L4 的额外复核又仅针对 drawing。该条目因此可从清单消失。

3. **P1｜迟到的旧版 deferred 可复活已销债务。** `src/codist/ledger_close.py:349`、`src/codist/ledger_close.py:359`；合同：`AC-195/c2`、`R5`。依次记录 rev2/T02 `skipped(deferred)`、rev2/T02 `accepted`、迟到的 rev1/T02 `skipped(deferred)`，其余任务正常终态。`accepted` 将条目整个删除；旧事件到达时 `existing is None`，版本保护失效。阶段按 rev2 判定已验收，债表却重新列出 rev1/T02。

4. **P2｜断链的队列文件被当成空队列。** `src/codist/ledger_close.py:92`；合同：`DRW-0026/W-03`、`R6`。在其余条件均满足的 close 工作区，让 `run/supervisor/queue.json` 成为目标不存在的符号链接。`src/codist/supervisor_queue.py:241` 将读取时的 `FileNotFoundError` 转为空队列，L4 随即放行。此处没有像受管债表那样区分“路径不存在”和“路径存在但损坏”。

5. **P2｜当前工作稿漂移会把真实历史补审重新列为欠账。** `src/codist/ledger_close.py:261`；合同：`AC-195/c2`、`R17`、`R22`。在 T 保留有效 rev1 `@2` 报告和匹配其字节摘要的真实 rev1 归档；T 后仅修改同版工作稿的机器块，再回放 T。阶段门禁可回退到真实归档，但补审先按当前工作稿得到 `RETRO_CODE` 并立即返回 `True`，根本不会用归档核对报告。原本已消费的债务重新出现。

6. **P2｜rev1 的恢复提示仍可挂到 rev2 欠账上。** `src/codist/ledger_close.py:340`、`src/codist/ledger_close.py:362`；合同：`AC-195/c2`、`R5`。保留没有 `resume_after` 的 rev2/T02 deferred，再追加迟到的 rev1/T02 deferred，指定 `resume_after=T01`，且 rev1/T01 已验收。债表正确保留 rev2，但提示只按 `(drawing_id, task_id)` 合并，未比对 `revision` 或 `skip_seq`。结果是没有恢复条件的 rev2 行也会得到 `ready_to_resume=true` 和 rev1 的 `accepted_seq`。

7. **P2｜篡改归档的反例没有读取该归档。** `tests/test_ledger_query.py:1203`、`tests/test_ledger_query.py:1219`；合同：`AC-195/c2`、`R15`。夹具先写入哈希匹配的 `DRW-0002.md`，之后只篡改归档。解析器在首个候选工作稿处已经返回；即使单独移除归档候选的哈希校验，第 1230 行的欠账断言仍会通过。该测试不能证明篡改归档不会隐藏债务。

8. **P2｜未来升版反例在字节检查之前已经失败。** `tests/test_ledger_query.py:1241`；合同：`AC-195/c2`、`R15`、`R17`。`bad_at2` 缺少 `mode`、`stage`、`findings` 等 `src/codist/review_schema.py:308` 规定的必填字段。升版前后都会因报告形状错误得到 `unconsumed=true`；即使删除 `src/codist/ledger_close.py:263` 的截止时刻字节复核，两次断言仍成立。要隔离该判据，报告除字节摘要外必须有效。

**督导遗留 P2-14：单列，不计入下方计数。** `dispatch/M9/DRAW-M9B/DRW-0026.draft.md:343` 仍将“非 close”和“close 时债表损坏”都写成退出 3 且不读表；测试对后者要求表专属错误、退出 2。本轮不要求 worker 改图。另已核对当前任务目录：仅见 `report.md`，未见 `dispatch/DRW-0026/T02/report-r2.md`，因此不能确认“已在该报告单列上报”。

P0=0, P1=3, P2=5, P3=0