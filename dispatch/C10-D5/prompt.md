# C10-D5：引用依赖边钉 `ref.revision` + 恢复 DRW-0002 rev21 归档

## 0. 任务与已定方案（操作员已拍板，不要再选型）

修 `docs/TODO.md:240` 的债：`load_referenced_drawings` 把**当前主 md** 交给
`_trusted_handover`，依赖边语义来自“被引用图最新已注册 md”，没有钉 `ref.revision`。

**已定修法 A**：
1. `_read_referenced_drawing` 的 `handover` 改为取**被引用 revision 的已注册 md 块**
   （即函数里已验证过的 `contract`；主 md 升版后由 `drawings/archive/<id>.rev<rev>.md` 补回），
   取不到/核不过就 `[]`（fail-closed）。
2. 补一个受跟踪归档文件 `drawings/archive/DRW-0002.rev21.md`，内容从 git
   `10b7f00:drawings/DRW-0002.md` 原样恢复（只读命令）。已复核：该 blob 的机器块
   `revision=21`，`drawing_hash=aba6005cc9494a20b699e724bfce75d87e893df4c6785cc076168a30c00cffa3`，
   与账本 `drawing.validated` seq99 的 `payload.drawing_hash` 一致；handover 17 条里含
   `to_drawing=DRW-0005`（所以 DRW-0005 的三条无 `ref.reason` 引用仍成立）。
3. **不要动** `load_registered_entrypoints` 的“取每张图最新 revision”口径（那是
   `E_ENTRY_RELABELED` 的对照表，不是依赖边）。

## 1. 背景事实（已复核）

- `src/codist/drawing_inputs.py:266-313`：`markdown` 来自当前主 md；`contract` 是
  “主 md 命中该 revision 就用主 md，否则用 `drawings/archive/<id>.rev<rev>.md`”；
  当前第 312 行是 `content["handover"] = _trusted_handover(markdown, index, drawing_id)`。
- `_trusted_handover`（`:316-334`）只收“这张被引用图自己的、已注册的” md 块：
  先核 `markdown.drawing_id`，再核它自身 `(id, rev)` 的 `drawing.validated` 事件与 `drawing_hash`。
- 归档读取 `_read_historical_block`（`:206-219`）只认恰好该 revision 的快照；不存在就不猜。
- 现网影响：`DRW-0005` 的 EP-02/03/04 是 `ref{DRW-0002,21,EP-xx}` 且**没有 `ref.reason`**，
  依赖边完全靠 DRW-0002 的 handover；`drawings/archive/` 目前没有 `DRW-0002.rev21.md`。
  改完后必须证明 `drawing check drawings/DRW-0005.md --stage full` 仍退 0。
- 现有测试 `tests/test_entrypoint_reference.py` 有
  `test_artifact_wins_and_markdown_supplies_handover`（md rev21 == 产物 rev21，改后仍成立）、
  `test_historical_snapshot_restores_contract_after_main_md_advances`（只断言 schema/wiring）、
  `test_unregistered_markdown_handover_is_empty`。**不要弱化它们**；新语义要补新断言。

## 2. 要做的改动

1. `src/codist/drawing_inputs.py`：
   - 第 312 行改成 `content["handover"] = _trusted_handover(contract if contract_ok else None, index, drawing_id)`。
   - 更新 `_read_referenced_drawing` 与 `_trusted_handover` 的 docstring：handover 属于
     **被引用 revision**，不是主 md 的最新 revision；归档核验失败时 fail-closed 为 `[]`。
   - 不要把 `markdown` 参数删掉（`_trusted_handover` 仍需要它做身份/注册核验）。
2. 恢复归档文件 `drawings/archive/DRW-0002.rev21.md`：
   - 用 Python 以二进制从 `git show 10b7f00:drawings/DRW-0002.md` 取字节写入
     （不要用 PowerShell 重定向，避免编码/换行变化）。
   - 写入后**在同一份证据里**重算 `drawing_hash(解析出的机器块)`，必须等于
     `aba6005c…`；再跑一次 `python -m codist.drawing check drawings/DRW-0005.md --stage full`。
3. 在 `tests/test_entrypoint_reference.py` 补回归：
   - **钉 revision**：构造被引用图 rev21 有 handover A、主 md 升到 rev22 且 handover B、
     归档 rev21 为 A；断言 `load_referenced_drawings` 的 `handover` 是 A（不是 B）；
   - **无归档 fail-closed**：主 md 升到 rev22、无 archive、产物 rev21 合法；断言 `handover == []`
     且 `schema`/`architecture` 不出现（与现有资产口径一致）；
   - 保留原测试 `test_artifact_wins_and_markdown_supplies_handover`（md 与产物同 revision）不动。

## 3. 允许 / 禁止改动的文件

- 允许：`src/codist/drawing_inputs.py`、`tests/test_entrypoint_reference.py`、
  **新建** `drawings/archive/DRW-0002.rev21.md`。
- 禁止：其它 `drawings/` 文件、`drawings/REGISTRY.json`、`ledger/`、`arch/`、`prd/`、`reviews/`、
  `docs/`、`milestones/`。
- 不写 Git；不跑整仓 `unittest discover`；不嵌套 `codex exec`（被拒写 `blocked.md` 后停）。

## 4. 证据落盘（`dispatch/C10-D5/run/NN-*.out`）

1. `01-before-0005.out`：改动前 `{python} -m codist.drawing check drawings/DRW-0005.md --stage full`
2. `02-archive-restore.out`：`git show 10b7f00:drawings/DRW-0002.md` 的字节数、`revision`、
   重算 `drawing_hash`、与 seq99 对比
3. `03-after-0005.out`：改动后同一命令（期望 0）
4. `04-real-drawings.out`：`DRW-0001/0002/0005/0012` 四张 `--stage full`（全部 0）
5. `05-reference-tests.out`：`{python} -m unittest tests.test_entrypoint_reference -v`（改前/改后各一份）
6. `06-diff.out`：`git status --short` + `git diff --stat`

## 5. 交付

- `dispatch/C10-D5/report.md`，格式照 `dispatch/C9-A/report.md`；末尾 `STATUS: done|blocked`。
- 自评审：写 `dispatch/C10-D5/review-task-r1.md`，尝试
  `codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/C10-D5/codex-r1.md -`
  → 预期 `os error 5`，写 `blocked.md` 后停；外层复审由督导发。
