# DRW-0004 rev6 独立评审任务（A①-7，第 7 轮）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`。

第 6 轮（`dispatch/A1-DRW-0004/codex-r6.md`）只剩 1 条 P2：`scope_drift.check` 消费面没有
覆盖 `E_OWNER_DUPLICATE` 的阻断转换。本轮只补收据，未改生产代码与图纸 hash：

- `dispatch/A1-DRW-0004/tools/ac92_probe.py` 新增 `ScopeDriftConsumerTest`：
  - 损坏账本 + 普通修改 → `scope_drift.check` 返回 `E_OWNER_DUPLICATE`；
  - 账本存在但 M9 未收口 + 普通修改 → `E_OWNER_DUPLICATE`；
  - M9 已收口 → handover 改指，普通修改判 `E_SCOPE_DRIFT`，不是 `E_OWNER_DUPLICATE`；
  - 损坏账本 + 文件 `created` → `E_OWNER_DUPLICATE`；
  - 损坏账本 + 目录 `created`（baseline 覆盖 receiver 路径）→ `E_OWNER_DUPLICATE`。
- `dispatch/DRW-0004/dry-run.md` 末段记录了本次补强；21 步与 C-02 已重跑，全部 exit 0。

## 对象

- `drawings/DRW-0004.md`：`codist/drawing@7`、`revision=6`、`drawing_hash=888d07746391f342c3ea6bf27433c18c1d8a4ef114247aac3d0f91d6c59c9393`。
- `dispatch/DRW-0004/dry-run.md`、`dispatch/A1-DRW-0004/run/dryrun/`。
- `dispatch/A1-DRW-0004/codex-r1..r6.md`、`tools/ac92_probe.py`、`tools/build_rev6.py`。
- `src/codist/ownership.py`、`scope_drift.py` 等本轮改动。
- `arch/ARCH-0001.md`、`prd/PRD-0001.md` 的相应章节。

## 要判什么

1. F-12 的五个消费者反例是否真的经 `scope_drift.check`、是否覆盖普通修改/文件 created/目录 created，
   是否断言 `E_OWNER_DUPLICATE`，正常移交对照是否判 `E_SCOPE_DRIFT`。
2. `@7` 迁移未被破坏；没有删除/改弱既有断言、case、交付物、scope。
3. 上游 pin、`drawing_hash`、`confirmation.at` 与 dry-run mtime 关系。
4. 新引入的 P0/P1/P2。

## 输出

- 第一行 `CONCLUSION: pass` / `pass-with-notes` / `fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格：`severity | id | path:line | 证据 | 为什么 | 怎么修`；
- 没有 finding 就写 `FINDINGS: 0`，不要凑数；
- `NOTES:` 可写非阻断说明。

不要运行 `unittest` / `pytest` / 任何写盘命令；不要用 Git；只读文件、`--help` 与文本检索。
