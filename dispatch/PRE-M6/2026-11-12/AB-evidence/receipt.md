# 收据：PRE-M6 A+B（@7 三条新判据 + skill 教学 + 正例）

## 结论

- **三条判据已生效，且只对 `codist/drawing@7` 生效**：`@6` 及 `@1–@5` 的
  `check_steps` / `check_wiring_negative_codes` / `check_ac_case_coverage` 全部走
  `_needs_v7`（版本 ≥ 7）门控；仓库里 17 张已注册图全部是 `@5`/`@6`，没有一张会被回扫。
- **目标测试全绿**：`tests.test_m5c_rules` + `tests.test_drawing_codes_have_fix`
  共 46 条，0 失败，退出码 0。
- **全量测试全绿**：2530 条，0 失败，退出码 0（基线 2513 + 本轮新增 17 条）。
- **`@6` 零影响**：`py -m codist.drawing check drawings/DRW-0018.md` 仍然 `pass`，
  退出码 0；`@6` 的同一份块在三个新判据上都有“不 emit”的单测。
- **评审**：r1 发现 2×P2 + 1×P3，全部修复；r2 复审 **P0=0 / P1=0 / P2=0**，
  未发现新增 P3（`codex-r2.md`）。

> 口径说明：任务 prompt 写“基线 2497”。本轮在改动后的 HEAD 上实测
> `unittest discover` 为 2530 条，其中 `StepEvidenceContract` 本轮新增 17 条，
> 故改动前实际收集到的是 2513 条。按**实测**报告（2497 与本轮 HEAD 不一致，
> 少的 16 条不影响结论：改动前后都是 0 失败）。

## 逐条命令与退出码

仓库没有把 `codist` 装进解释器，扣 `py -m codist...` 前按测试套件同一约定加
`PYTHONPATH=src`（下文命令表已注明）。

| # | 命令 | 退出码 | 结果 |
|---|---|---:|---|
| 1 | `py -m unittest tests.test_m5c_rules tests.test_drawing_codes_have_fix -v` | 0 | `Ran 46 tests ... OK` |
| 2 | `set PYTHONPATH=src && py -m codist.drawing check drawings/DRW-0018.md` | 0 | `pass`（@6 已注册图） |
| 3 | `py -m unittest discover -s tests -t .` | 0 | `Ran 2530 tests in 368.761s` / `OK` |
| 4 | `py -m unittest tests.test_code_capability_trace tests.test_capability_claim_binding tests.test_next_stage` | 0 | `Ran 35 tests ... OK` |
| 5 | `set PYTHONPATH=src;. && py dispatch/M3/B4/build-fixtures.py` | 0 | `fixtures written`（重新生成五组静态夹具） |
| 6 | `Get-Content codex-prompt.md -Raw \| codex exec ... -o codex-r1.md -` | 0 | 2×P2 + 1×P3 |
| 7 | `Get-Content codex-r2-prompt.md -Raw \| codex exec ... -o codex-r2.md -` | 0 | P0=0 / P1=0 / P2=0 |

原始输出：`target-tests.log`、`drw0018-check.log`、`full-suite.log`。

## 判据一：red 必须是真测试（`E_STEP_RED_NOT_TEST`）

- **实现**：`drawing_checks.check_steps` 在 `resolved >= 7` 时调用
  `_check_red_is_test`；`run.cmd` 先去掉 shell 注释，再要求含 `-m unittest`
  或 `tests/`/`tests.` 探针；`expect` 要求含 `AssertionError` / `assert` /
  `test_*` 之一；`expect_exit` 非 0 仍由既有 `E_STEP_INTENT` / `E_RED_EXPECT_ZERO` 保留。
- **path**：`/tasks/<i>/steps/<j>/run`（该步的 `run`，与 prompt 一致）。
- **正例**：`{python} -m unittest tests.test_demo.DemoCase.test_c1` +
  `"AssertionError: test_c1 尚未实现"` + `expect_exit=1` → 0 finding；
  `{python} tests/red/t01/probe.py` + `self.assert` → 0 finding。
- **反例**：`{python} -m codist.ledger append --dry-run --event bad.json` +
  `"退出 2 且首行是 E_LEDGER_MISSING"` + `expect_exit=2` → `E_STEP_RED_NOT_TEST`；
  `unittest` 但 `expect` 只写“退出 1” → 同一码（断言缺失）。
- **回退敏感性**：删掉 `_check_red_is_test` 调用后，
  `red_cli_negative_rejected` / `red_without_assertion_rejected` 变红。
- **门控**：`@6` 同一块（CLI 负例当 red）不 emit；显式传 `version=6` 与仅按
  `block["schema"]` 推导 `@6` 两种路径都测了。

## 判据二：wiring 负例绑错误码 + 复用警告

