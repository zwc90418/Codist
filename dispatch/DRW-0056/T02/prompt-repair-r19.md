# DRW-0056/T02 根治修复：按独立调查结论重写「证据保留」判据（R19）

先读 `dispatch/M10/investigation-0056-evidence-design-result.md`（下称“调查结论”）与 `dispatch/DRW-0056/T02/astra-r18.md`（R18 的 3 P1 + 1 P2）。本轮不是再打一个补丁，而是按调查结论替换里程碑证据的“子串 + 标签”判据。

## 写集

`src/codist/review_checks.py`（硬上限 **1817**，当前 1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。其它文件不动（`doc_review.py` 仅在你证明必须时改且 ≤400；`milestones.py`/`review_model.py` 不动）。

## 必须实现（调查结论 §5 的 1–3）

1. **区分三种状态**：`_text_info`/`_slice_spans` 保留原文、展示行号→原文偏移映射、以及「索引失败 / 索引有效但该引文落在无标签整对象区间 / 索引有效且命中带标签字段」三态。索引失败（JSON 解析失败、重复键、无法唯一确定物理区间）时，机器块内引文一律 `unverifiable`，**不得**回退 `_line_ctx` 放行。U+2028 等 Unicode 行分隔符导致的 `splitlines()` 拆行是当前实例；修法按调查结论 §3：不要用 `"\n".join(lines)` 重造 JSON，直接从受信快照原文切取并单独做展示位置映射（若你选择全链 LF 行号，必须同时处理生产、摘录、重放与旧收据兼容，并证明行号一致）。
2. **里程碑证据改为“一次完整命中的结构绑定”**：生成端从已验证的展示范围与受信原文，记录每次完整 `quote` 命中的有序绑定——材料身份、完整 `quote`、逻辑 tag（`(mid, field)` / `(mid, after, i)` / `(mid, rm, rq)`）、被引字段的**解码值摘要**、命中边界及相对 `quote` 的位置。删除 `span_tags`/`tags_exact` 的“同 tag 再找子串”路径。
3. **逐跳核验同一段完整命中**：`_evidence_preserved` 每跳定位并核对同一次完整命中（同 tag、同字段解码值摘要、同一段连续原文等于完整 `quote`，跨 token 命中同时核对各字段顺序、重数与相对区间）；带绑定证据在 `tinfo is None` 的中间版必须 `unverifiable`，不得沿用旧 `continue` 提前放行。散文引文保留 `_line_ctx`；有效整对象区间按调查结论 D 暂保留原分支，并在报告里单列这块仍是四类文档全面根治的剩余缺口。

## 明确要关闭的 R18 四例（回归必须逐条断言正反两向）

- P1-1：`M2.to_state` 含 U+2028（并加一个重复 `id` 成员变体），M1 的空白行 + 字段互换反例仍必须进 `delta_current`、不在 `inherited`；
- P1-2：宽引文跨 `title`/`to_state` 两处、rev2 末尾另写 `title`，完整引文只在一处时不得放行；
- P1-3：M1 的 `REQ-01` 引用 `M2.title` 的 `enabled`，rev2 改成 `no longer enabled`，`REQ-01` 不得继承（项摘要不变也要重审）；
- P2：仅另一里程碑加 U+2028（与引文无关），合法未变引文必须仍 `inherited`；
- 既有正例必须保留：`prefixABC → prefix\u0041BC` 引 `prefix` 仍继承；含空白行的合法多行引文仍继承。

## 约束

- **不许超 1817 行**。优先合并源端/目标端重复的命中定位逻辑腾行。若实现确实放不下：写 `blocked-r19.md`，给出**所需净增行数、可压缩点、最小拆分方案**（例如把绑定表拆到新模块，需图纸 amend），不许删断言、不许放宽判据、不许把失败降级成警告。
- 测试：`tests.test_doc_review_run` 16 项、159 项回归全绿、`git diff --check` 0；新增用例走真实入口。
- 不 commit、不改图纸/账本/PRD/ARCH/reviews、不自发评审、不新增事件类型。
- 写 `dispatch/DRW-0056/T02/report-r19.md`：`STATUS: done`，逐条列：R18 四例的断言名与结果、三态区分的实现位置、行数、测试命令与退出码、仍保留的整对象缺口与后续建议。若 blocked，则写 `blocked-r19.md` 并停。
