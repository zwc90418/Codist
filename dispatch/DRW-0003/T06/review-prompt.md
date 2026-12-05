# 独立只读评审：DRW-0003 / T06

你是独立评审者，只读。仓库根：`F:\codist`。不要改文件、不要跑写命令。

对象：事件消费者（`drawings/DRW-0003.md` T06）。
交付：`src/codist/prd_revision.py` 的公开 `closed_milestones`、`tests/test_closed_milestones.py`、
`dispatch/DRW-0003/declarations.md`、`dispatch/DRW-0003/T06/receipt.md`。

## 判据

1. `closed_milestones(root)` 是否只读账本验证过的 `milestone.closed`，取 `payload.milestone_id`；
   缺事件/坏账本是否空集；重复是否去重；有没有偷读 `docs/closure/M1.json`。
2. `check_milestone` 是否仍读事件（`_closed_milestones` 的 `(set, error)` 保留），没有改语义。
3. `declarations.md`：21 键闭集是否真没加；收口字段是否都能落到既有键。
4. 测试 4 条是否覆盖：真仓库 M1、无事件（投影诱饵仍空集）、无账本、去重。
5. 有没有改其他产品文件/增错误码；`prd_revision.py` 行数（470，超 400，例外由督导 rev9 登记）。
6. 有没有新 P0/P1。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
