# T01 施工提示词（DRW-0017 / M5B R2）

你是 codist 的**施工 worker**，在一个新的 DSH 会话里工作。仓库：`F:\codist`。
本轮任务：`DRW-0017` 的 **T01**——把七条新静态规则落成实现、测试与收据。

## 0 先读，再动手

按顺序读：

1. `drawings/DRW-0017.md`（施工合同：模块、入口、接线、9 条验收绑定）
2. `prd/PRD-0001.md` 里的 **REQ-117…123** 与 **AC-142…148**（判据的唯一权威）
3. `dispatch/M5B/PLAN.md`（本轮范围、生效点与不做什么）
4. 现有实现：`src/codist/drawing_checks.py`、`drawing_schema.py`、`declarations.py`、
   `arch_schema.py`、`drawing_codes.py`

## 1 要交付什么

只改这五个文件，并新建一个测试文件：

| 文件 | 改什么 |
|---|---|
| `src/codist/drawing_checks.py` | 在 `run_checks` 里接六条图纸规则：`check_steps`（扩）、`check_deliverable_index`、`check_created_coverage`、`check_tech_subset`、`check_wiring_reachable`、`check_triggers` |
| `src/codist/drawing_schema.py` | `@7` 的字段：`steps[].do / steps[].intent(red|green) / steps[].expect`、`deliverables[].infrastructure{owner,reason}` |
| `src/codist/declarations.py` | `SCHEMA_VERSIONS` 加 `codist/drawing@7`，`LATEST_SCHEMA = 7` |
| `src/codist/arch_schema.py` | 组件 `req_refs`：缺失/未知 REQ 报 block；无组件承载的 REQ 报 warning 并点名——只对**未注册**的新 ARCH 版本判 |
| `src/codist/drawing_codes.py` | 六个新码：`E_STEP_INTENT`、`E_DELIVERABLE_INDEX`、`E_CREATED_COVERAGE`、`E_TECH_SUBSET`、`E_WIRING_UNREACHABLE`、`E_TRIGGER_UNKNOWN`（severity=block） |
| `tests/test_m5b_checks.py`（新建） | 7 个类共 35 条用例，类名/方法名见 §2 |

**不许**新建 `src/` 模块；不许改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、
`docs/`、`reqdiscuss/`；不许 commit、不许跑任何写 Git 的命令。

## 2 测试类与方法名（逐字，AC 命令按它们调用）

```
StepIntent:        test_missing_intent_rejected, test_invalid_intent_rejected,
                   test_run_only_step_rejected, test_green_complete_step_accepted,
                   test_red_without_real_edge_rejected, test_red_with_real_edge_accepted
ComponentReqRefs:  test_missing_req_refs_rejected, test_unknown_req_rejected,
                   test_uncovered_req_warned, test_complete_coverage_accepted
DeliverableIndex:  test_missing_both_rejected, test_unknown_symbol_rejected,
                   test_infrastructure_without_owner_rejected, test_complete_index_accepted
CreatedCoverage:   test_later_created_rejected, test_no_creator_rejected,
                   test_earlier_created_accepted, test_same_task_created_accepted,
                   test_authority_only_rejected, test_missing_test_method_rejected,
                   test_existing_declared_file_accepted
TechSubset:        test_unregistered_library_rejected, test_registered_decision_accepted,
                   test_two_implementations_rejected, test_arch_updated_with_decision_accepted,
                   test_chosen_object_id_accepted
WiringReachability:test_missing_path_rejected, test_complete_path_accepted,
                   test_isolated_entry_rejected, test_unknown_node_rejected,
                   test_shared_edge_per_entrypoint_accepted
Triggers:          test_non_closed_word_rejected, test_module_name_as_trigger_rejected,
                   test_empty_touches_accepted, test_closed_words_accepted
Legacy:            自行命名（C-08 要求：已注册 15 张图 0 条新 finding）
```

## 3 生效点（最重要，别做错）

- 六条图纸规则**只对 `codist/drawing@7` 生效**。`@6` 及以下：不判 `do/intent/expect`，
  不改任何既有 findings。探针实测 15 张图 418 步里 0 步有这三个键，回溯会让全部图失效。
- `arch_schema` 的组件规则**只对未注册的新 ARCH 版本生效**：`ARCH-0001` rev15 已注册，
  `arch check` 必须仍是 0 block。
- `Legacy` 用例必须真的遍历 `drawings/*.rev*.json` 的最新版本跑一遍，断言新码为 0；
  这是“不回扫”的收据，不是口头承诺。

## 4 实现要求

- 每条用例断言**码与 path**，不断言整句中文文案；拒/过都要真的走检查函数或
  `validate_machine`，不许只测一个 helper。
- 至少一条用例从 `drawing.validate_machine`（或 `check_file` + 临时 @7 夹具文件）进入，
  证明规则真的接进了 `drawing check`，不是只在测试里被直接调用。
- REQ-120 的“测试方法真实存在”按 AST 判：文件存在不能代替方法存在；`authority_of`
  不算创建；同一任务内不判步骤先后。
- REQ-121 命中口径：`technology[].decision` 字符串，或 `build_buy[].chosen`（字符串取自身，
  对象取 `chosen.id`）；同一能力两种实现即拒。
- REQ-122 按每个入口各自的 BFS 判，不能以全图连通代替；入口自身不计入可达。
- 错误码、path、确定性排序都按本仓既有风格（`drawing_coding`/`drawing_finding`）。
- 不写 `skipTest`、不写空断言、不用 `try/except` 吞失败。

## 5 运行方式

```
$env:PYTHONPATH='F:\codist\src'
py -m unittest tests.test_m5b_checks
py -m unittest
py -m codist.drawing check --stage full drawings/DRW-0017.md
py -m codist.arch check arch/ARCH-0001.md
```

（`python` 是 Windows Store 占位符，不能用；一律 `py`。）

## 6 收据与停下

1. 跑完 C-01…C-11，把**逐条命令、退出码、关键输出摘要**写进
   `dispatch/M5B/R2/T01/receipt.md`；失败的尝试也写（不粉饰）。
2. 写完后**停住，等评审**：不要自称完成，不要结束会话。督导会派 codex
   `gpt-6-astra`（reasoning high）评这一轮，评审结论回来后再改。
3. **P0/P1/P2 必须全部修完**并重跑 §5 的四条命令，直到评审无 P2 及以上；每轮把
   评审意见与处置追加到同一份 receipt。
4. 如果实现必须改本图未声明的文件（例如只能在 `drawing.py` 接线），**停下**，在 receipt
   里写 `propose(repair)` + 理由 + 需要的文件清单，等督导裁决；不要自行扩面。
