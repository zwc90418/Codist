# DRW-0004 T05 收据：收口 → 冻结 → 重开 → 预算

> 本文件是 `drawings/DRW-0004.md` rev3 里 T05 D-01 声明的交付物；rev3 注册时它**还不存在**（2026-11-03 codex round8 P1 抓到的收据缺口），本轮补交。内容只写**已实现且已被断言**的行为；没验到的分句在 §4 单列，不冒充通过。

## 1. 覆盖的 AC 与命令（全部离线、exit 0）

| AC | verify.cmd | 本次实跑 | 断言了什么 |
|---|---|---|---|
| AC-92 | `{python} -m unittest tests.test_drawing_lifecycle` | `Ran 3 tests` / OK | 收口事件写 `drawing.closed`；收口后**精确重放放行、新块被冻结**；`close_drawing` 只接受已注册的 `(drawing_id, revision)` |
| AC-93 | `{python} -m unittest tests.test_drawing_reopen` | `Ran 5 tests` / OK | 只有已收口的图能重开；重开事件带 `reason`/`capability_ref`/`scope` 且三缺一即拒；重开次数计入预算（第 4 次报“超过预算（REQ-39 默认 3）”） |
| AC-94 | `{python} -m unittest tests.test_expect_code` | `Ran 1 test` / OK | `codist.prd check` / `codist.drawing check` / `codist.milestones check` / `codist.plan --check` 四个入口的拒绝都把 `E_*: 详情` 写到 **stderr 首行** |
| （e2e） | `{python} -m unittest tests.test_drawing_lifecycle_e2e` | `Ran 1 test` / OK | 一条链上看到 `drawing.validated → drawing.closed → drawing.reopened` 三个事件，且重开事件保留 scope |

## 2. 关键行为（可复核的事实）

- **收口即冻结**：`drawing.drawing_closed(block, events)` 在收口后对**新块**返回 `True`；对与账本 `drawing_hash` 相同的块返回 `False`（精确重放不算再改）。断言位置：`tests/test_drawing_lifecycle_e2e.py::LifecycleE2ETest.test_close_freeze_reopen`、`tests/test_drawing_reopen.py::ReopenTest.test_closed_drawing_freezes_a_new_block_but_allows_exact_replay`。
- **重开预算**：`src/codist/drawing.py::reopen_drawing` 的 `reopens >= 3` 判据真被测试打到（不是只读代码）；第 4 次抛 `ValueError` 且文案含“预算”。
- **空理由/空凭据/空范围**：三种都拒，测试逐条断言。

## 3. 与 REQ-73 / REQ-74 / REQ-75 的对应

- REQ-73（收口把任务推到终态、收口留账）→ AC-92 的 `drawing.closed` 与冻结断言。
- REQ-74（重开只能加 repair/fix-only、要留账、预算）→ AC-93 的 `drawing.reopened` 载荷与预算断言。
- REQ-75（内置码写 stderr 首行、`expect_code`）→ AC-94 的四入口断言。

## 4. 仍未验到的分句（欠账，不冒充通过）

| # | 分句 | 现状 | owner / 到期 |
|---|---|---|---|
| 1 | REQ-74 “重开的图重新取得写权” | `drawing_closed` 只看有没有 `drawing.closed` 事件，**没有把之后的重开事件算进冻结判定**；即重开后同一张图仍被判冻结。这是实现缺口，不是收据问题 | DRW-0004 下一次升版（T02/T03）；到期：M2 收口复核前 |
| 2 | REQ-74 “只能加 repair 或 fix-only 任务、不得改已受理任务的 traces/断言” | 目前没有检查器判“重开后任务类型只能是 repair/fix、已受理 traces 不可改”；`scope` 只被记录，没有被消费 | DRW-0004 下一次升版（T03）；到期：同一轮 |
| 3 | REQ-74 “重开的图不能把已交出去的模块再抢回来” | 依赖 handover/属主派生的事后判定，未写专门断言 | DRW-0004 下一次升版（T02）；到期：同一轮 |

这三条是**本轮之前就存在**的实现缺口，不属于 rev3 的升版范围（升 `@4` 不改行为，只补 REQ-62 追溯与 AC 步骤）；已同步到 `docs/TODO.md` 第 8 轮段。

## 5. 复跑方式

```text
$env:PYTHONPATH="<仓库根>/src"
py -m unittest tests.test_drawing_lifecycle tests.test_drawing_reopen tests.test_expect_code tests.test_drawing_lifecycle_e2e
```

预期：全部 `OK`、exit 0（2026-11-03 第 8 轮实测：3 / 5 / 1 / 1 条）。

## 6. rev4 补记（2026-11-04 第 12 轮）

rev4 加了 `EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`kind:"cli"`、
`e2e` 同串），T05 因此追加第 9 步 **C-11** 原样执行它的 e2e（`E_INTEGRATION_NOT_LAST` 要求
集成任务覆盖每条入口的 `(e2e.cmd, expect_exit)`）。实测：`{python} -m codist.milestones check`
exit 0、无输出、**不写账本**（前后事件数 142 → 142）。C-01…C-05 / C-08…C-10 的命令、编号与
顺序未变；§1–§4 的其它结论不受影响。
