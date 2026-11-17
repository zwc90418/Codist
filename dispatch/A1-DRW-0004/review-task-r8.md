# DRW-0004 rev6 独立评审任务（A①-7，第 8 轮）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`。

第 7 轮（`dispatch/A1-DRW-0004/codex-r7.md`）只剩 1 条 P2：两个 `created` 反例只断言
`E_OWNER_DUPLICATE`，会被逐文件 `_global_owner_drift` 的同码兜底掩盖。本轮只收紧断言：

- `ScopeDriftConsumerTest.test_file_created_conflict_is_a_blocking_duplicate` 断言
  `src/codist/demo/new.py`、`line=0`（只有 `_check_created_global` 的文件分支会这样报）。
- `test_directory_created_conflict_is_a_blocking_duplicate` 断言 baseline 的
  `src/codist/demo.py`、`line=0`（只有目录 `created` 分支会这样报）。
- `dispatch/DRW-0004/dry-run.md` 末段记录；21 步与 C-02 已重跑，全部 exit 0。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393`。
- `dispatch/DRW-0004/dry-run.md`、`dispatch/A1-DRW-0004/run/dryrun/`。
- `dispatch/A1-DRW-0004/codex-r1..r7.md`、`tools/ac92_probe.py`。
- `src/codist/ownership.py`、`scope_drift.py` 等本轮改动。

## 要判什么

1. 两个 `created` 用例是否真的能区分 `_check_created_global` 的 `line=0` 阻断与逐文件兜底；
   五个 scope_drift 消费者用例是否仍真实、是否覆盖正常移交对照。
2. `@7` 迁移未被破坏；没有删除/改弱既有断言、case、交付物、scope。
3. 上游 pin、`drawing_hash`、`confirmation.at` 与 dry-run mtime。
4. 新引入的 P0/P1/P2。

## 输出

- 第一行 `CONCLUSION: pass` / `pass-with-notes` / `fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格；没有 finding 写 `FINDINGS: 0`；
- `NOTES:` 可写非阻断说明。

不要运行 `unittest` / `pytest` / 任何写盘命令；不要用 Git；只读文件、`--help` 与文本检索。
