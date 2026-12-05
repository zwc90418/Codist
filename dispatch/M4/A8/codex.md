未发现 P0/P1；发现 1 条非阻塞 P2。

- **P2 — 最终写入未被第三份快照覆盖。** 位置：[coverage_check.py:1074](/F:/codist/dispatch/M4/A8/coverage_check.py:1074)、[最终写入:1280](/F:/codist/dispatch/M4/A8/coverage_check.py:1280)。`after_write` 在两个结果 JSON 和 `logs/coverage.txt` 写入之前取得，因此不是全部输出完成后的证据。已有路径校验与原子替换，未发现实际越界，故列 P2。**最小修法：**全部输出完成后再核对受保护摘要，变化则返回 3。

逐项复核结果：

| 检查项 | 结论 |
|---|---|
| A1 | 独立解析 PRD 机器块，确为 rev19、101 REQ／125 AC；脚本从数组现算。 |
| A2 | registry 共 95 条 revision 记录，去重后 13 个 drawing_id。 |
| A3 | 独立计算图纸 scope 并集与 PRD 交集：覆盖 85／101；差集为 16／24，与 JSON 完全一致。 |
| A4 | 未覆盖 REQ：M5=11、M6=5；AC 按所属 REQ 归属：M5=16、M6=8。 |
| A5 | 各里程碑 total 求和为 101／125，每组 covered+uncovered=total。 |
| A6 | 抽查 DRW-0001=10／11、DRW-0005（M2）=8／8、DRW-0014=12／17；机器块与 JSON 一致。收据未列单图计数，其汇总数字一致。 |
| B1 | 明确区分未覆盖计划项与已认领项，没有把 M5/M6 算入 covered。 |
| B2 | 实查 4 个 placeholder、16 条未清债务；明确没有宣称已评审。 |
| B3 | 明确写出 PRD rev19／ARCH rev4／DRW-0014 的待评审占位状态。 |
| B4 | 明确将 agent 评审归 M5、6 条作者体验归 M6。 |
| C1 | 已交付 JSON 有 25 条门禁，全部原生 exit 0、无回退；首尾行字段齐全，空输出对应空字符串。 |
| C2 | 25 份日志的命令、exit、首尾行、stdout/stderr 哈希逐条一致；三个指定关键门禁均存在。 |
| C3 | 13 张图全部逐张运行 `drawing check --stage list`。 |
| C4 | 11 条 `E_AC_UNREACHABLE` 均为 warn，原始输出完整，指向 M5/M6，exit 0。 |
| C5 | 门禁均通过实际解释器执行 `-m codist.*`。 |
| D1 | M4 投影 `ledger_seq=175`，摘要以 `837da70d…` 开头。 |
| D2 | 实查 seq175 为 M4 的 `milestone.closed`，事件摘要与投影一致。 |
| D3 | 独立重算 59 条 evidence：两个摘要分别为 `837da70d…`、`68644a96…`，均一致。 |
| D4 | 已说明 content_digest 来自投影重算；事件 payload 确实只有 milestone_id、evidence_digest。 |
| D5 | “未验”明确说明默认未重跑 closure，也披露了另一次可选重跑的摘要漂移。 |
| E1 | `--no-write` 复跑 exit 0，A8 外 Git 状态前后均为空。 |
| E2 | 账本仍为 175 行，末条 seq175，本次新增 0 事件。 |
| E3 | 已交付及复跑的 before/after 摘要、事件数、Git 状态一致；unchanged=true。 |
| E4 | 两个指定越界参数及 `..` 越界实跑均在门禁启动前 exit 3。全部输出均有真实路径、硬链接检查；真实链接副本测试未执行，见下述限制。 |
| E5 | 实跑保留 plan 原始 exit 1、锁权限错误及摘要；同一 derive/render 无锁回退通过，degraded=true，没有改写原始 exit。 |
| E6 | 写入统一使用临时文件与 `os.replace`；第三份快照的时间点问题见 P2。 |
| E7 | 两次 `--no-write` 结构化结果除 generated_at 外一致；两次默认落盘运行未独立复验。 |

前两轮 P0：输出越界与 plan 回退均已实跑验证；日志链接防护已核查源码，并对 `coverage.txt`、一个 gate 日志分别模拟符号链接和硬链接，四种情况均在启动门禁前返回 3。**模拟不等同于真实文件系统链接测试。**

验证限制：当前会话禁止写文件，因此未创建临时副本或执行默认落盘运行；`logs/determinism.txt` 的默认运行比较结论未作为独立实证。`py -3` 启动器不可用，复跑使用已验证的现有 Python 3.12.9 绝对路径。

HEAD 为 `12d18e1`，相对基线只有指定任务书提交。`report.md` 存在，`DONE.md` 按预期不存在。评审前后核对的 **221 个文件（含 A8 交付物）哈希全部不变**；未写文件、未提交 Git。

VERDICT: P0=0 P1=0 P2=1 ACCEPT