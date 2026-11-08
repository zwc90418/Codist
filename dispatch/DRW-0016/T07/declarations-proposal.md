# DRW-0016 / T07：范围漂移的声明提案

> 只提案，不改 `drawings/`。本文件列出 `tests.test_scope_reverse` 的 `E_SCOPE_DRIFT`
> 实际点到的提交与文件，供督导在下一版图纸里补声明。
>
> 关键事实：回放判据用的是**冻结的 rev23 注册态**（`e7c3fc4:drawings/DRW-0001.md`，
> `drawing_hash=78e5f8fe…`）。补声明只能修“现在的属主账”，**不能**改冻结快照；
> 因此 `tests/test_scope_reverse.py` 把这两条历史事实冻结成 `KNOWN_DRIFT` 精确名单，
> 既不假装 0 finding，也不允许再悄悄多出第三条。

## 1 需要补声明的文件（rev22 回放里真实的 `E_SCOPE_DRIFT`）

| 文件路径 | 提交 | 任务（当前应声明的对象） | 属于 created 还是 touches | 为什么 |
|---|---|---|---|---|
| `tests/test_capability_table.py` | `87f6734` | `DRW-0001/T01` | `created`（新建；现在补记时文件已在基线，若字段语义按“增量”判就用 `writes`） | rev22 的 T01 新建了能力表闭集收据；rev23 给 T01 的声明只有 `writes: [".gitignore"]`。`OWNERS.json` 已经按“横切收据”把它记给 `DRW-0001/T01`，缺的是任务级 `created`。 |
| `tests/fixtures/dsh/credentials-grant.yaml` | `9621f38` | `DRW-0002/T06`（当前 `dsh_bridge` 属主；原提交是 `DRW-0001/T07`） | `created`（新建；现在补记时用 `writes`/目录前缀） | rev22 的 T07 新建了 DSH 授权夹具；rev23 给 T07 的声明只有 `writes: ["docs/DSH-BRIDGE.md"]`。`dsh_bridge` 已在 rev24 按 handover 移交 `DRW-0002/T06`，所以当前该由 T06 声明；现在这条路径**没有任何属主**（`owner_of` 抛 `E_OWNER_UNKNOWN`），是真实的声明缺口。 |

## 2 C-17 故意保留的历史越界（`31d1d34`，**不建议**为它改图纸）

`HISTORY_OUT_OF_SCOPE = 31d1d34`（DRW-0001 rev21 T02）按 rev23 声明回放有 8 条
`E_SCOPE_DRIFT`；`test_history_out_of_scope_is_still_named` 只用它证明
“历史越界不会被图纸改写”，不要求清零。当前属主状态：

| 文件路径 | 当前属主（`owner_of`） | 说明 |
|---|---|---|
| `src/codist/ledger.py` | `DRW-0002/T09`（规则①模块移交） | 历史越界的原文对象；测试要求它仍被点名 `E_SCOPE_DRIFT`。 |
| `tests/test_ledger_recover.py` | `DRW-0002/T09`（规则①模块测试） | 随 `ledger` 移交。 |
| `src/codist/_ledger_recover.py` | `DRW-0001/T02`（规则②模块自带） | 模块归属已经清楚。 |
| `dispatch/DRW-0001/T02/r1/README.md` | 无属主 | dispatch 产物需要 `created`/`materialized` 声明；rev23 T02 没写。 |
| `dispatch/DRW-0001/T02/r1/prompt.md` | 无属主 | 同上。 |
| `dispatch/DRW-0001/T02/r1/review-prompt.md` | 无属主 | 同上。 |
| `dispatch/DRW-0001/T02/r1/review.md` | 无属主 | 同上。 |
| `dispatch/DRW-0001/T02/r1/worker.md` | 无属主 | 同上。 |

如果督导希望把这条历史越界也记进属主账（而不是只留在 C-17 收据里），可在
`DRW-0001/T02` 的下一版补 `created: ["dispatch/DRW-0001/T02/r1/"]`；**不补也不影响
本轮测试**，因为该提交在冻结快照里仍会被点名，这正是 C-17 要的证据。

## 3 与本轮收尾相关、但**不是**范围漂移的一处

| 文件路径 | 任务 | 现状 | 结论 |
|---|---|---|---|
| `tests/test_arch_impact_channel.py` | `DRW-0016/T06` | 未写进 T06 的 `created`；但按规则③（模块测试：`test_<module>_*` → `arch_impact`）派生属主就是 `DRW-0016/T06`。 | 不是 `E_SCOPE_DRIFT`，无需为它改声明。本轮只修掉它 `import *` 造成的 8 条重复用例 id（见 `result.md` §4）。 |

## 4 改动后要同步的地方

1. 补完声明后如需让 C-17 重新以“0 finding”验收，要把 `tests/test_scope_reverse.py`
   的 `SNAPSHOT_COMMIT`/`FROZEN_HASH` 指向包含新声明的那一版图纸；
2. 同步删掉 `KNOWN_DRIFT` 中已修复的条目（或改成空表），否则新快照下会因
   “期望有 finding、实际没有”而红——这是故意的，防止声明补了测试却不知道。
