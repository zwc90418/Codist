VERDICT: changes-requested
P0=0 P1=0 P2=1 P3=0

## Findings

**P2：F4 部分负例绑定了错误的业务测试，退出 0 不能证明声明的拒绝条件。**

- [drawings/DRW-0016.md:834](/F:/codist/drawings/DRW-0016.md:834)：W-22 声明验证「缺 macro 被拒」，但 `ArchReview.test_c1` 构造的是缺 micro，且明确断言 `arch_macro` 通过（[tests/test_m6_review.py:2453](/F:/codist/tests/test_m6_review.py:2453)）。
- [drawings/DRW-0016.md:864](/F:/codist/drawings/DRW-0016.md:864)：W-24 声明验证「反模式命中却缺对应码」，但 `MilestoneReview.test_c1` 验证的是 `to_state` 不可证，调用 `milestone_delta`；真正对应的是 `test_c4`（[tests/test_m6_review.py:2746](/F:/codist/tests/test_m6_review.py:2746)）。
- [drawings/DRW-0016.md:879](/F:/codist/drawings/DRW-0016.md:879)：W-25 声明验证「weak/unverifiable 缺替代验证」，但 `DrawingReview.test_c1` 验证 AC 漏覆盖；真正对应的是 `test_c2`（[tests/test_m6_review.py:2832](/F:/codist/tests/test_m6_review.py:2832)）。

**修法：**W-22 绑定真实验证缺 macro 的探针；W-24 改绑 `MilestoneReview.test_c4`；W-25 改绑 `DrawingReview.test_c2`。同步负例说明、重签摘要及干跑证据。这些方法虽都存在，却尚未满足「进入所声明目标业务判定」的要求。

## 核对表

1. **版本/pin：通过。** `@7`、rev5、M6、12 个任务；顶层及全部任务 PRD pin 为 rev33 `133accf1…`，ARCH 为 rev19 `9377c816…`，与注册事实、计划一致。
2. **confirmation：当前快照自洽。** 四键闭集、supervisor、授权引用及带时区时间均符合。独立重算为 `3ad6d405c5c5b754a3e358f93906f6deb21f6772305079183249e0cb1517c94f`，与文件一致；提示中的 `af1393b7…` 已不是当前值。
3. **F1：通过。** 五类 type 含 `code`；C-02 对齐 `ReviewEntry.test_c1…c5`，具有正向入口和共用报告契约断言。
4. **F2：通过。** 明确先签后评、绑定含 confirmation 的完整文件；三个测试覆盖有效及两种 stale，未修改注册门哈希口径。
5. **F3：通过。** 六条 C-01 保留 `expect_exit=1`，均有同任务同命令的绿灯配对；行为探针和 `pair_id` 消费逻辑成立。
6. **F4：未通过。** W-16/W-17 的 CLI、拒绝码及 41 findings 夹具已对齐；W-22/W-24/W-25 仍有上述证据错绑。
7. **F5：通过。** 四个任务的 machine expected 已按实际执行入口拆分。
8. **冻结面：核心集合保留。** scope、milestone、任务 ID、REQ/AC 集合一致，未将原 red 步骤改绿。`prd/arch/src/` 及其他图纸无当前差异；工作区另有督导 `operator.override` 账本追加，不能表述为整个工作区账本未变。
9. **干跑：有保留项。** 51 步列出命令、退出码和摘要；记录 6 条修前 red、44 条 green，T04/C-02 明确待评审落盘后复跑。当前绑定 `3ad6d405…`。
10. **可验证性：部分通过。** AC 命令目标存在，新增测试含真实行为断言，未新增拒绝码；上述 wiring 负例尚不能证明所声明事实。

本次未运行测试或 `codist.*` 命令，未修改文件或账本。