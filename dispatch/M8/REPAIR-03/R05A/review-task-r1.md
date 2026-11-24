# R05-A 自评审题目（r1）

请只读审查当前工作区 `F:\codist` 中 R05-A 派工（T02 + T03）的全部改动（可通过 `git diff` 与新增文件 `tests/test_adr_id_format.py` 查看；不要运行全量测试套件）。

改动文件（全部严格落在 `dispatch/M8/REPAIR-03/R05A/order.json` 授权写集内）：
- `src/codist/drawing_schema.py`（1011 → 1011 行，+0）
- `src/codist/slice_digest.py`（350 → 362 行，+12，预算 ≤+12）
- `src/codist/drawing_codes.py`（746 → 746 行，+0）
- `src/codist/worker.py`（400 → 400 行，+0，预算 ≤+0）
- `src/codist/drawing_relations.py`（341 → 356 行，+15，预算 ≤+15）
- `tests/test_slice_digest.py`、`tests/test_drawing_relations.py`、`tests/test_worker_entry.py`、`tests/change_support.py`、`tests/test_adr_id_format.py`

请按以下四点给出结构化评审结论（按 P0 / P1 / P2 / P3 分级，明确每级计数与具体文件行号）：

1. **T02 ADR 归一与同版假阳性**：改动是否真解决 `ARCH` 两位 `ADR-01` 与图纸三位 `ADR-001` 的同版 `E_ARCH_STALE` 假阳性；精确匹配优先、同号多义 fail-closed 是否严谨，有没有引入串号、漏进 `rel_adrs`、非法字符匹配或边界漏洞？
2. **T03 `reviews` 占位与 `dry-run.md` 禁写**：`worker._protected` 只保护 `reviews/**/*.placeholder.json` 与 `dispatch/**/dry-run.md` 是否真的不误伤 `codist.review run` 在 `reviews/` 下写入的新报告？在 Windows/POSIX 大小写、子目录、增删改、符号链接/junction 边界上有无遗漏？
3. **T03 干跑头收紧与 amend/新版本流程**：`_check_dry_run` 要求首次注册存在完整 64 位 `drawing_hash:` 行与合法带时区 `at:` 行、已注册版本按 DEC-08 跳过，会不会让正常 amend / 新版本流程死锁？另外全量套件实测暴露出 3 处授权写集之外的同步需求（`docs/DRAWING-CODES.md:71`、`tests/test_artifact_closure.py:512-515`、`tests/fixtures/{amend-cycle,scope-change}/dispatch/*/dry-run.md`），请核查这 3 处判断本身是否准确无误。
4. **合规与预算**：行数是否守住预算？有没有偷偷新增错误码、CLI 子命令、账本事件或改 `--stage` 默认值？是否严格未碰 `no_write` 列表中的任何文件（含 `drawing_arch_pin.py`、`docs/**` 等）？
