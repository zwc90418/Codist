**P0=0，P1=0，P2=1，P3=1。** r1 第 1、3 条可关闭，第 2 条仍缺 `impact check` 的时钟回归保护；未发现新增 fail-open 或第二套判定时钟。

本轮只读评审，未运行测试、修改文件或提交；以下“会变红”均为静态推断。

| 严重度 | 文件:行 | 问题 | 修法 | 回归保护 |
|---|---|---|---|---|
| P2 | [impact.py:541](/F:/codist/src/codist/impact.py:541)、[test_arch_unblock.py:401](/F:/codist/tests/test_arch_unblock.py:401) | `impact check` 的默认取钟与传钟仍无有效授权测试。把 `check(root, now=now)` 回退为 `check(root)`，新增 `status` 测试不会覆盖；非法 `--now` 测试在解析阶段已返回。既有下限测试无授权，也抓不到该回退。 | 增加真实 `impact.main(["check", ...])` 测试：带未过期授权，默认取钟一次并正确识别授权；显式有效/过期时间不取系统时钟，分别验证诊断。 | 当前不足；r1 第 2 条部分修复。 |
| P3 | [review-task-r2.md:22](/F:/codist/dispatch/PRE-M6/2026-11-12/G1-grant/review-task-r2.md:22) | `record --write` 的过程收据待补。 | 按已约定补完整命令、`at`、退出码。 | 内容校验不能证明历史命令确实执行；本轮仅记录，不阻塞。 |

其余修复与回归保护如下，测试均位于 [test_arch_unblock.py](/F:/codist/tests/test_arch_unblock.py)：

| 对应回退 | 静态判断会变红的测试 |
|---|---|
| 图纸端再次把授权错误全部改写为 HOLD | `DrawingClockInjectionTest.test_grant_removes_the_drawing_hold_until_it_expires`、`test_bad_grant_shape_keeps_the_hold_and_its_code` |
| closure check/confirm 删除默认取钟或漏传时间 | `ClockInjectionTest.test_check_and_confirm_take_the_default_clock_once` |
| confirm 把证据收集移到过期授权判定之前 | `ClockInjectionTest.test_confirm_blocks_before_collecting_evidence_when_expired` |
| drawing CLI 或 list/full 分支漏传时间 | `DrawingClockInjectionTest.test_cli_list_and_full_branches_both_inject_the_clock` |
| drawing 默认不取钟，或显式时间仍取钟 | `DrawingClockInjectionTest.test_default_clock_is_taken_once_and_explicit_now_skips_it` |
| impact status 删除默认取钟或漏传时间 | `ClockInjectionTest.test_impact_status_uses_the_default_clock` |
| 删除 r2、缩回旧集合、修改等级或破坏 evidence | `WidenedRepoRecordTest.test_g1_record_is_the_union_of_r1_and_prd_candidates` |

[图纸错误映射](/F:/codist/src/codist/drawing_arch_pin.py:537) 已正确保留授权诊断的 code/path；新增测试直接锁住了 code，path 本轮通过代码核对。`active_grants` 仍将过期、坏形状、缺时钟授权排除；新增 findings 只附加在既有 hold 上。系统取钟集中在 `now_iso()`，各 CLI 将同一个值传入判定链。

**r2 仍然只加宽且保持 minor。** components 为 9→10，modules 为 7→21，drawings 为 0→2，milestones 保持 M5C/M6；没有删除旧项。`revision=2`、`decided_by=supervisor`、原 `capability_ref` 均符合要求，`at` 带时区。

evidence 与 r1 相同；工具生成路径仍重算 diff 与摘要，新测试通过 `validate_against_record` 和 `verify_content` 校验摘要及正文一致性。因此内容和校验路径符合要求；实际执行 `record --write` 的来源证明按上述 P3 留待收据。