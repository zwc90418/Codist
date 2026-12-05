# M8a 图纸：当前状态与下一步（精确清单）

图纸 ID/版本：`DRW-0023` rev1，里程碑 M8，PRD rev37 / ARCH rev29。
机器块由 `dispatch/M8/tools/build_drw0023.py` 生成 → `dispatch/M8/M8A/drawing-block.json`；
包成文档由 `dispatch/M8/tools/wrap_drw0023.py` 做（散文 + `codist-drawing` 围栏）。
**草稿当前放在 `dispatch/M8/M8A/draft-DRW-0023.md`，不放 `drawings/`**：`drawing check --stage full`
还没过，放进去会让门禁看到一张未注册的图。过了再 `git mv` 回 `drawings/DRW-0023.md`。

## 已经对的部分

- 顶层字段与 `codist/drawing@7` 形状、8 个模块的层/组件/职责与 ARCH rev29 一致（`E_ARCH_PIN_*` 无报错）。
- scope 8 条 REQ / 8 条 AC 与任务一一对应，`E_TRACE_REQ_UNCOVERED` 只剩 REQ-161 一条（T05 补 `REQ-161`）。
- 8 个 entrypoint / 8 条 wiring 形状合法，负例统一用真实码 `E_FIELD_OUT_OF_RANGE`。

## `drawing check --stage full` 剩余 27 类，按修法归成 6 组

1. **每一条 AC 的每个 case 都要被 `expected` 绑定**（27 条 `E_AC_CASE_UNPROVEN`）：
   `expected[].assert` 里必须出现 `AC-193/c1` 这样的 case 号，且该 case 的 cmd 要在某步 `run` 里真的执行
   （20 条 `E_AC_NOT_EXECUTED`）。做法：每个任务按 AC 的 `verify.cases[]` 逐条建 `X-01..X-0n`。
2. **被测文件必须是本图「创建」的**（21 条 `E_AC_UNREACHABLE`）：`tests/test_agents_config.py` 等 8 个测试
   文件要写进 `declarations.created`，否则未注册的测试被当成"图纸外既有物"。
3. **`created` 覆盖**（24 条 `E_CREATED_COVERAGE`）：每步 `expect` 要指名该步创建的路径或其消费者。
4. **deliverables 形状**（7 `E_DELIVERABLE_INDEX` + 8 `E_DELIVERABLE_NO_REQ` + 15 `E_TYPE_MISMATCH` +
   7 `E_FIELD_UNKNOWN` + 7 `E_FIELD_MISSING`）：`produces[]` 用 `{ref: "entrypoint:EP-xx"}` 而不是 `symbol`；
   `req_refs` 只要 `["REQ-xxx"]` 字符串，不要内嵌 `{id,rev,hash}`；每个交付物要挂到某个 REQ。
5. **wiring / authority 对齐**（6 `E_WIRING_DANGLING` + 5 `E_ORPHAN_AUTHORITY` + 1 `E_WIRING_UNWALKED`）：
   `wiring[].to` 必须是任务 `declarations.authority_of` 里声明过的 `模块#符号`；`authority_of` 里的每个符号
   都必须被某条 wiring 指到；`from` 的 entrypoint 的 invoke 必须在某步 `run` 里被执行。
6. **步骤与声明**（8 `E_STEP_INTENT` + 1 `E_STEP_RED_NOT_TEST` + 7 `E_ARCH_DECL_MISSING`）：
   red 步必须是 `-m unittest` 形式且 `expect` 写 `AssertionError`；`declarations.contracts` 不能空，
   要按 @5 全字段写（母本 `drawings/DRW-0022.md` 的 `contracts[0]` 可抄形状）。

## 还缺两个附件

- `dispatch/DRW-0023/dry-run.md`（干跑记录，`E_DRY_RUN_MISSING`）
- `reviews/DRW-0023.rev1.placeholder.json` 或评审记录（`E_PLACEHOLDER_MISSING`；占位要用
  `review_placeholder.make_placeholder` 生成，别手写）

## 为什么没有在一个回合里硬推下去

这 6 组不是文档措辞，而是**图纸必须给出的施工设计**：每条 AC 的每个 case 绑定到具体测试、
被测文件声明为"本图创建"、wiring 追到真实符号。往浅了写能过形状，过不了 full 阶段；
而 full 阶段正是这张图的价值。所以下一回合按上面 1→6 逐组改，每改一组跑一次
`py dispatch/M8/tools/build_drw0023.py; py dispatch/M8/tools/wrap_drw0023.py`，错误数会整类消失。
