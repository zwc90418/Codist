# 独立只读评审：DRW-0003 / T01

你是独立评审者，只读。不要修改任何文件、不要跑任何写命令（不要 commit、不要 append 账本）。
仓库根：`F:\codist`。

评审对象：`DRW-0003` 的 T01（合同在 `drawings/DRW-0003.md` 机器块 `tasks[0]`，rev3 已注册，只读）。
施工收据：`dispatch/DRW-0003/T01/receipt.md`。改动用 `git diff` 看（工作树未提交）。

## 判据

1. `milestone.closed` 是否进了 `EVENT_TYPES`，能力表是否只给 `validator`，导入期一致性是否仍成立。
2. `validate_payload` 的 `milestone.closed` 分支是否**恰好** `{milestone_id, evidence_digest}` 两键；
   `milestone_id` / `evidence_digest` 的类型与形状是否真的被校验，不是“非空即可”。
3. `tests/test_ledger_core_closure.py` 的五条断言是否真的能抓错，还是自证/同义反复；
   特别是 worker 被拒留痕、payload 缺键/多键、闭集规模。
4. 附带动手（`tests/test_capability_table.py`、`tests/test_ledger_schema.py` 去掉写死 31）是否只是消除
   写死数字，还是顺手放宽了断言；原来那条 `len == 31` 的 ratchet 是否被换成了同义反复。
5. 有没有碰合同禁止的文件（drawings/prd/ledger/docs/closure/AGENTS），有没有新增错误码或第二条状态源。
6. 与已注册事实是否矛盾（31 类 → 32 类、payload 上限、封套 11 字段）。

## 输出

按 P0 / P1 / P2 分级，每条给 `文件:行`、问题、为什么、建议改法。最后一句写
**能收** 或 **不能收（P0/P1 未清）**。没有问题的项也要明确写“未发现问题”。
