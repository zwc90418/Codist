# DRW-0056/T02 修复 R27：关闭 R26 的 6 P1 + 2 P2 + 1 P3

先读 `dispatch/DRW-0056/T02/astra-r26.md`（每条都有行号与最小修法）。只改 `src/codist/review_checks.py`（≤1920，现 1897）、`src/codist/doc_review.py`（≤500，现 479）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。

## P1

1. **上游依赖少一层**：引上游 REQ 时未展开其关联 AC 的原文区间（本地 PRD 分支已做）。对该项实际消费的上游 REQ 展开关联 AC 与术语，逐跳比较成员及原始区间；加换钉夹具断言 T01 实派。
2. **任务 pin 类型未校验**：`traces.prd.rev=2.0` 与顶层 `2` 字典相等，成员被整体排除。先用同一类型规则校验任务 pin，通过后才登记排除区间。
3. **块与原文取自两份文件**：机器块选正本、原文选归档，归档分支不复核 ID/revision/hash。从同一份已验证字节同时生成机器块与原文索引；上游展示与归属复用同一快照；缺受信原文 `delta_missing`，原文与绑定矛盾 `stale`。
4. **旧图纸投影当原文**：注册器兼容省略 `schema` 的旧 JSON，`_slice_spans` 只拒显式 `ARTIFACT_SCHEMA`。把材料来源类型传给索引器，注册投影一律按投影处理（含无 `schema` 旧件）；只有绑定到实际展示证据的受信正文才能提供区间。
5. **缺直接前驱误派**：`baseline_block=None` 时 `same_item=False` 仍进 `delta_current`。分开「前版已证无此项」「前后摘要已证不同」「前版/摘要不可核」；前两种派题，最后一种 `delta_missing`，断言适配器未收到该键。
6. **历史收据按 S4 重定性**：旧 delta 收据（因目标选行挤出而重审）被 S4 判相同，历史重放把真实作答报 `stale`。按受信策略版本/生效点验历史执行，再用 S4 判本轮资格；保留一份旧策略真实派 `current` 的固定收据断言。

## P2/P3

- 缺 `.raw` 与摘要冲突分开：读不到 → 逐项 `prior_evidence_unverifiable`，篡改 → `stale` 且零派发；改现有锁定冲突行为的断言。
- 删计划换预算：保留 S4 分流，按新预算从权威输入重建派题；必须拒绝时单报计划错误并零派发，不得把已证继承改判为证据缺失。
- 负例回放收据：对 `verify_document_receipt` 第三返回值断言 `ok=False`、缺键与 finding，不只赋 `_`。

## 验收

19 项（含新增）与 159 回归全绿、`git diff --check` 0；改判表与 `approval-s4.md` 一致，不删断言。写 `report-r27.md`。不 commit、不改图纸/账本/ARCH/reviews、不自发评审。
