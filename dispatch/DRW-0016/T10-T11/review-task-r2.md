# 只读复审（r2）：DRW-0016 / T10 + T11

你是**只读评审者**。不要修改任何文件，不要跑测试套件（会挂死），不要 Git。
第一轮结论在 `dispatch/DRW-0016/T10-T11/codex-r1.md`（VERDICT: fail，0 P0 / 6 P1 / 3 P2）。

## r1 的 9 条与已做的修法（逐条核对是否真的修掉、有没有引入回归）

1. **P1 图纸版本误判**（`review_rubric#drawing_schema_version`）：现在只认
   `codist/drawing@N`；`codist/drawing-json@1` 等产物 schema 返回 0，`drawing_four`
   对“传了 drawing 但版本不可确定”按 `E_RUBRIC_FACTS_UNREADABLE` fail-closed，不再
   享受 `@6` 存量豁免。核：`DrawingReview.test_c5` 的产品快照反例。
2. **P1 序列化重排有序列表**（`review_schema._rubric_view`）：删掉递归 `_stable_value`，
   只排集合语义列表（`RUBRIC_SET_LISTS = {omissions, drawing_advice}`，以及 `delta`/
   `milestone` 段里的同名键）；`delta.exits`、`questions.*.tasks`/`after`/
   `downstream_reconfirmed` 原样保留。核：`PrdDelta.test_c5` 的写盘-读回断言
   （`conflict_first` 仍在首位并仍能放行）、`DrawingReview.test_c5` 的任务顺序往返。
3. **P1 读取失败被吞成空集合**（`review_checks._latest_drawings` /
   `prd_omission_candidates` / `prd_delta_impact` / `arch_candidates` /
   `milestone_to_state_from_root`）：都改成返回 `(值, problems)` 或在结果里带
   `problems`，读取失败 → `E_RUBRIC_FACTS_UNREADABLE`（消息点名路径与原因），
   `check_prd_delta` / `prd_baseline` / `check_arch_review` 把它并进 findings。
   核：`PrdDelta.test_c3` 的坏 `drawings/REGISTRY.json` 反例。
4. **P1 只核层名存在，不核归属**（`review_rubric._check_arch_conformance`）：按模块
   id 对照 ARCH，层名合法但与 ARCH 归属不一致 → 拒；组件归属不一致 → 拒。核：
   `DrawingReview.test_c4` 的 `service` 错归属与 `beta` 错组件两条反例。
5. **P1 畸形 diff 被解释为无变更**（`review_rubric.parse_diff`）：严格校验分段闭集
   `{anchors,requirements,acceptance}`、每段键闭集 `{added,removed,changed}`、
   `added/removed` 必须是 REQ id 字符串数组、`changed` 每条必须带 REQ id；任何形状
   错误 → `E_RUBRIC_DELTA_DIFF_SHAPE`，不过滤后继续。核：`PrdDelta.test_c1` 的
   `{"unexpected":1}` 与 `removed=[{"id":...}]` 两条反例。
6. **P1 图纸答案判 finding 却不绑定 finding**（`review_rubric.drawing_four`）：四问
   逐条与 PRD baseline 同规则——`verdict=finding` 必须有同码 finding，否则
   `E_RUBRIC_ANSWER_UNBOUND`。核：`DrawingReview.test_c5` 的反例。
7. **P2 fundamental 未强制 `fundamental:true`**（`review_rubric._check_fundamental`）：
   带 fundamental 码但缺布尔或 `false` → 拒并点名 `fundamental: true`。核：
   `ArchReview.test_c4` 的 unmarked 反例。
8. **P2 `rubric` 只白名单不校验容器**（`review_schema._validate_rubric`）：`rubric`
   必须是对象；`questions/delta/milestone/ac_verdicts/lines_disagreement` 必须是对象，
   `omissions/drawing_advice` 必须是数组，`fundamental` 必须是布尔。核：
   `PrdBaseline.test_c4` 的 `null/字符串/数组/数字` 反例。
9. **P2 `E_RUBRIC_ARCH_FUNDAMENTAL` 游离码表**：已纳入 `RULES` 并带可执行 `fix`；
   `ArchReview.test_c4` 断言它在码表里。核：码表闭集是否仍有未登记的码。

## 仍要逐条回答的六项（同 r1）

1. 六问/四反模式/四问是否各有固定 id + 固定码 + 证据要求，有没有“只判一侧”。
2. 五档与出口是否从账本/注册事实算；报告只作被核对声明；影响面是否会被读取失败
   或畸形 diff 缩小。
3. `fundamental` 是否真的只能 `fail` + P0 + `fundamental:true` + operator 决策。
4. 图纸评审是否真的没有要求 AST/运行证据（N4）；`ac_verdicts` 是否覆盖全部 AC；
   `weak/unverifiable` 是否有替代验证；`@6` 是否只记债。
5. 两条探针是否“先真实调用再无条件 fail”且文案逐字一致。
6. 有没有改既有测试（`ReviewEntry`/`ReviewAxes`/`ReviewReport`/`ReviewInput`）；
   既有 `bind_inputs`/`validate_report` 语义有没有被改坏。

## 额外复查点（r1 修复可能引入的新缝）

- `prd_delta` 在 diff 缺失时是否只报 `E_RUBRIC_DELTA_DIFF_MISSING`，不再叠加
  `DIFF_SHAPE`（`isinstance(diff, Mapping)` 才 parse）。
- `check_prd_delta` 合并 `problems` 后 `payload` 是否仍含 `impact`/`level`，且
  `E_RUBRIC_FACTS_UNREADABLE` 排在最前（fail-closed）。
- `_rubric_view` 只排两个集合键：会不会把 `delta.exits` 或 `questions.*` 的其它有序
  数组误排？`coverage.lines.*.focus/evidence` 的排序是否仍是集合语义（与 r1 前一致）。
- `drawing_four` 在 `drawing=None`（只拿报告判定）时是否**不**触发“版本不可确定”，
  而传了 `codist/drawing-json@N` 时必须触发。
- `RULES` 的 39 个码是否每个都有非空 `fix`，且没有任何码只出现在常量/测试里而不在
  码表中。

## 输出格式

```
VERDICT: <pass | pass-with-notes | fail>
P0: <n> 条
P1: <n> 条
P2: <n> 条

## P0
- <path>:<line> — <问题> — <怎么改>
...
## 逐项核对
1. ...
```

只读：不要写文件、不要跑测试、不要 Git。
