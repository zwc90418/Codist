## P0

P0=0。

## P1

- **文件：** [src/codist/flow_model.py:81](<仓库根>/src/codist/flow_model.py:81)  
  **问题：** `pending` 缺少设计要求的 `task.blocked` 出口。  
  **证据：** `FLOW.draft.md §2.2` 规定 `task.blocked` 来源为“任意非终态”；§2.3 规定 `pending` 可 `activate / block / skip`。当前只有 `pending → current/skipped`。  
  **建议：** 增加 `Transition(PENDING, BLOCKED, "task.blocked")`，并补对应反例测试。

- **文件：** [src/codist/flow_model.py:234](<仓库根>/src/codist/flow_model.py:234)  
  **问题：** `dead_ends()` 不拒绝终态继续出边。  
  **证据：** 函数只校验端点存在，并在终态处直接 `continue`；注入 `accepted → pending` 时仍可能返回无问题。现有测试只验证默认表的终态无出边（[tests/test_flow_model.py:48](<仓库根>/tests/test_flow_model.py:48)）。  
  **建议：** 对 `source in terminal_set` 的转移产生 `E_FLOW_DEAD_END`，补终态出边注入测试。

- **文件：** [src/codist/flow_model.py:296](<仓库根>/src/codist/flow_model.py:296)  
  **问题：** `handle_failure()` 直接返回调用方提供的 blocked 码，没有执行闭集和 task/loop 适用范围校验。  
  **证据：** `BLOCK_LEDGER_UNRECOVERABLE` 挂到 `task` 时，当前函数仍返回 `blocked=True`；而 `FLOW.draft.md §3.3` 和 AC-12 要求码外及错误对象范围被拒绝。现有测试只测 `ladder_issues()` 的注入，不测 `handle_failure()` 直接调用（[tests/test_flow_ladder.py:205](<仓库根>/tests/test_flow_ladder.py:205)）。  
  **建议：** 档 4 在生成 `Outcome` 前校验 `code ∈ BLOCKED_CODES` 及 `BLOCK_CODE_SCOPE[code]`，非法输入抛 `ValueError`，补直接调用测试。

- **文件：** [src/codist/flow_model.py:315](<仓库根>/src/codist/flow_model.py:315)  
  **问题：** `ladder_issues()` 用字典折叠重复档位，重复 tier 可能假绿。  
  **证据：** `by_level = {tier.level: tier ...}` 后只检查去重后的 `levels`；在默认四档外追加一个合法的 level-1 案例仍可通过。  
  **建议：** 先检查原始 `tier_table` 的 level 是否唯一且恰为 `1..4`，补重复档位注入测试。

- **文件：** [src/codist/flow_model.py:1](<仓库根>/src/codist/flow_model.py:1)  
  **问题：** 文件共 415 行，超过图纸声明的 `file_lines: 400`。  
  **证据：** 图纸 [DRW-0011.candidate.md:139](<仓库根>/dispatch/M3/B1a/DRW-0011.candidate.md:139) 声明文件上限 400；当前 `flow_model.py` 为 415 行。  
  **建议：** 删除重复注释/压缩实现至 400 行以内，或由后续正式图纸变更明确调整上限。

## P2

- **文件：** [src/codist/flow.py:31](<仓库根>/src/codist/flow.py:31)、[src/codist/flow.py:36](<仓库根>/src/codist/flow.py:36)  
  **问题：** 图纸声明的 wiring 没有被字面执行：`check_dead_ends()` 未调用 `model.states()`，`check_ladder()` 未调用 `model.ladder()`；两者直接调用检查函数。  
  **证据：** 图纸 W-02/W-03/W-05/W-06 要求 `flow → states/dead_ends`、`flow → ladder → blocked_codes`；现有 `_BrokenModel` 甚至不提供 `ladder()`（[tests/test_flow_ladder.py:46](<仓库根>/tests/test_flow_ladder.py:46)）。  
  **建议：** 让 CLI 显式取得 `states()`/`ladder()` 并传入检查器，或更新图纸 wiring 与测试口径。

- **文件：** [dispatch/DRW-0011/dry-run.md:13](<仓库根>/dispatch/DRW-0011/dry-run.md:13)  
  **问题：** 当前没有 B2a 之后 `check --stage list` 的严格门收据，无法仅凭仓库记录确认 AC-10/AC-12 已闭合。  
  **证据：** 现有记录仍写着 `E_AC_UNREACHABLE ×2`；`dispatch/M3/B2a/` 没有 `report.md`，`fullsuite.log` 只记录全套测试通过。  
  **建议：** 复跑候选图纸的严格 `check --stage list`，保存 exit 0 和 findings 为空的收据。

`dispatch` / `note` 子命令未实现的说明是诚实的，未发现占位假实现。工作树中未见 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**` 或账本文件被本轮代码触碰。