## 结论

可接受

## r2 修复核对

- P1: 已修 —— [report.md:19-30](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/report.md:19) 按 r1/r2/r3 记录实际计数；r3 为 0/0/0/0，最终计数不再提前宣告。
- P2 baseline: 已修 —— [refresh.py:383-384](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:383) 独立计算 `changes = baseline → proposed` 与 `pending = current → proposed`；[main:582-583](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py:582) 的 `--check` 只看 `pending`。因此 baseline 恰等于 proposed 时，当前仍有待修差异会 exit 1。
- P2 数字: 已修 —— [receipt.md:31-32](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/receipt.md:31) 明确 51 = 34 prd + 17 out_of_scope；[receipt.md:51-52](/F:/codist/dispatch/PRE-M6/2026-11-12/T02-claims/receipt.md:51) 分开记录 `stats.clauses=1203` 与 verdict 合计 1129（697+432）。

## 新发现

### P0

无

### P1

无

### P2

无。`pending` 用于当前待修、写盘和退出码，`changes` 用于 baseline 历史报告；`--emit --check` 会在写盘和 emit 前因 `args.check` 返回，不产生文件写入。

### P3

无

## 计数

P0: 0 / P1: 0 / P2: 0 / P3: 0