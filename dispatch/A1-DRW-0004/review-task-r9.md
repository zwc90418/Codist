# DRW-0004 rev6 独立评审任务（A①-7，第 9 轮 / 终审）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`。

第 8 轮已 `pass / FINDINGS: 0`。之后为让注册副本全量套件真正转绿，做了三处**收据/兼容**修补，
请终审确认它们没有引入新 finding：

1. `src/codist/ownership.py`：`E_OWNER_DUPLICATE` 只在跨图双声明（`"两图都声明"`）时转阻断；
   同一张图内多个任务声明同一模块仍走原 `E_SCOPE_DRIFT`，避免把 DRW-0001 的存量任务声明冲突
   误报成跨图属主冲突（`test_scope_drift_other_task_path_is_coded` 依赖）。
2. 新增 `drawings/archive/DRW-0004.rev5.md`：已注册 rev5 的正文快照，供 DRW-0002 的
   `ref{DRW-0004,rev5,EP-05}` 在 rev6 升版后仍可核；内容逐字节等于 rev5 注册正文。
3. `tests/test_drawing_arch_pin.py` 的 DRW-0004 期望 schema 从 `@5` 改为 `@7`（注册副本的当前事实）；
   `docs/PROGRESS.md` 用 `codist.plan --write` 刷新。

全量套件在 `%TEMP%` 注册副本（先 `--stage full` 注册 rev6、再 `plan --write`）：
`Ran 3038 tests ... OK`。真仓库 `drawing check --stage list` / `review check` 均 pass。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `drawings/archive/DRW-0004.rev5.md`（rev5 快照）、`drawings/DRW-0004.rev5.json`（已注册产物）。
- `dispatch/DRW-0004/dry-run.md`、`dispatch/A1-DRW-0004/run/dryrun/`、`run/03-unittest-all.out`、`run/04-full-copy.out`。
- `reviews/DRW-0004.rev6.review.json`（现有 8 轮记录；终审通过后补第 9 条 exit）。
- `dispatch/A1-DRW-0004/codex-r1..r8.md`、`tools/ac92_probe.py`、`tools/ac94_probe.py`、`tools/build_rev6.py`。
- `src/codist/ownership.py`、`drawing.py`、`dispatch.py`、`closure.py`、`closure_model.py`、`scope_drift.py`。
- `tests/test_drawing_lifecycle.py`、`test_expect_code.py`、`test_owner_handover.py`、`test_event_payload_shapes.py`、`test_drawing_arch_pin.py`。

## 要判什么

1. 三处终审修补是否只影响“跨图冲突 vs 同图任务声明冲突”的区分，是否真的让 DRW-0002 的 rev5
   引用链可核，是否把测试基线改成注册副本的当前事实而不是放宽断言。
2. `@7` 迁移未被破坏；没有删除/改弱既有断言、case、交付物、scope。
3. 上游 pin、`drawing_hash`、`confirmation.at` 与 dry-run mtime；`reviews/DRW-0004.rev6.review.json`
   与最终 md 字节/hash 一致。
4. 新引入的 P0/P1/P2。

## 输出

- 第一行 `CONCLUSION: pass` / `pass-with-notes` / `fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格；没有 finding 写 `FINDINGS: 0`；
- `NOTES:` 可写非阻断说明。

不要运行 `unittest` / `pytest` / 任何写盘命令；不要用 Git；只读文件、`--help` 与文本检索。
