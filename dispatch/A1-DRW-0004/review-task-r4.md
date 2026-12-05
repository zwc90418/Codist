# DRW-0004 rev6 独立评审任务（A①-7，第 4 轮）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`。

第 3 轮（`dispatch/A1-DRW-0004/codex-r3.md`）结论 fail，2 条 finding；本轮已改：

- **F-02（提前移交）**：`src/codist/ownership.py` 新增 `_settled_sources`，`handover_map` 接受
  `sources` 过滤；`owner_of` 与 `check_registration` 只让“所在里程碑已 `milestone.closed`，或本图
  收口任务已 `task.accepted`”的声明图移交写权。`ac92_probe.py` 新增真实路径对照：已注册但 T05 未受理
  → `owner_of` 抛 `E_OWNER_DUPLICATE`；补旧格式 `task.accepted`（无 `drawing_id`）后 handover 生效、
  属主改指承接图。无账本/无 milestone 的合成夹具保持旧口径，不额外过滤。
- **F-09（旧格式受理）**：`src/codist/drawing.py` 的 `_task_is_accepted` 与 `plan_model.task_state`
  同口径：`payload.drawing_id` 缺省按全局受理；`tests/test_drawing_lifecycle.py` 新增
  `test_legacy_accepted_without_drawing_id_allows_close`。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=59377cf1ee3dd8225efd76176d7f8538fc9d0ae1713ef74c51cadaa49b41d413`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `dispatch/DRW-0004/dry-run.md`（末段是第 3 轮定稿 hash 与重跑说明）、`dispatch/A1-DRW-0004/run/dryrun/`。
- `dispatch/A1-DRW-0004/codex-r1.md`、`codex-r2.md`、`codex-r3.md`。
- `dispatch/A1-DRW-0004/tools/ac92_probe.py`、`ac94_probe.py`、`build_rev6.py`。
- `src/codist/ownership.py`、`drawing.py`、`dispatch.py`、`closure.py`、`closure_model.py` 的本轮改动。
- `tests/test_drawing_lifecycle.py`、`test_expect_code.py`、`test_owner_handover.py`、`test_event_payload_shapes.py`。
- `arch/ARCH-0001.md` 的 `modules`/`layers`；`prd/PRD-0001.md` 的 REQ-39/73/74/75 与 AC-55/92/93/94。

## 要判什么

1. **F-02 / F-09 是否真正关闭**：`_settled_sources` 是否覆盖“里程碑已收口”与“收口任务 accepted”两种
   事实；`handover_map` 的 `sources` 过滤是否只在有账本事实时生效、是否误伤合成夹具；`owner_of` 与
   `check_registration` 是否都走同一条过滤；旧格式 `task.accepted` 是否与 `plan_model` 一致。
2. **`@7` 迁移**：步骤三件套、交付物索引、wiring 负例码、created 覆盖、入口/模块可达；
   没有删除/改弱既有断言、case、交付物、scope。
3. **生产改动风险**：三个新增交付物是否覆盖实际改动文件与 REQ；`close_drawing` 收口任务门是否
   只对有收口任务的图生效；`dispatch.once` 收口门是否只拦未重开的图；`expect_code` 未声明时行为不变。
4. **上游 pin 与签名**：PRD rev33 / ARCH rev19 与机器块、账本一致；`drawing_hash` 与
   `confirmation.drawing_hash` 一致；`confirmation.at` 晚于 dry-run mtime。
5. **新引入的 P0/P1/P2**。

## 输出

- 第一行 `CONCLUSION: pass` / `pass-with-notes` / `fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格：`severity | id | path:line | 证据 | 为什么 | 怎么修`；severity 只用 P0/P1/P2/P3；
- 没有 finding 就写 `FINDINGS: 0`，不要凑数；
- `NOTES:` 可写非阻断说明。

不要运行 `unittest` / `pytest` / 任何写盘命令；不要用 Git；只读文件、`--help` 与文本检索。
