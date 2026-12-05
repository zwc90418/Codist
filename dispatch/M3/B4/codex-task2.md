# B4 codex 复核（第 2 轮）：只判上一轮 P1/P2 是否真的修好，以及修复有没有引入回归

你是只读评审。仓库 `F:\codist`（Python 3.12；`$env:PYTHONPATH='F:\codist\src'`）。
**不要改任何文件、不要写账本、不要跑会写盘的命令**（`amend` / `close` / `reopen` 会写盘；
`unittest` 只在临时根写，可以跑）。

上一轮（`dispatch/M3/B4/codex.round1.md`）给了 6 项 P1 / 3 项 P2。本轮改动如下，请逐条核验
“是否真修好、有没有把别的东西弄坏”：

1. **P1-1 scope amend 绕过冻结** → `amend_findings(reason="scope")` 现在也调用
   `accepted_freeze`（`src/codist/drawing.py`），测试
   `tests/test_scope_change_log.py::ScopeAmendTest::test_scope_amend_cannot_drop_an_accepted_task`。
2. **P1-2 上一版 scope/milestone 来自未核验 registry** → `prior_revision`
   （`src/codist/drawing_registry.py`）不再读 registry 的 `scope`/`milestone`：
   scope 由上一版任务 traces 反推（注册图两方向都成立），milestone 只认
   `drawing.validated.payload.milestone`（封装 hash 覆盖）；旧事件没有 milestone 时退回
   `drawings/<id>.md` / `drawings/archive/<id>.rev<n>.md`（必须 `drawing_hash` 对得上事件），
   再没有就返回 `None` 让 amend fail-closed。**重放不再往账本追加 enrichment**（真账本
   不因校验长胖；这一条请特别复核：`_commit` 现在对已注册 hash 只复用已有事件）。
3. **P1-3 普通 full check 改 scope 不落范围记录** → `revision_delta` 现在返回
   `(findings, record)`，`check_file` 在 scope 真有增删时以 `reason:"scope"` +
   `scope_change` 提交；测试 `test_plain_revision_bump_records_the_scope_change`。
4. **P1-4 superseded 可被再 skip 成 deferred 后复活** → `plan_model.fold_skips` 禁止覆盖
   superseded 终态；测试 `test_superseded_cannot_be_downgraded_to_deferred`。
5. **P1-5 改指后没复查 skip 状态/环** → 新增 `plan_model.resolve_dependency`（多跳、
   防环、按失效任务所在图解析 superseded_by），`drawing_graph.check_skipped_dependency`
   与 `retarget`/`ready_tasks` 共用这条链；改指后自环/成环报 `E_DEPEND_SKIPPED`；
   测试 `test_superseded_replacement_that_creates_a_self_loop_is_refused`、
   `test_superseded_replacement_in_another_task_is_accepted`、
   `CrossDrawingSkipTest`。
6. **P1-6 ready_tasks 把 skipped 任务列为就绪** → `ready_tasks` 跳过 skip 表里的节点且
   不把它计入 satisfied；测试 `test_ready_tasks_excludes_skipped_nodes`。
7. **P2-1 空差集不核对虚报 removed_refs** → `scope_delta` 无论差集是否为空都核对
   `removed_refs` 的归属；测试 `test_bogus_removed_refs_without_a_delta_is_refused`。
8. **P2-2 skip-resume 正例夹具非法** → `dispatch/M3/B4/build-fixtures.py` 补了
   `T01 deferred → resumed` 的合法前序；`tests/fixtures/skip-resume/` 已重建，
   `check --stage full` 退出 0。
9. **P2-3 原子性与说明不一致** → `_amend_commit` docstring 分“提交前失败”与
   “替换阶段失败（事件已在链里，重跑幂等重建）”；`CommitAtomicityTest` 增加两个
   `os.replace` 故障注入 + 重跑恢复断言。

## 请重点检查

- 上述 9 条是否真修好（给“已修 / 未修 / 部分修”的结论，附只读复现）。
- **新增回归**：`_commit` 不再 enrichment 后，旧 revision 的 milestone 仍然可取得吗
  （读哈希对得上的已注册正文）；真账本是否真的不会被 `check` 写入。
- `docs/DRAWING-CODES.md` §8.18 的叙述是否与实现一致（scope 由 traces 反推、milestone
  来自事件/正文、普通升版也写范围记录）。
- `tests/test_check_registry.py::test_event_only_is_accepted` 恢复“重复校验 +0”的断言
  是否诚实（不是把旧断言放宽）；`tests/test_drawing_contract.py` 的 payload 键集新增
  `milestone` 是否属于契约变更而非放宽。
- 已知不变项：`docs/capability-baseline.json` 仍不归施工会话改（
  `test_code_capability_trace` 仍红）；`drawings/DRW-0012.md` 的 wiring negative 仍写
  `expect_exit 3` 而实际 block 拒绝是 2（图纸已注册，本会话不得改）。

## 输出格式

`P0 / P1 / P2` 分级 + `文件:行` + 结论（已修/未修/部分修/新发现）+ 只读复现命令。
最后一句：是否可交督导验收。
