# 评审：DRW-0003 / T05

> 对象：manual AC 判定按里程碑取（`drawings/DRW-0003.md` T05）。
> 施工：DSH 子代理 `3fbb28f9`。评审：codex `gpt-6-astra` / high，`--sandbox read-only`，两轮。

## 1. 结论

**能收。** 第一轮 P1（推导失败返回空集）+ 2 条 P2（milestone 格式、收据行数），
修复后第二轮「P0/P1 未发现新增问题」。

## 2. 交付

| 文件 | 说明 |
|---|---|
| `src/codist/checklist.py` | `manual_path(milestone)`、`manual_ac_ids(root, milestone)`；四个 manual API 加 `milestone="M1"`；M1 既有 12 条与旧路径不变；M2 由 plan→PRD 推出 6 条 |
| `tests/test_manual_milestone.py` | 16 条：M1 golden 12、M2 六条、临时 root verified、缺记录/open、缺 plan/PRD、缺 verify/acceptance/非字符串/空集/非法 milestone |
| `dispatch/DRW-0003/T05/receipt.md` | 证据、M1/M2 数、R1（closure 调用点）、R2（行数例外） |

## 3. codex 两轮

| 轮 | 结论 | 问题 | 处置 |
|---|---|---|---|
| 1 | 不能收 | P1：缺 verify / 缺 acceptance / 引用 `[None]` 都返回空集；P2：`manual_ac_ids` 不校验 milestone；P2：收据行数写 446/167 | 已改：`manual_path` 入口校验；缺 verify/acceptance/非字符串/空集一律 `ValueError`；补 5 条负例；收据改 478/227 |
| 2 | **能收** | 仅 P2：收据测试计数 48/11 过时 | 已改为 53/16 |

## 4. 督导独立复核

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_manual_milestone tests.test_contract_checklist` | 0 | 53 tests OK |
| `{python} -m unittest discover -s tests -t .` | 0 | 全量 OK（T04 898 + T05 新增 16） |
| `{python} -m codist.ledger verify --full` | 0 | 通过 |
| `{python} -m codist.plan --check` | 0 | 一致（rev8 后已 `plan --write`） |

## 5. 规模与例外

`checklist.py` 400 → **478** 行；`DRW-0003` 升 **rev8**（seq 80），`ratchet_exceptions` 加
`src/codist/checklist.py:478`（owner=supervisor、due=DRW-0005）。

## 6. 残留风险

1. **R1**：`closure._l1_inputs` 仍用默认 M1 调 `manual_status`；M2 收口时接线一行，留给 DRW-0004。
2. **R3**：M2 的 6 条是 PRD rev14 的推导值；PRD 升版若动 M2 acceptance，golden 会红（预期）。
3. `manual_ac_ids` 对“里程碑真的没有 manual AC”也抛错；当前 M1–M6 都有 manual AC，若未来出现
   无 manual AC 的里程碑，需先改合同再放宽。
