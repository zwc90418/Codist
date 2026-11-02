# 评审：DRW-0003 / T04

> 对象：冻结门（`drawings/DRW-0003.md` T04）。施工：DSH 子代理 `e4579069`。
> 评审：codex `gpt-6-astra` / high，`--sandbox read-only`，两轮。

## 1. 结论

**能收。** 第一轮 P0/P1 无、P2 一条（`scope.revision` 的 `2.0`/`True` 冒充整数）；
修复后第二轮「未发现新增问题」。

## 2. 交付

| 文件 | 说明 |
|---|---|
| `src/codist/drawing.py` | full 注册前置 `_milestone_frozen`：里程碑已收口 → 新 revision 拒（`E_MILESTONE_NOT_READY` / `/milestone`，message 合同句）；账本已有完全相同的 `(drawing_id, revision, drawing_hash)` → 放行；合规 `operator.override` → 放行；`--stage list` 不判。400 行，未超 400 |
| `tests/test_milestone_frozen.py` | 7 条：新 revision 拒、合规 override 放行、缺字段/scope 不匹配拒、`2.0`/`True` 拒、未收口里程碑不受影响、同版本精确重放放行 |
| `tests/support.py` + 7 个测试文件 | M1 收口后的**测试侧附带动手**：`drop_closed_milestone` / `copy_unclosed_root` 把夹具世界恢复成“M1 未收口”；不放宽任何产品断言 |
| `dispatch/DRW-0003/T04/receipt.md` | 证据与逐条附带动手 |

## 3. codex 两轮

| 轮 | 结论 | 问题 | 处置 |
|---|---|---|---|
| 1 | 不能收 | P2：`scope.revision` 只 `==`，`2.0`/`True` 可冒充整数 | 改成 `type(...) is int`；新增 `test_override_revision_must_be_a_real_int` |
| 2 | **能收** | 无新增 | `drawing.py` 仍 400 行；整数 2 正常放行 |

## 4. 督导独立复核

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_milestone_frozen` | 0 | 7 tests OK |
| `{python} -m unittest tests.test_drawing_contract tests.test_drawing_checks` | 0 | 56 tests OK |
| `{python} -m codist.drawing check drawings/DRW-0002.md --require-checks` | 0 | pass（收口后精确重放放行） |
| `{python} -m codist.drawing check drawings/DRW-0001.md` | 0 | pass |
| `{python} -m unittest discover -s tests -t .` | 0 | 898 tests OK |

## 5. 残留风险

1. 冻结门在 `check_file` 的持有账本锁区间内，读事件 + 精确匹配；它不写盘，幂等。
2. 测试侧 fix-only 改的是“夹具世界”（去收口副本），不是产品语义；`tests/support.py` 不含
   `current.jsonl` 字面量，`test_plan_segments` 的显式 allowlist 仍绿。
3. `operator.override` 的 payload 仍无 `validate_payload` 分支（账本层不校验），本图只在冻结门里判；
   若后续别处也消费 override，需补事件级 payload 契约。
