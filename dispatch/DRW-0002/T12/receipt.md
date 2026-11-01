# DRW-0002 / T12 收据：夹具不再随 M1 收口反转

> 任务：T12（rev18，kind=baseline）「M1 证据夹具自足化：milestone-not-ready 自带 plan 与空账本」
> 执行者：督导。结论：**完成**，但按 rev18 收窄后的最小机制执行（不是原来那句“自足 root”）。

## 一、改了什么

| # | 路径 | 改动 |
|---|---|---|
| 1 | `tests/fixtures/relations/milestone-not-ready.md` | 机器块的 `milestone` 从 `M2` 改指 `M6`；`confirmation.drawing_hash` 重算（7da5e72e…） |
| 2 | `dispatch/DRW-0002/dry-run.md` | 补 rev18 的缺口 34–35 与处置 |

没有改路径、没有改命令、没有改 M1 任何已受理任务的断言——**M1 的 C-05 一个字都不用动**。

## 二、为什么不是“自足 root”（rev18 的结论）

- 自足 root 要自带 PRD、plan 与账本；PRD 每版都会涨，复制一份等于制造第二个会漂的真相。
- 更致命的是：M1 的 C-05 命令写死的是旧夹具路径，换路径就等于让已受理的断言失效（REQ-74 不许改已受理断言）。
- 改 `milestone` 是同一路径下的最小改动：M6 的前置是 M5，M1–M4 期间它永远未收口。

## 三、证据

| 证据 | 命令 | 结果 |
|---|---|---|
| C-01 | `{python} -m codist.drawing check tests/fixtures/relations/milestone-not-ready.md` | 退出 2，首行 `E_MILESTONE_NOT_READY /milestone: M6 当前里程碑 M5 尚未收口`（唯一的 finding） |
| C-02 | `{python} -m unittest tests.test_drawing_relations` | 33 tests OK |

## 四、残留风险

1. **M5 收口那一刻夹具会反转**（M6 的前置变成已收口）。M1 的证据在那之前已经复跑过；到 M5 时这条证据是历史记录，
   应按 REQ-57 的“收口时判定”处理，不再重跑。完全自足 root 登记为 G-10。
2. 夹具的 `prd` 仍钉 rev11，但夹具不是本仓已注册图纸（`_is_repo_drawing` 判否），PRD 一致性不参与判定。
