**结论：T02 r2 暂不宜验收。** Round 3 的 3 条 P1 均已关闭。5 条 P2 中，2 条已关闭，1 条实现已修但回归测试未覆盖原故障，2 条仍有可达的相邻反例。本次仅做静态复核，未修改文件、未运行测试套件。

| Round 3 项 | 判定 | 复核结果 |
|---|---|---|
| P1-1 | 已关闭 | `src/codist/ledger_close.py:149` 先拒绝不可验的已闭图，再按里程碑过滤。`tests/test_ledger_query.py:1683` 的 M10 反例还禁止打开债表。 |
| P1-2 | 已关闭 | `src/codist/ledger_close.py:259` 同时核对计划原始字节的摘要、长度和确认事件的 `plan_digest`。错误摘要不再销债。 |
| P1-3 | 已关闭 | `src/codist/ledger_close.py:345` 的最高版本记录独立于债项；rev2 验收清掉债项后，迟到的 rev1 延期仍被忽略。 |
| P2-4 | 实现已修，测试未闭 | `src/codist/ledger_close.py:91` 能拒绝断链和目录，但新增用例不能检出原来的断链回归，见 ③。 |
| P2-5 | 部分关闭 | 工作稿**机器块**漂移时可回退归档；只有 Markdown 正文字节漂移时仍误报欠账，见 ①。 |
| P2-6 | 部分关闭 | 四元组匹配消除了旧提示误挂到新版的假阳性，但旧事件仍能压掉新版有效提示，见 ②。 |
| P2-7 | 已关闭 | `tests/test_ledger_query.py:1247` 将工作稿置为 rev2；rev1 注册不带里程碑，必须检查被篡改的归档。若信任其 `M8`，第 1277 行的留债断言就会失败。 |
| P2-8 | 已关闭 | `tests/test_ledger_query.py:1191` 校验报告 schema；`tests/test_ledger_query.py:1289` 先断言正确摘要可消费，再只换 `sha256`，验证未来升版前后均不消费。 |

**剩余代码／测试 findings**

1. **P2｜真实归档字节匹配，已消费的补审仍会重新挂账。** `src/codist/ledger_close.py:253`；合同：`AC-195/c2`、`R17`、`R22`。保留与 rev1 报告完全匹配的归档，在截止时刻 T 后仅给同版工作稿追加一行围栏外正文，再回放 T。机器块哈希不变，`src/codist/ledger_close.py:40` 直接返回工作稿；调用方发现其字节摘要不符便返回 `unconsumed=True`，不再尝试匹配报告的归档。现有正例改的是机器块，未覆盖这条路径。
2. **P2｜迟到的旧版延期可使新版漏报 `ready_to_resume`。** `src/codist/ledger_close.py:337`；合同：`AC-195/c2`、`R5`。令 rev2/T02 延期并指定 `resume_after=T01`，rev2/T01 已验收；再追加同图 rev1/T02 的带依赖延期。`src/codist/deferred_resume.py:231` 在生成提示时仍按 `(owner, task_id)` 覆盖 rev2 候选。L4 的四元组能拒绝旧提示，却拿不到已被覆盖的新提示，最终把本应为 `True` 的 rev2 行输出为 `False`。
3. **P2｜目录反例不能证明队列断链会被拒绝。** `tests/test_ledger_query.py:1700`；合同：`DRW-0026/W-03`、`R6`、`R15`。静态反证：即使移除新增的文件类型检查，读取目录仍会走 `src/codist/supervisor_queue.py:243` 的 `OSError` 分支，现有退出码 2 和错误码断言照样成立。原故障是断链触发第 241 行的 `FileNotFoundError`，被当作空队列；新增用例未区分这两条路径。

**督导遗留 P2-14**：`dispatch/M9/DRAW-M9B/DRW-0026.draft.md:343` 的 W-05 退出码表述冲突单列，不计入代码／测试 finding。当前尚无 `report-r2.md`，符合最终评审落盘后才写报告的顺序。

P0=0, P1=0, P2=3, P3=0