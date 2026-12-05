# 只读复审（r3）：DRW-0016 / T10 + T11

你是**只读评审者**。不要修改任何文件，不要跑测试套件（会挂死），不要 Git。
前两轮在 `dispatch/DRW-0016/T10-T11/codex-r1.md`（0 P0 / 6 P1 / 3 P2）与
`codex-r2.md`（0 P0 / 2 P1 / 2 P2）。

## r2 的 4 条与已做的修法（逐条核对是否真的修掉、有没有引入回归）

1. **P1 显式 null 仍被当成“没写这段”**（`review_rubric.parse_diff`）：
   `added/removed/changed` 现在按“键是否存在”判：键存在（含 `null`）就必须是数组
   （`changed` 还要求每条带 REQ id），否则 `E_RUBRIC_DELTA_DIFF_SHAPE`。核：
   `PrdDelta.test_c1` 的 `{"removed": null, "changed": null}` 反例。
2. **P1 事实缺失仍能缩小影响面**（`review_checks._latest_drawings` /
   `prd_delta_impact`）：`_latest_drawings` 现在把账本
   `drawing.validated` 与注册投影交叉核对——账本有、注册表没有该图纸 → 
   `E_RUBRIC_FACTS_UNREADABLE`；账本读不了也拒。计划方面：`prd`/`arch` pin、
   `milestones` 数组、`requirement_milestone` 对象缺任一 → `E_RUBRIC_FACTS_UNREADABLE`
   （不再把“计划是合法 JSON 但缺字段”当成无影响）。核：`PrdDelta.test_c3` 的
   坏注册表与“删掉 plan.arch”两条反例。
3. **P2 合并读取错误丢 payload**（`review_checks._merge_problems`）：新增统一合并函数，
   保留原 `payload`（`level`/`required_exits`/`allowed_exits`/解析后的变更），只把
   `problems` 前置；`prd_baseline` / `check_prd_delta` / `check_arch_review` 都走它。
   核：`PrdDelta.test_c3` 对 `payload.level`/`required_exits`/`impact` 的断言。
4. **P2 里程碑读取错误丢结构化码**（`review_checks.milestone_to_state_from_root` +
   `_unprovable`）：所有读取失败分支都返回 `problems[]`（含 `code/path/message/fix`），
   `gaps/blocking` 只是它的投影；纯函数 `milestone_to_state` 成功/失败都带
   `problems: []`。核：`MilestoneReview.test_c1` 的坏计划断言（code/fix/消息）。

## 仍要逐条回答的六项

1. 六问/四反模式/四问是否各有固定 id + 固定码 + 证据要求；有没有“只判一侧”。
2. 五档与出口是否从账本/注册事实算；报告只作被核对声明；影响面是否还能被读取失败、
   畸形 diff、显式 null 或缺失计划字段缩小。
3. `fundamental` 是否只能 `fail` + P0 + `fundamental:true` + operator 决策。
4. 图纸评审是否真的没有要求 AST/运行证据（N4）；`ac_verdicts` 是否覆盖全部 AC；
   `weak/unverifiable` 是否有替代验证；`@6` 是否只记债；产品快照 schema 是否被
   fail-closed 拒绝。
5. 两条探针是否“先真实调用再无条件 fail”且文案逐字一致。
6. 有没有改既有测试（`ReviewEntry`/`ReviewAxes`/`ReviewReport`/`ReviewInput`）；
   既有 `bind_inputs`/`validate_report` 语义有没有被改坏（`@1` 仍只读拒、未登记字段
   仍拒、coverage 四面仍必填）。

## 额外复查点

- `parse_diff` 对 `{"requirements": {"added": []}}`（空数组）是否放行；对
  `{"requirements": {}}` 是否放行（合法：没有变更）。
- `_merge_problems` 的 `ok/code` 是否按 `severity=="block"` 算；P2 的
  `E_RUBRIC_OMISSION_UNGROUNDED` 不应让 `ok=False`。
- `_latest_drawings` 的账本交叉核对在“没有账本”（全新仓库）时是否不误报。
- `RULES` 的码数、每个码的非空 `fix`；`FUNDAMENTAL_CODE` 在表内。
- 判定路径无墙钟：`review_rubric` 与新增 `review_checks` 函数没有 `datetime.now` /
  `time.time`。

## 输出格式

```
VERDICT: <pass | pass-with-notes | fail>
P0: <n> 条
P1: <n> 条
P2: <n> 条

## P0 / P1 / P2
- <path>:<line> — <问题> — <怎么改>
## 逐项核对
1. ...
```

只读：不要写文件、不要跑测试、不要 Git。