- **实现**：`drawing_checks.check_wiring_negative_codes`（`@7` 起）：
  - `negative.error_code` 缺失/空 → `E_WIRING_NO_NEGATIVE_CODE`；
  - 值不在 `drawing_codes.DRAWING_CODES` → `E_WIRING_NEGATIVE_CODE_UNKNOWN`；
  - 同图内两条 `to` 不同的 wiring 用完全相同的 `negative.cmd` →
    `W_WIRING_NEGATIVE_REUSED`（severity=warn，不 block）；
    `negative_case` 含「同一条命令」或 `shared-by-design` 即消警告。
- **path**：缺码/未知码 → `/architecture/wiring/<i>/negative/error_code`；
  复用 → `/architecture/wiring/<first>/negative/cmd`。
- **正例**：两条不同 `to`、不同 `negative.cmd`、都带合法 `E_CMD_NOT_PORTABLE` → 0 finding。
- **反例**：缺码 → `E_WIRING_NO_NEGATIVE_CODE`；`E_MADE_UP` →
  `E_WIRING_NEGATIVE_CODE_UNKNOWN`；同一条 `{python} -m codist.demo run --bad`
  同时给 `demo#a` 与 `demo#b` → 1 条 `W_WIRING_NEGATIVE_REUSED`；在 `negative_case`
  写「同一条命令」或 `shared-by-design` 后为 0。
- **回退敏感性**：把该函数改成空操作后，3 个反例会红；删掉 `run_checks` 里的
  调用会被 `test_run_checks_reaches_wiring_and_case_checks` 抓住。
- **门控**：`@6` 同块缺码不 emit（显式 `version=6` 与 schema 推导两种都测）。

## 判据三：每条 AC 的每个 case 都要被本任务某一步点名

- **实现**：`drawing_checks.check_ac_case_coverage`（`@7` 起，读 `prd_block`）：
  - 正向：任务 `traces.ac_refs` 的每条 `verify.kind == "cases"` AC，其每个
    `cases[].id` 必须被**该任务某一步**的 `expect` 以 `AC-149/c2` 或
    `AC-149 c2` 点名（大小写不敏感；边界用 ASCII 标识符 lookaround，
    中文紧邻如 `证明AC-149/c1` / `AC-149/c2通过` 也认）；缺哪条报
    `E_AC_CASE_UNPROVEN`，path = `/tasks/<i>/traces/ac_refs/<j>`。
  - 反向：某步点名的 case 必须属于本任务认领的 AC 且真实存在，否则
    `E_STEP_CASE_UNKNOWN`，path = 该步 `/tasks/<i>/steps/<j>/expect`；
    点别的任务的 case、点不存在的 case、点 `kind != cases` 的 AC 的 case 都拒。
  - `verify.kind == "manual"`（没有 cases）的 AC 整条跳过，不判、不报。
- **正例**：`ac-149/C1` + `AC-149 c2` 两种写法 → 0 finding；
  `证明AC-149/c1` + `AC-149/c2通过` → 0 finding。
- **反例**：`tests.test_x 退出 0`（不点名）→ 两条 `E_AC_CASE_UNPROVEN`；
  T01 点名 `AC-150/c1`（T02 认领）→ `E_STEP_CASE_UNKNOWN`；
  `AC-149/c9` / `AC-999/c1` → `E_STEP_CASE_UNKNOWN`。
- **回退敏感性**：把该函数改成空操作后，3 个反例会红；删掉 `run_checks` 里的
  调用会被集成测试抓住。
- **门控**：`@6` 同块不判（显式 `version=6` 与 schema 推导两种都测）。

## 新码与码表

六个新码都在 `src/codist/drawing_codes.py::DRAWING_CODES` 里（含 fix 文案），
并在 `docs/DRAWING-CODES.md` §8.22 逐行投影：

| 码 | severity | 归属 |
|---|---|---|
| `E_STEP_RED_NOT_TEST` | block | `M6（A+B）` |
| `E_WIRING_NO_NEGATIVE_CODE` | block | `M6（A+B）` |
| `E_WIRING_NEGATIVE_CODE_UNKNOWN` | block | `M6（A+B）` |
| `W_WIRING_NEGATIVE_REUSED` | warn | `M6（A+B）` |
| `E_AC_CASE_UNPROVEN` | block | `M6（A+B）` |
| `E_STEP_CASE_UNKNOWN` | block | `M6（A+B）` |

`tests/test_drawing_codes_have_fix.py` 继续全绿（每个码有 fix、在契约文档里、
`terminal_rows()` 与文档逐行相等）。

能力基线也同步登记了这六个码（`docs/capability-baseline.json`，354 条）；
`tests/test_code_capability_trace.py` 的冻结摘要与
`tests/test_capability_claim_binding.py` 的计数随之更新，两条测试均通过。
**未新增 REQ/AC**：`claimed_by` 复用既有 `REQ-117`（red）、`REQ-116`（AC case）、
`REQ-43`（wiring 负例）。

## skill 改动（`skills/codist-flow/SKILL.md` 阶段 4）

只补一段，不重写原节：

