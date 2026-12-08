# DRW-0064/T01 rev3 最终正式评审止损裁决

## 结论

r2 官方 dispatch `D-923b7e747efe4a8f9fcc3b029af0717d` / run `a1236c92628c45f8981aa6995b063e05` 已在活动派工内成功完成官方 HostReview，正式报告 `reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json`，SHA-256 `77136c6596ef031aaccf350758755da33fd19cd1ad3c519a1f6948b6f7cd5121`。报告结论 `fail`：P0=0、P1=4、P2=2、P3=0，全部 open。

四条 P1 均属于 T1/B/C 族，且落在已登记的写入口矩阵与时序上，命中 `dispatch/M10/investigation-t01-repair-recurrence.md` §9.3 第 2 行止损条件。**督导决定停止 T01 逐条修补，不再派发修复轮；当前不受理、不派 T02、不继续 M10B。** 按 §9.3 转方案 B，请操作员决定升图/拆任务范围。本文件是止损记录，不是 `task.accepted`，也不是对当前 terminal proposal 的官方 `proposal.decided`。

## 正式评审证据

- canonical 回执 `dispatch/DRW-0064/T01/review-result-1.json`：`status=completed`、`ok=true`、`exit_code=0`，dispatch/run/round/request SHA 均匹配。
- 报告绑定累计 bundle `585b658587c27d8938b67bb558d20b43819a61042edca2fbb885738fd93b06c6`；24 路径生产/测试字节未变。
- C-01–C-08 全部达预期；B70 只读夹具修复后，C-07 93 项、C-08 107 项在官方隔离快照均通过。
- worker 按 guidance 只在运行目录写 `blocked.md` 与 `terminal.json`，未追加 canonical `blocked.md`，未写 canonical `report.md`，未改源码/测试/账本/Git。

## P1 与矩阵覆盖对照

| Finding | 位置 | 族 | 已登记入口 | 时序 | 止损判定 |
|---|---|---|---|---|---|
| F-01 | `src/codist/supervisor_wake.py:236` | C | `supervisor_wake/silent_reclaim` | `same_cutoff_reentry` | 已覆盖，矩阵未拦住 |
| F-02 | `src/codist/drawing.py:1209` | B | `drawing/close` | `historical_barrier` | 已覆盖，矩阵未拦住 |
| F-03 | `src/codist/ledger_store.py:91` | T1 | `drawing/record_waiver` | 生效前历史 at / 授权到期 | 已覆盖，矩阵未拦住 |
| F-06 | `src/codist/dispatch.py:717` | B | `dispatch/request_start` | `historical_barrier` | 已覆盖，矩阵未拦住 |

登记表与四时序定义见 `tests/test_ledger_time_view.py:4592–4623`；隐藏事实放行用例见同文件 `test_hidden_facts_never_unblock`。

## P2 处置

- F-04：AST 单一所有者门漏检从 `gate_view()` 解包的有效时刻；属调查 §9.3 的 AST 汇点形态类 P2，按 D-1 记录，不逐条追加语法分支。
- F-05：全链回放的三个关键投影缺改动前字节对照；记录后排期。
- 两项 owner=supervisor，due=方案 B 图纸确定时；不冒充已修。

## 待操作员决定

建议方案 B：保留已有事务视图、写入口登记、23×4 矩阵与全部证据，重新划分可独立验收的图/任务，把 T1（生效前兼容）、B（隐藏事实放行）、C（回收/重入活性）分开验收，避免在单张 T01 图中继续无终止地补反例。操作员确认前，当前 wake 保持待裁决，不自动续派、不伪造接受。
