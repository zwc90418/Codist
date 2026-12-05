# 调查交接：DRW-0031/T01 三轮 P1 与 delta 复审缺陷（2026-11-27 23:50）

给独立调查 worker 的底料。范围：为什么 M9 的 `DRW-0031/T01` 连续三轮都过不了，
以及为什么每轮修复都要重开一次 baseline 评审。

## 1. 结论先说

两件事被混在一起了，需要分开判：

- **A. 同一道缝的三条 P1**（业务正确性）：争议事件（`finding.disputed`）与裁决事件（`finding.adjudicated`）
  的「finding 身份」定义，在写入侧（`review_debt`）与派工侧（`supervisor_wake`）不一致。
  每轮修好一条，下一轮 baseline 评审就开出同一道缝的下一个边角。
- **B. delta 复审工具缺陷**（流程）：`review_lenses` 要求复审时旧 finding 七字段逐字不变，
  但下发给评审模型的提示词没写这一条 → 主通道 5/5 被自己的校验拒收，备通道固定 `E_FIELD_OUT_OF_RANGE`。
  结果：任何「评审开发现 → 修 → 复审」的收敛路径都断掉，只能重开新派发走 baseline（每轮 ≈15 分钟）。

## 2. A 的三轮流水

| 轮 | 派发 | P1 内容 | 落点 | 修法 |
|---|---|---|---|---|
| R6 | `D-84a43ef6…` | `finding.disputed` 的 `payload.review_id` 在账本形状里是**可选**字段；只读它就会漏掉「对象级指向当前报告」的争议事件，未裁决的 P2 被当普通债放行 | `supervisor_wake.py:341` | 缺失/空白时回退 `object.id`，且仅当 `object.kind == "review"`；显式非空 `review_id` 仍优先 |
| R7 | `D-71b8eace…` | `fid` 大小写别名：`review argue` 写入 `fid="f-01"`、报告里是 `F-01`，派工侧精确匹配 → 静默跳过争议 | `supervisor_wake.py:343` | 精确命中优先 → 回退 `casefold` 索引 → 歧义（多命中）时**强制暂停**、绝不静默跳过；裁决仅唯一命中才核销（398 行） |
| R8 | 待判 | —— | —— | 本轮只重跑门 + 一轮 baseline 评审；若再开同缝 P1，按操作员指令**停手等调查** |

写入侧现状（`review_debt.py`，1988 行，棘轮顶格）：
`_filter_disputes` / `_find_p2_row` 对 `fid` 用 `casefold` 判重，而 `argue` 把调用方原始 `fid` 写进事件
（`review_debt.py:1503`、`:1596` 一带）。**即：写侧做大小写折叠判重、却写原始 id；读侧（派工）又在自建匹配规则。**
同一份语义有两个实现者，这是三道 P1 的共同根。

## 3. B 的实测

`py -X codist.review run --self-review-round 2 --prior-review <r1 报告>` 连续 5 次：

- 主通道 `priority=1 codex/custom/gpt-6.2-astra`：每次产出完整结构化 JSON（522–868 字节），
  被 `review_lenses.py:329-330`（`_delta`）拒收，原因 `答案结构不合格 /findings: 旧未结 finding 被替换而不是核对：F-01`。
- 备通道 `priority=2 agy/google/gemini-4-carbon`：`terminal=rejected error=E_FIELD_OUT_OF_RANGE exit=None`。
- 根因假设：`review_lenses.py:378` 的 delta 提示词只说「沿用 id 并填 recheck，status:resolved 项说明核销依据」，
  没说必须逐字保留 `lens/path/line/end_line/code/message/rule` 七字段；模型标 resolved 时改了 `message` → 5/5 拒收。
  修复点在提示词（+ 报错里打印具体缺配键名），备通道另查。

## 4. 复现配方

- 争议匹配（离线、临时目录，不污染仓库）：读 `dispatch/DRW-0031/T01/report.md` §1 的「离线复现验证」两条，
  用 `review_debt.argue(..., fid="f-01", review_id=<报告相对路径>, require_row=False, match_review=True)`
  造事件，再跑 `supervisor_wake` 的 tick 断言 `argue_pending`；歧义例用 `{"Ab","aB"}`。
- delta 复审：任意一份 `codist/review@2` 报告 + `--self-review-round 2`，观察上表两种拒收。
- 预览单读（已修好，勿再动）：`run/investigations/preview_read_probe.py`、`preview_scope_probe.py`。

## 5. 候选根修（供调查裁量）

1. **给 fid 身份一个唯一归属**：`review_debt.argue` 写入前把 `fid` 规范化为「报告里的原样 id」
   （不做 casefold 存储），读取侧只做精确匹配；`supervisor_wake` 不再自建大小写规则。
   这样三道 P1 一起消失。代价：动 `review_debt.py`（棘轮 1988/1988，要净零或先腾行）。
2. **保留现状的「精确 + 大小写回退 + 歧义暂停」**，但把这条语义写进图纸判据与用例，
   并把 `review_debt` 的 `casefold` 判重改成同一条语义（否则仍是两个实现者）。
3. B 单独立图修提示词；它与 A 独立，可并行判断。

## 6. 现场指针

- 账本：`ledger/current.jsonl` 已到 seq 824；`task.activated 824`（R8）。
- 报告：`dispatch/DRW-0031/T01/report.md`（每轮覆盖，含上轮 P1 明细与离线复现）。
- 代码束：`dispatch/DRW-0031/T01/code-bundle.json`、`task.diff`。
- 评审报告：`reviews/D-84a43ef6349845a6bf61bafc2fc372b0.json`（R6）、
  `reviews/D-71b8eace66924df4827b5e7dd4792824.json`（R7）。
- 行数现状：`supervisor_wake.py` 398/400、`review_schema.py` 974/976、
  `test_p2_debt_gate.py` 400/400（满，加不了回归用例）、`review_debt.py` 1988/1988（棘轮顶格）。
