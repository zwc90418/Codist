# 独立复审（第三轮）：DRW-0025 / T04 —— 只核 CP-1 与 L4 处置

只读评审：不改文件、不跑测试、不写账本。中文。

## 上轮结论

`dispatch/DRW-0025/T04/review-r2.md` = `fail`（P0=0 / P1=1 / P2=1）：
- P1：`capability_ref` 含时刻冒号（`operator@…T08:00:00+08:00:design confirmation`）被按第一个冒号误切；
- P2-1：`AC-199/c5` 的 L4 缺口。

## 本轮只核两件事

1. **CP-1 是否真修好**：`src/codist/supervisor_queue.py` 的用途提取是否改成「最后一个冒号」；
   带时刻来源的正例是否真推进（`run/19`），同对象同版本 `ratchet` 是否仍拒（`run/20`）。
   请自己读代码与断言，不要只信报告自述。
2. **L4 处置是否成立**：施工方**没有**伪造 `l4`，包里写 `missing_projection: REQ-169`，
   并把它登记进 `dispatch/DRW-0025/T04/known-risks.md`（`R2-L4`，含解除条件与 due）。
   判定口径：若你确认「实现侧无可行修法、且缺口已被显式登记并阻断收口」，则本轮**不再**把它计为
   实现侧 P1/P2，而是在正文记一条 `spec-gap`（不计入 verdict），由督导在 M9 收口评审正面回答。

## 输出

正文两节（CP-1 结论、L4 判定）+ 末尾单独一段：

```json
{"verdict": "pass|pass-with-notes|fail", "p0": 0, "p1": 0, "p2": 0, "p3": 0}
```
