# 评审：DRW-0003 / T07

> 对象：收口 e2e 与总收据（`drawings/DRW-0003.md` T07）。
> 施工：DSH 子代理 `9179efc7`。评审：codex `gpt-6-astra` / high，只读。

## 结论

**能收。** P0/P1 无；1 条 P2（真账本逐字节比对只在成功路径），已用 `addCleanup` 兜住失败路径。

## 交付

| 文件 | 说明 |
|---|---|
| `tests/test_contract_closure_e2e.py` | 临时副本上四阶段：删 AC-05 manual → confirm 2、事件 74→74；恢复 → confirm 0、写一条 `milestone.closed`（seq 75）；check 0；再 confirm 幂等 0、事件 75→75。副本账本截到 seq 74、删 HEAD、`ledger.recover` 重建；真仓库账本逐字节比对（含失败路径 cleanup） |
| `dispatch/DRW-0003/receipt.md` | 总收据：C-01…C-04、副本四阶段、真账本 81→81、五条残留风险 |

## 复核

| 项 | 值 |
|---|---|
| C-01 `closure check --milestone M1 --json` | 0；gaps 0、closed true、seq 75、`event_digest_matches:false`（历史 digest 漂移） |
| C-02 `closure confirm --milestone M1 --json` | 0；`appended:false`、`idempotent:true`；真账本 81→81 |
| C-03 `unittest tests.test_contract_closure_e2e` | 0；`Ran 1 test in 809s OK` |
| C-04 `unittest discover -s tests -t .` | 0；920 tests OK，1 skip（e2e 在 discover 下自跳过，避免 closure 证据递归） |
| 副本四阶段 | 2→0→0→0；事件 74→74→75→75→75 |
| 前置六任务 C-01 | T01 6 / T02 13 / T03 7 / T04 7 / T05 53 / T06 4，全 0 |
| 冻结门 | `drawing check drawings/DRW-0002.md --require-checks` = 0；`closed_milestones('.') == {'M1'}` |

## 残留风险

1. M1 的 `ac_deferred` 两条（AC-02→M5、AC-61→M3）仍是“已记录、未验证”。
2. `docs/closure/M1.json` 已是事件投影；其中旧的 `milestone-closed-pending` 例外条目待清理。
3. `plan_model` 仍看不见 `task.*`（G-12）；`PROGRESS` 不反映任务状态。
4. M1 事件 digest `ea5c7ec5…` 与当前复跑 digest 不同（全量测试输出随用例数漂移）；
   `confirm` 按 `milestone_id` 幂等，`check --json` 的 `event_digest_matches` 报漂移，不改写历史。
5. e2e 可执行性约束：副本含 `.git`、两处副本内自洽修正（`plan --write`、`test_closed_milestones`
   的真仓库断言 skip）、只在显式模块路径跑，单次约 13.5 分钟。