1. 新增小节标题「写证据：red / wiring 负例 / case 点名（`@7` 起）」，
   接在原第 8 条（`arch` pin）之后、`codist drawing check` 命令之前。
2. **red 规则**：先写失败测试/探针、`-m unittest` 或 `tests/` 探针、
   `expect_exit` 非 0、`expect` 点名断言；明确「CLI 负例当 red 不行」。
3. **wiring 规则**：`negative.error_code` 必填且在 `DRAWING_CODES` 闭集；
   不同 `to` 不要复用同一条 `negative.cmd`；复用只给 warning，可用
   「同一条命令」/`shared-by-design` 说明。
4. **case 规则**：每个 case 至少被本任务一步 `expect` 点名；
   点名必须属于本任务认领的 AC；`manual` 整条跳过。
5. **正例**（两行 steps）：red `unittest` + `AssertionError` + `entrypoint:EP-01`
   + `AC-149/c2`；green 同 case 转绿。文末注明 EP-01 的 `invoke` 假设，
   以及「red 还要点名真实调用边（REQ-117）」。
6. **反例**（一行 step）：RUN6 式「CLI 负例 + `expect: 退出 2`」，
   说明它报 `E_STEP_RED_NOT_TEST`，若没有其他步骤覆盖还会报
   `E_AC_CASE_UNPROVEN`。

正反例已用 `check_steps` 探针核对：正例（含 EP-01 的 unittest 入口、两步 n=1/2）
**0 finding**；反例报 `E_STEP_RED_NOT_TEST` + `E_STEP_INTENT`（未点名真实边）。

## 夹具与既有测试

- `tests/drawing_support.py` / `tests/change_support.py` / `tests/test_m5b_checks.py`：
  `@7` 夹具的 wiring 负例补 `error_code`；追加的边改用**能区分这条边**的
  `negative.cmd`（如 `--bad demo.cli` / `--value bad`），不再触发复用警告。
- `tests/fixtures/{amend-cycle,multi-drawing,scope-change,skip-resume,task-freeze}`：
  用仓库自带的一次性生成器 `dispatch/M3/B4/build-fixtures.py` 按更新后的 support
  重新生成（119 个文件；含 `.md`/`.revN.json`/`REGISTRY.json`/账本链）。这些是
  **`tests/fixtures/**` 下的一次性测试夹具**，不是仓库根 `drawings/`、`ledger/`、
  `prd/`、`arch/`；根上的四类制品本轮一个字未改（`git status` 可核）。
- `tests/test_next_stage.py`：M5C 收口（seq229）后真实根已进入 M6，
  把过期的真实根断言从 `M5C`/`DRW-0018/T01` 更新为 `M6`/`DRW-0016/T01`。
  这是本轮之前就存在的过期断言（与三条判据无关），不改它全量无法 0 失败。

## 未能证明的事项 / 已知形式约束

1. **判据只看形式，不执行命令**：
   - red 写 `{python} -m unittest tests.nonexistent` 仍可通过 `E_STEP_RED_NOT_TEST`
     （但通常会被 `E_CREATED_COVERAGE` 以“文件不存在且无 created”拦下；
     若 `created` 覆盖了一个空测试，本轮不判它是否真断言）。
   - `error_code` 只要在闭集里即可，本轮**不执行** `negative.cmd` 证明它真返回该码。
   - `expect` 写了 `AC-149/c1` 即算点名，本轮**不检查**该步 `run` 是否真的执行了 c1
     （执行与逐 case 留痕归 `codist.closure` / `E_AC_NOT_EXECUTED`）。
   三条 fix 文案都写明了「只约束形式 / 不执行命令 / 只判 expect 是否点名」。
2. **`@6` 只证明“不 emit 新码”**：没有把 `@6` 的旧行为逐字冻结成 golden；
   本轮通过既有 17 张 `@5`/`@6` 图 + 全量 2530 条测试证明零回归。
3. **RUN6 那张实验图不在仓库**：本轮没有拿它复跑；用 `@7` 的正反例测试替代
   （7 条 CLI red 全会红、26 个未点名 case 全红的行为由 `E_STEP_RED_NOT_TEST` /
   `E_AC_CASE_UNPROVEN` 的单测覆盖）。
4. **夹具重新生成带新时间戳/事件 id**：`tests/fixtures/**` 的账本链整体变化，
   属于一次性夹具的正常再生；没有改仓库根 `ledger/`。
5. **PRD 读不到时 rule 3 整段跳过**：`check_ac_case_coverage` 需要 `prd_block` 才能解析
   `verify.cases`；`prd_block` 为 `None` 时与既有 `check_cases_static` 同口径跳过。
   正常 `check_file` 会先读 PRD，读不到时已由 PRD 侧 finding 拒绝注册。
6. **评审是静态只读**：r1/r2 都没有运行测试套件；r2 的 P2/P3 结论依赖静态推演，
   最终以全量 2530 条 0 失败为准。
