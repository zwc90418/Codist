CONCLUSION: fail
FINDINGS: 1

severity | id | path:line | 证据 | 为什么 | 怎么修
---|---|---|---|---|---
P1 | R17-08 | [drawings/DRW-0003.md:542](/F:/codist/drawings/DRW-0003.md:542) | `drawing.py:82` 挂载的是 `check_milestone`；它在 `prd_revision.py:763` 调用私有 `_closed_milestones`，未调用 W-11 声明的公开 `closed_milestones`。新负例在 `test_prd_revision_closed.py:73` 执行 `scan`，其错误来自 `scan_report → _stale_verdict`。 | 只改 `from` 仍未接成真实边。负例确实断言 `E_PRD_HASH_MISMATCH`，但验证的是扫描路径的历史 pin 判定，不能证明所声明的注册调用链。 | W-11 接到实际 `prd_revision#check_milestone`，同步 T06 属主声明；负例使用前置未收口的注册门场景并断言 `E_MILESTONE_NOT_READY`（现有 `test_prd_revision.py:601` 可参考）。保留公开消费者及历史 pin 的独立验收。

NOTES:

- **R17-09 已修复**：W-13 接到真实挂载点，负例与 `E_DECL_UNKNOWN` 一致。原 W-11/W-13 的 `closure#main` 假出边已移除，但 W-11 的新边仍有上述问题。
- **R17-07 已修复**：C-03、D-03、D-04 与测试断言一致；HEAD 哈希不符恢复成功，缺段、篡改、HEAD 序号越界拒绝。
- 确认 **26 步、24 交付物、13 wiring**；必需字段和 run 引用完整。`resolution_by` 与当前声明图的可达属主一致。对照留存版本，未发现删弱既有断言、交付物或 scope。
- **目前不放行**：尚有 R17-08，不能判为仅剩 R17-05。全量复跑仍可在评审记录落地后执行，本轮不因该后置步骤另行阻断。
- 全程只读；未运行测试、修改文件或使用 Git。