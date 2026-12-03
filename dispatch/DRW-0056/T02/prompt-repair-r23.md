# DRW-0056/T02 修复 R23：按第二次调查落实「受信可见窗口」

先读 `dispatch/M10/investigation-0056-visible-window-result.md`（verdict: sound-with-changes）与 `dispatch/DRW-0056/T02/astra-r22.md`。只改 `src/codist/review_checks.py`、`src/codist/doc_review.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。

## 行数

`review_checks.py` ≤2200（现 1999）、`doc_review.py` ≤600（现 398）；操作员已批 50% 棘轮，ARCH 由督导统一结算。写清楚，不要压行。

## 实现（按调查逐条）

1. **窗口必须有受信依据**：不能只靠 `prompt_sha256` 推原始字节边界（调查已证两种切法 prompt 逐字节相同）。把实际分片清单（`start_byte/end_byte`、正文 SHA、切法）纳入受信运行文件并在重放时核对；或证明所有相容切法对本次命中给出相同结果，否则 `unverifiable`。
2. **结构位置守恒，字节偏移可移**：跨版本保持“同一结构位置上的命中”——对象身份、逻辑字段/数组元素、解码值摘要、解码字符位置与转义内偏移；引用部分的原始字节逐字核对。允许前文插入 U+2028 导致的行号/偏移移动与 `😀 ↔ \ud83d\ude00` 等价转义；`enabled → no longer enabled` 必须证变。
3. **逐处命中**：来源枚举展示行范围内全部命中（含重叠），同片两处同词必须两处都核；一个目标命中不能抵偿两处来源命中；不能用关联 AC、相邻任务、另一分片替代。
4. **围栏/换行**：每次命中分别认定栏外、围栏行、块内、跨界；把展示逻辑换行映回实际 LF/CRLF/裸 CR/分隔符残段；只有引文连接截断缺口两侧才算跨断口；申报行范围碰到围栏不改变栏外命中归属。
5. **重复 id 局部核验**：源/目标用同一局部证明条件；整段引文落在唯一干净对象内才可证变（`delta_current`），宽引文伸出对象/身份冲突/歧义 → `unverifiable`（`delta_missing`）。
6. **中间版缺窗口**：`obj_slice` 的 `tinfo is None` 不得 `continue`；没有该跳受信窗口 → `delta_missing`；有 `prior_chain` 受信原文且能唯一选出分片 → 逐跳核验。

## 回归

R22 四条 P1 与 R20/R18 全部旧例正反双向；保留 `prefix` 等价转义、U+2028 位移、宽引文、`PLAN_SCHEMA` 双路径。`tests.test_doc_review_run` 16 项 + 159 回归全绿、`git diff --check` 0。

不 commit、不改图纸/账本/PRD/ARCH/reviews、不自发评审。写 `report-r23.md`（`STATUS: done`）；放不下写 `blocked-r23.md`，不许删断言/放宽判据。
