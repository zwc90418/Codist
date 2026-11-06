# A3 评审第 2 轮：P1-1..P1-3 / P2-1 已修，P1-4 请求复核

第 1 轮结论 `P0=0 / P1=4 / P2=1`。本轮只读复审修复与 P1-4 的处置依据。
仓库 `F:\codist`，`HEAD=ac80ab8`，未提交、未写账本（仍 174 行）、未改已注册产物。

## 1. P1-1 已修：隔离执行时把绝对路径映射进副本

第 1 轮指出：`_run_command` 只切 cwd，绝对 `--root` 与绝对图纸路径仍指回真实工作树。
现在 `_needs_isolation` 命中后，`_run_command` 在 `_isolated_root` 之后调用
`_remap_isolated_argv(argv, root, run_root)`：

- 只映射**绝对路径** token（相对路径本来就随 cwd 走）；
- `--root=/abs/...` 与 `--root /abs/...` 都映射；
- 只映射解析后落在原 `root` 之下的 token，其他绝对路径原样保留；
- 路径解析失败按原样保留（不猜）。

新增测试（`tests/test_closure_isolation.py::IsolationExecutionTest`）：

- `test_absolute_paths_are_remapped_into_copy` / `test_absolute_root_equals_form_is_remapped`；
- `test_execution_writes_copy_not_real_fixture`：在临时根里放一个**真的**
  `src/codist/drawing.py` 桩，`_run_command` 真跑子进程；桩把 marker 写到 argv 的
  `--root`。断言退出 0、`isolated=True`、**原夹具目录没有 marker**——如果没重映射，
  marker 会出现在原目录，测试红。

`_run_command` 的退出码与输出归一化口径未变；argv 只在隔离路径上改写。

## 2. P1-2 已修：unittest/pytest 的 help/version 也拒

`machine_cmd_verdict` 现在**先**检查 `rest` 里任何位置是否含 `--help` / `-h` /
`--version`，再放行 `-m unittest` / `-m pytest`。新增反例：
`{python} -m unittest --help`、`{python} -m unittest -h`、`{python} -m pytest --version`
（`tests/test_machine_run_assert.py::GreenRejectedTest`），都断言
`E_MACHINE_RUN_NOT_ASSERTING` 且 path 是 `/tasks/0/steps/0/run/cmd`。

## 3. P1-3 已修：RUN-DEBT 严格拒绝

`src/codist/run_debt.py`：

1. `json.loads(..., object_pairs_hook=_no_duplicate_members)`：任何对象出现重复成员
   （含顶层重复 `due`）→ `E_RUN_DEBT_MALFORMED`，不再“后值覆盖前值”；
2. 顶层字段闭集 `schema/owner/due/items`，未知字段 → malformed；
3. 条目去重身份改为**与豁免身份一致**的 `(drawing, rev, task, run, cmd)`；仅改
   `expected` 的重复条目也报 malformed。条目自己的未知字段/缺字段仍是 malformed。

新增测试（`tests/test_run_debt.py::MalformedTest`）：
`test_duplicate_json_member`（重复 `due`，后值 2099 不能覆盖前值 2025）、
`test_unknown_top_level_field`、`test_duplicate_identity_ignores_expected`。

## 4. P2-1 已修：advisory 集成测试不再依赖墙钟

`CliAdvisoryTest` 的两个用例用 `frozen_clock()` 把 `codist.drawing_task.date.today()`
固定在 2026-12-31（到期当天）；到期当天/次日的边界仍由 `ExpiryTest` 用注入的固定
`today` 单独验证。

## 5. P1-4 请求复核：能力基线为什么必须同步

你的判断是“不接受基线扩张，建议保留原基线，由督导解决认领缺口”。请求按下面机器事实
重新定性；如果你维持 P1，请指出可执行的替代方案（在不改 PRD/已注册图纸、不让全量变红、
不把新码挪出闭集的前提下）。

