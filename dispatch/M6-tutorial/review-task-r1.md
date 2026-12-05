# M6-tutorial 自评审 r1（只读）

你是独立评审者。本轮是 **fix-only**：只改了 skill 教程、派工模板与它们的自检测试，没有写实现、
没有碰 `prd/ arch/ drawings/ ledger/ reviews/`、没有 Git。请**只读**，**不要跑测试套件或任何门禁**
（会挂死），也不要改文件。

## 本轮改动（只审这四个）

1. `skills/codist-flow/SKILL.md`：修 RUN8 r4 的三处教程缺口——
   `consumes` 空数组表述（原「可为空数组」）、red 示例点名真实入口、新增 `resolution_by` 一节、
   补生产-消费闭包两个错误码与 `not_consumed` 限定、补 `created` 覆盖三条例外。
2. `tests/test_skill_tutorial_matches_tool.py`（新增）：静态文本 + 常量对照，防教程与实现再漂移。
3. `docs/DISPATCH-TEMPLATE.md`（新增）：派工 prompt 模板 + 两条硬规矩的可执行判据。
4. `AGENTS.md`：「DSH 通道派工」末尾加模板指针（一行）。

## 要对照的实现（权威）

- `src/codist/drawing_artifact.py`：`check_artifact_entries`（空数组）、`_closure`、
  `_check_consumption`（两个闭包码）、`_check_unused` / `_exemption`（`not_consumed`）。
- `src/codist/drawing_checks.py`：`_check_step_intent`（red 点名真实边）、`_step_runs_edge`、
  `_real_edges`、`check_created_coverage`（三条例外）。
- `src/codist/entry_authority.py`：`MAX_RESOLUTION_HOPS`、`ordered_owners`、`check_ordered`。
- `src/codist/drawing_schema.py` / `drawing_selfproof.py`：`resolution_by` 的版本与引用口径。
- `src/codist/drawing_codes.py` 的 `DRAWING_CODES` 与 `docs/DRAWING-CODES.md` 的码表小节。

## 评审问题（逐条回答，给 file:line）

1. **教程每一条断言是否与实现一致？** 重点：`consumes`/`produces` 的先后、两个闭包错误码各自的
   触发条件、`not_consumed` 的豁免范围、`resolution_by` 的顺序/去重/排除创建者/八跳/无环、
   `created` 三条例外。指出任何一句与实现相反或实现并不保证的话。
2. **有没有把错误码讲错、把可选项讲成必填（或反过来）？** 逐个列出教程里引用的码与「§x.y」，
   核对它们确实由该路径发出、且码表小节编号对得上。
3. **新增测试是否真的能拦住漂移？** 不要只看文件存在：检查它是否真的解析示例、是否会在
   「示例改成 CLI 负例 / 去掉入口点名 / 改回空数组措辞 / 删掉 resolution_by 关键词」时失败；
   有没有断言太宽（比如只 `assertIn("resolution_by", text)`）导致拦不住。
4. **模板两条硬规矩是否可执行？** 「报告只能在评审产物落盘后写」与「`gates.log` 只许工具追加、
   人工补记带 `ANNOTATION` 且不写精确时刻」——验收人能否按模板逐条判定？有没有自相矛盾或
   不可观测的要求？

## 输出格式

第一行给结论：`PASS` / `PASS-WITH-NOTES` / `FAIL`，随后 `P0=n / P1=n / P2=n / P3=n`。
然后一张表：问题级别、位置（file:line）、现象、依据（实现 file:line）。P3 只记录，不要求修。
最后单独列出「已核对且成立」的断言，避免只报问题。
