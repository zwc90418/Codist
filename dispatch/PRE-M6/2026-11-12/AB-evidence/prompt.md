# 任务 A+B：把「能过门的薄图」堵住（@7 三条新判据 + skill 教学 + 正例）

仓库 `F:\codist`。RUN6 证明了一件事：**新的 @7 判据能让人从零注册图纸，但同样允许一张
「刚好过门的最小图」**——30 步 / 13 AC、7 条 red 全是 CLI 负例（exit 2 + `E_*`）、13 条
wiring 负例只判退出码、`expect` 平均 35 字且不点名它证明哪个 case。本轮把这三处变成机器判据，
并在 skill 里补齐写法（含一段正例）。判据只对 `codist/drawing@7` 生效，`@1–@6` 只读兼容。

## 判据一：red 必须是「真红」，不是入口负例

现状：`check_steps` 只校验 `intent ∈ {red,green}`、`expect_exit` 与 intent 的关系，以及 red 的
`expect` 点名真实 EP/W。所以一张图可以写 7 条「跑 CLI、期待 exit 2」的 red 就过关。

新规则（`E_STEP_RED_NOT_TEST`，path 指到该步的 `run`）：

- `intent == "red"` 的步骤，`run.cmd` 必须是**测试命令**：包含 `-m unittest` 或 `tests.`（允许
  `{python} -m unittest tests.test_x.Case`、`tests/red/t01/x.py` 这类探针）；
- `run.expect_exit` 必须非 0（既有规则保留）；
- `expect` 文本必须**点名一条断言**：包含 `AssertionError`、`assert`、`self.assert`、或一个
  `test_*` 方法名。四者之一即可（不要求逐字格式）。

RUN5 的 31 条 red 全过（都是 `unittest` + `AssertionError`）；RUN6 的 7 条 red 全会红——这正是
要的效果。`@6` 不判。

## 判据二：wiring 负例必须绑错误码，且不能「一条命令证两条边」

现状：`wiring.negative` 只有 `cmd` + `expect_exit`；`negative_case` 是自由文本。所以
`{python} -m codist.ledger append --dry-run --event <坏夹具>` 可以同时充当三条不同 `to` 的负例，
而它到底打到哪条边无从证明。

新规则：

- **`negative.error_code` 必填**（`E_WIRING_NO_NEGATIVE_CODE`）：值必须能在
  `codist.drawing_codes.DRAWING_CODES` 里解析（闭集），否则 `E_WIRING_NEGATIVE_CODE_UNKNOWN`。
- **同一张图内复用警告**（`W_WIRING_NEGATIVE_REUSED`，warning 不 block）：两条 `to` 不同的
  wiring 用了**完全相同**的 `negative.cmd`，说明这条负例没有被设计成能区分两条边；
  要么换输入，要么在 `negative_case` 里说明为什么同一条命令能证明两条边（有说明就消警告：
  `negative_case` 里含「同一条命令」或 `shared-by-design` 字样即可，不做语义判定）。

## 判据三：每条 AC 的每个 case 都要有一步点名它

现状：`expect` 是自由文本，长度不限、不点名 case。RUN6 的 30 步里 0 步点名 case，13 条 AC / 26 个
case 全是「靠人读图去猜哪一步证明了哪一条」。

新规则：

- **覆盖**（`E_AC_CASE_UNPROVEN`）：任务认领的每条 AC，其 `verify.kind == "cases"` 里的每个
  `cases[].id`（`c1`、`c2`…），必须至少被**该任务某一步**的 `expect` 以 `AC-149/c2` 这种形式点名
  （大小写不敏感，`/` 或空格分隔都算）。没点名 = 这条 case 没被任何步骤证明，报红，path 指到
  `tasks/<i>/traces/ac` 里那条 AC（或该 AC 的认领任务）。
- **反向**（`E_STEP_CASE_UNKNOWN`）：某步 `expect` 里点名的 case 必须属于**该任务认领的** AC；
  点了别的任务的 case（或点了一条不存在的 case）报红，path 指到该步 `expect`。
- 若某条 AC 是 `verify.kind == "manual"`（没有 cases），整条跳过，不判、不报。