1. **基线不是“新增能力认领门禁”，它是冻结库存清单。** `load_baseline` +
   `test_baseline_is_exactly_the_current_inventory` 要求 `enumerate_inventory(ROOT)`
   （码表闭集 + CLI 枚举）与 `docs/capability-baseline.json` 的 `items` **逐条相等**。
   新增 3 个码后不更新基线，这 3 条必然出现在 inventory 而不在基线，测试红。
2. **基线条目仍要过真实认领校验。** 新条目不是空白：`claimed_by` 分别是 `REQ-23` /
   `REQ-23` / `REQ-25`；`checklist.capability_claim_issues` 对三条返回 `[]`：
   REQ 在 PRD 里存在、其 `acceptance` 链接（AC-33/AC-35）指向真实验收项。
   `tests/test_code_capability_trace.py::test_every_claimed_by_resolves_to_real_prd_or_registered_drawing`
   会逐条复核，不是只改摘要就能过。
3. **`repo_capability_claims` 本来就不是基线条目的门。** 现有 M4.2 新码
   `code:E_ARCH_TECH_MISSING`、`code:E_REVIEW_DEBT_SHAPE` 也不在
   `repo_capability_claims` 结果里（刚跑：均为 `False`），它们的基线条目
   `claimed_by=AC-111/AC-123` 走同一条 `capability_claim_issues` 路径。
   `repo_capability_claims` 只用于**基线之外**的新增能力（`unclaimed_capabilities`），
   这正是 `test_real_claims_leave_the_frozen_baseline_green` 的语义。
4. **冻结摘要同步正是刻意留下的第二处修改。** `FROZEN_BASELINE_DIGEST` 从
   `fccf1f22...` 改为 `743fa4d4...`（320 条），任何再加/改/删都会在测试 diff 里暴露。
   这不是“改债文件即放行”，是同一套棘轮的显式审计点。
5. **替代方案都不可行：**
   - 保留原基线 → 全量测试 4 条红（`test_baseline_is_exactly_the_current_inventory`、
     `test_new_code_without_a_real_claim_is_rejected`、`test_real_claims_leave_the_frozen_baseline_green`、
     `test_real_req_claim_makes_a_removed_baseline_item_pass`），违反派工 §2.3；
   - 把新码放到 `OTHER_CODES` 不进 `DRAWING_CODES` → 违反派工 §2.1“进闭集”，
     且 `drawing_finding` 的闭集一致性会被破坏；
   - 改 PRD/已注册图纸补 claimed_by → 派工硬边界禁止。
6. `docs/capability-baseline.json` 不在已注册产物清单（`prd/**`、`drawings/DRW-*.md`、
   `drawings/REGISTRY.json`、`arch/**`、`docs/plan.milestones.json`）；派工“允许改”
   清单漏了它。它是生成/冻结的库存文件，不是注册产物。

因此本轮的处理是：**同步基线 + 真实 REQ 认领 + 更新冻结摘要**，而不是绕过门禁。
如你仍认为不可接受，请给出在上述约束内可执行的替代方案；否则请把该项降级为 P2 或记为
“已解释 / 督导知悉”，并在结论中保留 P0=0/P1=0 的判定。

## 6. 修复后要复跑的命令（本轮已完成）

- `py -3 -m unittest tests.test_closure_isolation tests.test_machine_run_assert tests.test_run_debt`
  → `Ran 69 tests ... OK`；
- `py -3 -m unittest discover -s tests -t .` → 待本轮最终复跑；
- 13 图 list / DRW-0014 full / 两次 closure / 账本 174 → 待本轮最终复跑并刷新
  `dispatch/M4/A3/logs/`。

## 7. 输出要求

仍按第 1 轮格式：`P0/P1/P2` 数量、`结论: ACCEPT / CHANGES`，P0/P1 给文件与行为。
若你接受 P1-4 的解释，请在核验说明里明确写“P1-4 已解释，不计 P1”，并给出最终
`P0=0 / P1=0` 或仍余条目。
