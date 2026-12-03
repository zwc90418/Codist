# DRW-0056 / T02 复审（R22：R21 修复后的独立复核）

只读评审（`gpt-6.2-astra`，high，不跑测试、不写文件）。复核 `dispatch/DRW-0056/T02/astra-r20.md` 的 4 P1 + 3 P2 是否真正关闭，以及 R21 是否引入新绕过/误杀。

## 写集

`src/codist/review_checks.py`（1999/2000）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`；`doc_review.py` 398、`review_model.py` 616、`milestones.py` 934 未改。

## R21 声称的修复

1. **P1-1 散文迁移**：逐跳确认散文命中仍在围栏外；命中已进入机器块且目标索引失败 → `unverifiable`；混合命中里的 prose 绑定同样检查（`review_checks.py` 约 L1709–L1740、L1809–L1812）。
2. **P1-2 摘录截断**：把已验证摘录的可见字符区间传入归一化；展示命中跨过被截掉字符 → `unverifiable`（约 L1417–L1419、L1661–L1696）。
3. **P1-3 历史换行**：`_registered_text`/`_reg_material` 改 `read_bytes().decode("utf-8")`，保留 CRLF/裸 CR（约 L1451–L1459、L1752–L1759）。
4. **P1-4 重复 id**：全局索引失败保留 `delta_missing`，对无歧义 M1 引文做局部核验；能证明字段互换 → `delta_current`（约 L1607–L1633、L1797–L1822）。
5. **P2**：跨分片只枚举分片展示范围候选；`_slice_spans` 对参与索引的数组元素做形状校验（`bad`）；按快照缓存 `_str_units`。

## 已跑证据（无需重跑）

`tests.test_doc_review_run` 16/16、159 回归、`git diff --check` 均 exit 0；`review_checks.py` 1999 行。

## 重点追问

1. **可见性**：`_visible_line_ranges` 对分片 `start_byte/end_byte`、摘录 160 字符、围栏状态三者的组合是否精确？「散文命中跨围栏」「展示命中跨截断」的判定会不会在 CRLF/多字节字符处偏一位？
2. **重复 id 局部核验**：局部证明字段互换的判据是什么？会不会把「无法定位」误判成「已变」而把合法继承送进 `delta_current`？`delta_missing` 与 `delta_current` 两个出口是否都有真实入口断言？
3. **跨分片**：只枚举分片范围后，同一物理行内多处同词时是否仍要求全部保留？有没有「分片边界正好切在词元中间」的新绕过？
4. **形状校验**：`null`/非对象元素被置 `bad` 后，合法无标签对象与旧版本文档是否仍 `ok=True`？会不会把历史已注册文档误判为索引失败？
5. **性能缓存**：`_str_units` 缓存键是否会跨快照复用导致串味（同 tag 不同版本）？
6. 四条反例（散文迁移、截断、CRLF、重复 id）是否都有「反例重审 + 正例继承」双向断言，且走真实 `run_document_review` 入口？

## 输出

首行或末行 `verdict: pass`/`fail`；P0–P3 列问题（行号、反例、最小修法）；给 R20 的 4 P1 + 3 P2 逐条对照表。
