# DRW-0004 rev6 独立评审任务（A①-7，第 6 轮）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`。

第 5 轮（`dispatch/A1-DRW-0004/codex-r5.md`）结论 fail，3 条 finding；本轮已改：

- **F-02（archive-only fail-open）**：`ownership._settled_sources` 改为：`ledger/` 不存在或
  `ledger_store.empty_skeleton(root)` 为真 → 不过滤（兼容夹具）；其余读取失败或空事件 → 空集
  （fail-closed，含只剩 `archive/` 的残留）。`ac92_probe.py` 增加 archive-only 反例。
- **F-12（全局属主冲突被吞）**：`_global_owner_drift` 与 `_check_created_global` 对
  `OwnershipError.code == "E_OWNER_DUPLICATE"` 转成阻断 Issues，不再 `return None/continue`。
- **F-13（scope_drift.py 未入合同）**：T03 增补 `src/codist/scope_drift.py` 交付物（REQ-73 回指、
  `infrastructure{owner,reason}`），生成脚本同步；21 步与 C-02 已重跑。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `dispatch/DRW-0004/dry-run.md`（末段是第 5 轮定稿 hash 与重跑说明）、`dispatch/A1-DRW-0004/run/dryrun/`。
- `dispatch/A1-DRW-0004/codex-r1..r5.md`、`tools/ac92_probe.py`、`tools/ac94_probe.py`、`tools/build_rev6.py`。
- `src/codist/ownership.py`、`drawing.py`、`dispatch.py`、`closure.py`、`closure_model.py`、`scope_drift.py`。
- `tests/test_drawing_lifecycle.py`、`test_expect_code.py`、`test_owner_handover.py`、`test_event_payload_shapes.py`。
- `arch/ARCH-0001.md` 的 `modules`/`layers`；`prd/PRD-0001.md` 的 REQ-39/73/74/75 与 AC-55/92/93/94。

## 要判什么

1. **F-02 / F-12 / F-13 是否真正关闭**：archive-only 是否 fail-closed；全局属主冲突是否变成
   阻断而不是被吞；`scope_drift.py` 是否入合同。
2. **`@7` 迁移**：步骤三件套、交付物索引、wiring 负例码、created 覆盖、入口/模块可达；
   没有删除/改弱既有断言、case、交付物、scope。
3. **生产改动风险**：`_settled_sources` 的兼容/fail-closed 边界；`close_drawing` 收口任务门；
   `dispatch.once` 收口门与重开顺序；`expect_code` 未声明分支；root 传递。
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
