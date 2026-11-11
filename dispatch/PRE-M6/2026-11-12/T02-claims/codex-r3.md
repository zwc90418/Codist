## 结论

可接受。本轮仅静态复审；未运行测试套件，未修改文件、未提交。

## r2 修复核对

- **P1：已修** —— [report.md:14](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/report.md:14) 分别保留 r1、r2 的实际发现计数，r3 明确标为待跑，最终计数不再提前宣告为零。
- **P2 baseline：已修** —— [refresh.py:407](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:407) 分别计算 `changes = baseline → proposed`、`pending = current → proposed`；`current` 与 `proposed` 独立深拷贝。`print_report` 的当前待修计数来自 `pending`；历史差异计数来自 `changes`，仅在无待修且存在显式基线差异时显示。`main` 在刷新后 strict 无 findings 时，仅按 `pending` 返回检查退出码。因此，即使有效 baseline 恰好等于 proposed，当前文件仍缺 `kind` 等字段时，**`--check` 仍返回 1**；刷新后仍有 findings 则返回 2。
- **P2 数字：已修** —— [receipt.md:31](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/receipt.md:31) 已写为 **51 = 34 prd + 17 out_of_scope**；第 51 行起明确区分 `stats.clauses=1203` 与 verdict 分项之和 **1129 = 697 + 432**。

`pending` 用于当前待修报告、检查退出码及是否保存；`changes` 用于历史报告，未发现影响判定的混用。同时指定 `--emit --check` 时，auto baseline 仍选 HEAD，但 [main:606](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:606) 在保存和生成报告之前返回，不会写入 claims 或报告文件。

## 新发现

### P0

无。

### P1

无。

### P2

无。

### P3

无。

## 计数

P0: 0 / P1: 0 / P2: 0 / P3: 0