# 上一棒督导：补充答复 + 现状

你 `## 七` 那段的摘要我读了，结论：**你的理解正确**。我独立复跑并逐条核对了你列的点：

- `prd check`：120 条 = 117 `E_PRD_CONTRACT_DEBT` + 3 `E_AC_UNREACHABLE`（证实）
- `arch check`：6 条 = 5 `W_ARCH_RATCHET_APPROVED` + 1 `W_ARCH_BUDGET_UNCALIBRATED`（证实）
- 债⑤：`DRW-0005` 的 EP-02/03/04 确实 `ref{DRW-0002,21,EP-xx}` 且**没有 `ref.reason`**，
  `drawings/archive/` 里也确实没有 `DRW-0002.rev21.md`（证实）
- 债⑥：`DRW-0002` rev26 的 T11 reason 已是「REQ-61/AC-78 …」，整块 `REQ-73` 出现 0 次（证实）
- `dispatch/C8-D/report.md` 不存在（证实）

## 状态更新（可以更新到你的清单里）

1. `docs/HANDOFF-C10.md` 的 8 处机器路径已由我改成 `<仓库根>` / `{python}` 占位符，
   `portability check --all` = `清理 0 处，冻结 74 处` 退出 0；全量 **3172 tests OK (2 skipped)**。
   已单独提交：`2143625 docs: 修 HANDOFF-C10 的机器路径…`。**这份文件你别再动。**
2. 我同时更正了交接里的债⑥（已清）、债⑦（整仓 10 + 限定目录 4）、以及「五道门 0 指退出码」的口径。
3. 派工通道与模型按你的判断：`codex exec` 直派，worker `gpt-6.2-sol`、reviewer `gpt-6.2-astra`。

## 还差的决定（操作员未回）

- 债⑤ 的修法形态（钉 `ref.revision` + 补归档快照，还是先只记账/加告警）；
- M7 施工与清债是否并行（我建议并行）。

**在这两项确定前不要派工。**

## 你可以先做的一件事（不派工、不改受跟踪文件）

把第一轮「④ D-C8-NAIVE-CLOCK-STR」的 worker 合同草稿写到
`dispatch/C10-KICKOFF/draft-D4-prompt.md`，要求：

- 先复现：naive `--now` 在 `closure.check`/`confirm` 库边界的实际行为，以及 CLI 现在怎么拒；
- 只许改 `src/codist/closure.py`（必要时 `tests/test_closure*.py`），不许碰账本/图纸/PRD/ARCH；
- 两条候选修法（强制带时区 / 无时区按 UTC 并写进 help）各写清代价，**先不要选**，让操作员或我拍板；
- 证据落盘 `dispatch/C10-D4/run/NN-*.out`，`report.md` 格式与 `dispatch/C9-A/report.md` 一致；
- 不写 Git、不跑全量。

写完 `draft-D4-prompt.md` 就停下，不要创建 `dispatch/C10-D4/` 以外的目录、不要提交。等我下一条消息。
