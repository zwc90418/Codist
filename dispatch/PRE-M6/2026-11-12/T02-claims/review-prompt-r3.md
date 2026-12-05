# T02-claims 只读复审（r3，确认 r2 修复）

你是只读评审者。**不要跑测试套件**；只读文件，可以跑只读 `git` 命令。

先读 `codex-r2.md`，再核对本轮修复：

1. **r2 P1（report.md 提前宣告复审完成/计数）**：`report.md` 现在按轮次记 r1/r2，
   r3 标为待跑；最终计数是否已不再提前宣告？
2. **r2 P2（`--check` 用 baseline 算退出码可能漏报）**：`refresh.py` 是否已把
   `pending = current → proposed` 独立计算，并让 `--check` 只看 `pending`？
   指定一份“恰好等于 proposed”的有效 baseline 时，当前文件仍有待修差异是否仍会 exit 1？
   请静态核对 `build` 里 `pending` 的来源、`print_report` 的两个计数、`main` 的退出码。
3. **r2 P2（收据数字）**：`receipt.md` 是否已改成 51 条 = 34 prd + 17 out_of_scope；
   `stats.clauses=1203` 与 verdict 分项之和 1129（697+432）是否分开写清？
4. 有没有因这些修复引入的新 P0/P1/P2？特别是 `pending` 与 `changes` 混用、
   `--emit` 与 `--check` 同时给出时的行为。

输出：

```
## 结论
（可接受 / 仍不可接受）

## r2 修复核对
- P1: 已修 / 未修 —— 依据
- P2 baseline: ...
- P2 数字: ...

## 新发现
### P0 / P1 / P2 / P3
（没有就写“无”）

## 计数
P0: n / P1: n / P2: n / P3: n
```

不要改文件，不要 `git commit`。