RUN6 的 26 个 case 一个都没被点名 → 全红，正是要的；`@6` 不判。

## 三条都要有测试

放 `tests/test_m5c_rules.py`（新类，例如 `StepEvidenceContract`），每条至少一个正例 + 一个反例，
反例要能证明「回退实现就红」：

1. red 用 CLI 负例 → `E_STEP_RED_NOT_TEST`；red 用 `unittest` + `AssertionError` → 过；
2. `negative` 缺 `error_code` → `E_WIRING_NO_NEGATIVE_CODE`；给了不在闭集的码 →
   `E_WIRING_NEGATIVE_CODE_UNKNOWN`；两条不同 `to` 复用同一 `negative.cmd` → 一条 warning，
   写了 shared-by-design 说明后消失；
3. 某个 case 没有任何一步点名它 → `E_AC_CASE_UNPROVEN`；步骤点了别的任务的 case → `E_STEP_CASE_UNKNOWN`；每条 case 都被本任务某步点名 → 过；manual 形态的 AC 整条跳过；
   无 cases 的 manual AC 任务整段跳过。

新码要进 `src/codist/drawing_codes.py` 的 `DRAWING_CODES`（含 fix 文案）与 `docs/DRAWING-CODES.md`
的码表（§8.21 或相邻节），`tests/test_drawing_codes_have_fix.py` 必须继续过。

## skill 教学（B）

`skills/codist-flow/SKILL.md` 阶段 4 那一段补：

- red 的正确写法（先写测试/探针，`{python} -m unittest ...`，`expect_exit` 非 0，`expect` 点名
  断言），并给一段**正例**（3–5 行）；
- wiring 负例要绑 `error_code`，并且要用「能区分这条边」的输入；
- 每步 `expect` 要点名 case 编号；
- 一段反例（RUN6 那种「CLI 负例当 red」「expect 只写退出码」为什么不行）。

不要重写整节，只补这一段的规则与两个例子。

## 边界

- 只对 `@7` 生效；`@6` 与 `@1–@5` 的行为**一个字都不许变**（既有 2497 条测试必须全绿）。
- 不新增 REQ/AC，不碰 `prd/`、`ledger/`、`drawings/`、`arch/`；这是把 M6 的判据增量先落地。
- 不许为了让 RUN6 那张图过而放宽规则；RUN6 是实验图，不在仓库里，不用管它。
- 判据实现要放在 `src/codist/drawing_checks.py`（或它已拆出的姐妹模块），沿用既有
  `drawing_finding(...)` 与 `version` 门控；不要新造一套 finding 结构。

## 证据与交付

```bat
py -m unittest tests.test_m5c_rules tests.test_drawing_codes_have_fix -v
py -m codist.drawing check drawings/DRW-0018.md          # @6 已注册图，必须仍 pass
py -m unittest discover -s tests -t .                    # 基线 2497，结束时 0 失败（+新增条数）
```

- 收据 `dispatch/PRE-M6/2026-11-12/AB-evidence/receipt.md`：结论先行、逐条命令 + 退出码、
  三条判据的 path/错误码/正反例、skill 改动的逐段说明、未能证明的事项；
- 报告 `dispatch/PRE-M6/2026-11-12/AB-evidence/report.md`：`STATUS: done` 开头，≤1 屏：
  三条判据是否生效、`@6` 是否零影响、全量条数与失败数。

## 自评审

codex 只读评审一轮（评审者**不许跑测试套件**）：

```bat
Get-Content <review-prompt> -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/PRE-M6/2026-11-12/AB-evidence/codex-r1.md -
```

题目：① 三条判据是否只对 @7 生效、有没有误伤 @6；② 判据有没有「写法对但语义空」的漏洞
（例如 red 写 `unittest tests.nonexistent` 也能过？——如果是，要在报告里说清它只约束形式，
并把「形式约束」写进码表 fix 文案）；③ 新增测试能否在回退后变红；④ skill 两个例子是否与判据一致。
P0/P1/P2 修完复审（`codex-r2.md`），P3 记下。不要 `git commit`。
