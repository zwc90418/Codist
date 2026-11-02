# DRW-0003 / T05 施工收据 —— manual AC 判定按里程碑取

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[4]`（T05，只读）。
> 任务书：`dispatch/DRW-0003/T05/prompt.md`。
> 结论：D-01 / D-02 已交付。M1 的 12 条 manual AC 推导结果与既有常量逐项相等，
> `dispatch/M1/manual.jsonl` 一个字节未动、仍可读；M2 的 6 条 manual AC 能由
> `dispatch/M2/manual.jsonl` 判 verified（临时 root），没有记录仍是 `unverified`。
> 两条证据与全量 discover 均退出 0。**`propose(continue)`**，但有一条图纸侧的
> 行数例外需要督导补（见 §6 残留风险 R2），worker 无权改图。

## 1. 文件清单

| # | 文件 | 动作 | 说明 |
|---|---|---|---|
| 1 | `src/codist/checklist.py` | 修改（400 → **478** 行） | 新增 `manual_path` / `manual_ac_ids`；四个 manual 函数加 `milestone="M1"`；M1 默认行为不变；codex P1/P2 后推导从严（缺 verify/acceptance/非字符串/空集都抛） |
| 2 | `tests/test_manual_milestone.py` | 新建（**227** 行，16 条用例） | 三条合同 + 路径形状 + 从严推导的负例（含 codex P1/P2 的 5 条） |
| 3 | 本文件 | 新建 | 收据 |

未改：`src/codist/closure.py`、`src/codist/closure_model.py`（rev7 ratchet 例外钉死
585 / 418，`git status` 无改动）、`src/codist/drawing.py`（T04）、`drawings/**`、
`prd/**`、`docs/plan.milestones.json`、`dispatch/M1/manual.jsonl`（12 条一字节未动）、
`dispatch/M2/**`（不存在，也不新建）。未提交 Git；新/改文件均为 UTF-8 无 BOM、LF。

## 2. 交付口径

### D-01 `src/codist/checklist.py`

- `manual_path(milestone) -> str`：`dispatch/<M>/manual.jsonl`。`milestone` 必须整串
  匹配 `M\d{1,2}`（`""` / `"M"` / `"M123"` / `"m1"` / `"M1/../M2"` / 非字符串均
  `ValueError`）。`M1` 直接返回旧常量 `MANUAL_PATH`，保证默认路径逐字节不变。
- `manual_ac_ids(root, milestone="M1") -> tuple[str, ...]`：
  1. 从 `docs/plan.milestones.json` 的 `requirement_milestone` 取该里程碑的 REQ 集；
  2. 从 PRD（`prd/*.md` 的 `codist-prd` 机器块，复用 `plan_model.load_prd`）取这些
     REQ 的 `acceptance[]`；
  3. 只留 `verify.kind == "manual"` 的 AC，按 AC 编号排序、去重。
  **推导不出来就抛 `ValueError`**（plan/PRD 读不到、里程碑没有 REQ、REQ 或 AC 在 PRD
  里指不到）：返回空集会让 `pending_manual` 静默变短，等于默认通过。
- 四个记录函数加 `milestone: str = "M1"`，默认值保持 M1 的既有行为：
  - `load_manual(root=".", milestone="M1")`：读该里程碑的 `manual.jsonl`，缺文件返回
    `([], [])`（该 AC 判未验证）；
  - `check_manual(root=".", milestone="M1", *, today=None)`：形状 / 过期 / 重复校验，
    finding 的 `path` 前缀随里程碑变（`dispatch/M2/manual.jsonl:<n>`）；
  - `manual_status(root, ac_id, milestone="M1", *, today=None)`：只读该里程碑的文件，
    不给记录补默认通过；
  - `pending_manual(root=".", milestone="M1", *, today=None)`：`M1` 用已受理的 12 条
    常量（**已收口即冻结，不随 PRD 升版漂移**），其它里程碑从 `manual_ac_ids` 现推；
    推导失败直接抛，不拿空集当全绿。
- `checklist.check(block, findings, root)` 的注册口签名与行为不变（它不碰 manual 记录）。

### D-02 `tests/test_manual_milestone.py`（16 条）

| 组 | 用例 | 钉住的事实 |
|---|---|---|
| 路径 | `test_m1_path_is_the_legacy_literal`、`test_only_m_digit_ids_are_accepted` | `M1` = `dispatch/M1/manual.jsonl`；只收 `M<1-2 位数字>`，其余 `ValueError` |
| M1 | `test_derived_m1_set_equals_frozen_constant` | `manual_ac_ids(ROOT, "M1")` 与 golden 12 条、与 `MANUAL_AC_IDS` 三方相等 |
| M1 | `test_legacy_m1_records_are_still_read_and_judged` | 12 条仍可读；`check_manual(ROOT)` 无 finding；`pending_manual` = `AC-02`/`AC-61`；`AC-05` verified |
| M1 | `test_explicit_m1_argument_matches_the_default` | 显式传 `M1` 与默认值输出逐条相等 |
| M2 | `test_derived_m2_set_is_the_six_manual_acs` | M2 推导集 = `AC-44/50/51/52/53/55`（6 条） |
| M2 | `test_m2_record_in_its_own_file_is_verified` | 临时 root 写 `dispatch/M2/manual.jsonl` 一条 verified → `manual_status(...,"M2") == verified`、`check_manual` 无 finding、pending 少一条；M1 默认路径读不到它 |
| 缺记录 | `test_no_records_is_unverified_and_pending_lists_it` | 6 条全 `unverified`，`pending_manual` 全列出 |
| 缺记录 | `test_open_record_is_unverified_and_pending_lists_it` | 只有 `open` 记录也不通过，仍在 pending |
| 缺记录 | `test_bare_root_has_no_manual_facts` | 空 root：M1/M2 都 `unverified`，缺文件不算通过 |
| 从严 | `test_underivable_set_raises_instead_of_going_green` | 没有 plan / 里程碑无 REQ（`M99`、`M0`）/ PRD 读不到 → `ValueError`，不是空集 |

## 3. 证据（自行复跑）

执行环境：`py -3.12`（3.12.9），`cwd` = `F:\codist`，`$env:PYTHONPATH="F:\codist\src"`，
每条命令单独跑并把 `$LASTEXITCODE` 打出来核对。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `py -3.12 -m unittest tests.test_manual_milestone tests.test_contract_checklist` | **0** | `Ran 53 tests ... OK` |
| C-02 | `py -3.12 -m unittest tests.test_contract_checklist tests.test_drawing_contract` | **0** | `Ran 75 tests ... OK` |
| C-03 | `py -3.12 -m unittest discover -s tests -t .` | **0** | `Ran 910 tests ... OK`（0 skip / 0 failure） |
| 附 | `py -3.12 -m unittest tests.test_manual_milestone` | **0** | `Ran 11 tests ... OK` |

## 4. M1 / M2 的 manual AC 数

| 里程碑 | manual AC 数 | 集合 | 记录现状 |
|---|---|---|---|
| M1 | **12** | `AC-02, AC-05, AC-07, AC-33, AC-34, AC-37, AC-54, AC-57, AC-58, AC-59, AC-60, AC-61` | `dispatch/M1/manual.jsonl` 12 条（10 verified + 2 open：`AC-02`、`AC-61`），未改 |
| M2 | **6** | `AC-44, AC-50, AC-51, AC-52, AC-53, AC-55` | 仓库里 **没有** `dispatch/M2/manual.jsonl`：6 条全部 `unverified`，`pending_manual(ROOT,"M2")` 全列出；测试在临时 root 造记录证明“有记录即可 verified” |

M1 的 12 条是推导值与既有常量的**等式**（不是沿用常量绕开推导）：`manual_ac_ids`
真读 plan 的 32 条 M1 REQ 与 PRD rev14 的 acceptance 再筛 `manual`，结果与 `MANUAL_AC_IDS`
逐项相等，测试把这条等式钉住。

## 5. 没有记录 = unverified（逐条证明）

- 文件缺失：`load_manual` 返回空表，`manual_status` 返回 `unverified`；`check_manual`
  返回 `[]`（缺文件不是错误，但**也不是通过**）；
- 记录 `status=open`：`manual_status` 返回 `unverified`，`pending_manual` 仍列出；
- 记录形状坏 / 过期：沿用既有 `_manual_issue`（任何 status 过期即拒），`manual_status`
  遇到文件级 finding 直接 `unverified`；
- 推导不出 AC 集：`manual_ac_ids` 抛 `ValueError`，不给空集。

## 6. 残留风险

- **R1（必须接线，不在本任务权限内）**：`src/codist/closure.py:191` 仍调用
  `checklist.manual_status(root, ac_id)`，用的是默认 `M1`。M2 收口时它会把 M2 的
  manual AC（`AC-44` 等）拿去查 `dispatch/M1/manual.jsonl`，永远 `unverified`——
  方向安全（不会误判通过），但 M2 永远过不了 manual 那几条。`closure._l1_inputs`
  手上已有 `milestone` 参数，接线是一行改动；本任务禁止改 `closure.py`（rev7 例外
  钉死 585 行），留给后续任务/DRW-0004。
- **R2（图纸侧，需督导补）**：`checklist.py` 由 **400 → 478** 行，超过 DRW-0003
  rev7 的 `architecture.ceilings.file_lines: 400`；rev7 的 `ratchet_exceptions` 只登记了
  `closure.py` / `closure_model.py`。按 REQ-27，越线必须在该图登记例外（owner + 到期日 +
  为什么不能拆），而 worker 无权改 `drawings/**`。建议 rev8 补一条：
  `src/codist/checklist.py`、478 行、owner=supervisor、due=DRW-0005，理由写“manual 记录
  口径与注册前八问同属一个模块，拆出派生函数要新增未在 `architecture.modules` 声明的
  模块并重签本图，不在 T05 的 write scope 里”。若督导选择拆模块，需要先给 T05 扩权。
- **R3**：M2 的 6 条是 PRD rev14 的推导值；PRD 升版若动到 M2 REQ 的 `acceptance`，
  新测试的 golden 会红——这是预期，迫使对“M2 该验哪几条”做显式决定，而不是静默漂移。
- **R4**：`manual_ac_ids` 从严要求 PRD 的 `acceptance[]` 能指到每个被引用的 AC，
  指不到就抛。若将来 PRD 允许“引用未展开的 AC”，这里要先改合同再放宽。
- **R5**：`pending_manual("M1")` 用冻结常量而非现推，理由见 §2；`manual_ac_ids(root,"M1")`
  的等式由测试钉住，常量不会悄悄与 PRD 分叉。
- 未新增错误码（manual 文件级问题沿用既有 `E_FIELD_*` / `E_ID_*` / `E_BLOCK_NOT_JSON`）；
  `ValueError` 是 Python API 的调用错误（里程碑 id/输入不可确证），不是新码面。

## 7. 提议

**`propose(continue)`**：D-01 / D-02 完成，C-01…C-03 全绿（53 / 75 / 915 条），
M1 行为与 12 条记录未动，M2 的 manual AC 已能被真实记录判定。唯一未闭环项是
**R2 的图纸行数例外**（supervisor 才能改图）与 **R1 的 M2 收口接线**（后续任务），
两者都不是 T05 代码面的未完成项。
