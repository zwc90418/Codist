# DRW-0003 第 4 轮评审记录（rev2 的签后复核，2026-11-01）

> 对象：`drawings/DRW-0003.md` rev2（已注册，seq 73）。通道：codex `gpt-6-astra` / high（只读）。
> 结论：**仍不可签（rev3 修）**，2 条遗留；其中第 2、3、4 条 rev2 已修，codex 也确认了。

## 一、遗留两条与 rev3 的处置

| # | codex 的遗留问题 | rev3 的修法 |
|---|---|---|
| C4-1 | T02/D-04 的交付物说明里还留着“check 未收口退 2”，与 X-04/C-05 的新口径打架 | D-04 改成“check 有缺口退 2、判据全绿退 0（与事件无关）；confirm 只在全绿时写、重复写幂等退 0” |
| C4-2 | 工作树漂移仍能撤销移交：显式传 `blocks` 的消费者不带注册图号 | `owner_of` 一律用 `registered_ids(root)` 做 active 集合；纯内存复现（改 DRW-0003 标题后）`ledger_core` 仍 `0003/T01`、`drawing` 仍 `0003/T04` |

## 二、rev3 的机器结果

| 检查 | 结果 |
|---|---|
| `{python} -m codist.drawing check drawings/DRW-0003.md --stage list` | 通过（干跑缺口 20–21 已处置） |
| `{python} -m codist.drawing check drawings/DRW-0003.md --require-checks` | 通过并注册：seq 74，`drawing_hash = 912b3531…`，产物 `drawings/DRW-0003.rev3.json` |
| `{python} -m unittest discover -s tests -t .` | 862 tests OK |
| 漂移复现 | 改 DRW-0003 的标题、不重新注册 → `ledger_core` 仍 `DRW-0003/T01`、`drawing` 仍 `DRW-0003/T04` |

## 三、结论

四轮评审的 P0 全部收敛为“口径/路径/注册快照”三类，rev3 之后没有未处置的 P0。评审通道的完整情况：
第 1 轮两路（Claude + DSH）都出结果；第 2–4 轮只有 codex 一门，Claude 通道连续两轮无输出（已记为通道失败，
不当作“无意见”）。
