你是**独立评审者**（M5B / PRD rev29 第一轮）。仓库根 `F:\codist`，你的工作目录 `F:\codist\dispatch\M5B\reviewer1`。

## 这轮是什么

PRD 从 rev28 升到 rev29，只加两件事，其余 115 条 REQ 与 AC-01..AC-140 文本未动：

1. **REQ-115 追加**两句 + 新增 **AC-141**（2 条 case）：`command` 只承载单条只读判据；`manual` 必须写明为什么机器判不了、谁判、何时判。
2. **新增 REQ-117…125 / AC-142…150**，来源 `reqdiscuss/codist/2026-11-09-review-reqs.md` 的 `#02…#12`（`#06` 不在本轮）：
   - 117 步骤 `do/intent/expect`；118 组件 `req_refs`；119 交付物生产索引；120 不引用后建文件；
   - 121 技术选型子集；122 常量单一权威；123 被引用测试/夹具有生产者；124 wiring 入口到端口；125 触发器如实。
3. `coverage.json` / `claims.json` 里对应锚点从 `out_of_scope` 改判 `prd`。

**不要信我写的摘要**：自己用 `git diff` 核对 `prd/PRD-0001.md`、`reqdiscuss/codist/coverage.json`、`reqdiscuss/codist/claims.json`。

## 你要判什么

1. 9 条新 REQ 是否**原子、可验收、不与现有 REQ 重复**。重点看：
   - 119 vs REQ-71（produces/consumes DAG）
   - 123 vs REQ-113（入口生产者）
   - 120 vs 现有 `E_STEP_USES_LATER_ENTRYPOINT` 的判据
   - 121 vs REQ-92（ARCH 技术选型）
   - 124 vs REQ-58/59（属主 / 宿主自检）
   - 125 vs REQ-61（声明闭集）
   重复或判据不可执行 → 写 p1/p2，结论给 `pass-with-notes` 或 `fail`。
2. 每条新 AC 的 `cases` 是否真能判「合法过 + 非法拒」；命令现在指向 `tests.test_m5b_checks.*` 是 **R2 才建**，现在不可达是预期的，不算缺陷。
3. 架构规则：按 `AGENTS.md` 的 R1–R22，给每条新 REQ 至少一条 `rules[]`；不适用也要说明。
4. REQ-115 的追加是否与原文冲突、是否超出「验收契约」的范围。
5. 结论诚实：有 p0/p1 就 `fail`；只有 p2 可 `pass-with-notes`。

## 产出（唯一允许写的仓库文件）

`F:\codist\reviews\PRD-0001.rev29.review.json`，结构照 `reviews/PRD-0001.rev28.review.json`：

- `artifact = {"kind":"prd","id":"PRD-0001","rev":29,"hash":"637db91aee075214c5f25d9fe658ff48a049ca1df3d1faeb0f24aa719c7412a3"}`
- `reviewer`（身份 + 独立性声明 + 读没读过 PRD/首次抽取）
- `review{at(带时区), conclusion, scope, summary, severity_counts, unresolved_count}`
- `atomicity.candidates` 覆盖 **REQ-01..REQ-125**；新增 9 条必须逐条判；未改的 116 条可沿用 rev28 结论，但 `review.summary` 要写明「沿用 rev28 判定；理由：规范化字节只差本轮新增」，并附你自己的规范化哈希对比。
- `architecture.verdicts` 覆盖 125 条；新增 9 条给 `rules[]`。
- `architecture_novice`、`capabilities[]`、`blind_extraction`、`issues[]`：结构照 rev28。本轮新增来自操作员的候选清单（不是从讨论记录重新抽取），`blind_extraction` 怎么写由你按 REQ-81 判断并说明。
- `version_comparison`：rev28→rev29 的规范化 hash 对比，自己算。

## 纪律

- 只写 `reviews/PRD-0001.rev29.review.json`；不改其它文件、不注册、不写账本、不 commit。
- 自检并贴退出码：
  `$env:PYTHONPATH='F:\codist\src'; py -3 -m codist.review_placeholder check reviews/PRD-0001.rev29.review.json --root F:\codist`
- 最后 ≤10 行回报：结论 / p0+p1 数 / 新 REQ 是否与现有 REQ 重复（哪两条）/ 自检退出码。
