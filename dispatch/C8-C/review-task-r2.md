# 评审任务：C8-C r2 复审

先读 `dispatch/C8-C/codex-r1.md`（你上轮 P1-1/P1-2/P2-1）与 `report-r2.md`。只读；可跑单个测试模块；不跑全量。

## 逐条

1. **P1-2 本地日历日**：同一瞬时的 `Z` / `+08:00` / 默认三种写法，在**同一台机器**上到期结论必须一致（不要断言具体日期）。请核实：八个带 `--now` 的子命令是否都走同一条「先 `astimezone()` 再 `.date()`」的链；有没有哪条路径仍用 UTC 日期或字符串里的字面日期；`impact` 的 `expires_at` 保留时刻精度但日期判定是否也一致。
2. **P2-1 单一时间来源**：`drawing.check_file` 现在给 `now` 就派生唯一 `today`；只传 `today` 的旧调用是否仍可用；两者同时给且冲突时是否拒绝（错误码/文案）；其它 `check_*` 公共边界有没有同类问题（`closure`、`prd`、`portability`）。
3. **P1-1 证据**：报告用内存层图证明「rev21 注册后 `closure → clock` 合法」。请判断这个论证是否成立（`service.depends_on` 补 `io` + `clock` 归 `io` 后，`service→io` 是 §3 允许方向），以及有没有 domain 模块绕过入口直接 import `clock`。
4. **回归**：55 个测试文件改动里有没有放宽断言；`arch check` 是否仍是同样 9 条 error（8 条 clock 相关临时红 + 1 条 PRD pin）且无新增；行数棘轮无增长；`clock-allowlist.json` 空数组在 rev20/21/100 都返回 `[]`。
5. **口径文档**：帮助文本写「本地日历日」是否与实际实现一致；`docs/` 有没有与实现相反的旧说明。

## 输出

`## P0|P1|P2|P3-N` + 证据 + 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。
