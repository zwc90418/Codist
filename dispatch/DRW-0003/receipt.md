# DRW-0003 / T07 总收据 —— 收口 e2e 与总收据

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[6]`（T07，只读）。
> 任务书：`dispatch/DRW-0003/T07/prompt.md`。
> 结论：D-01 / D-02 已交付；C-01…C-04 全绿（退出码全 0）；隔离副本上的四阶段
> 收口链路跑通，真仓库账本 **81 → 81** 条、未追加事件。
> **`propose(continue)`**；没有需要 `fix-only` 的产品缺口，残留风险见 §6。

## 1. 文件清单

| # | 文件 | 动作 | 说明 |
|---|---|---|---|
| 1 | `tests/test_contract_closure_e2e.py` | 新建（210 行，1 条 e2e） | 临时副本：截断到 seq 74 → `recover` → 有缺口 confirm 2 → 补齐写事件 → check 0 → 幂等 |
| 2 | `dispatch/DRW-0003/receipt.md` | 新建 | 本文件 |

未改：`src/codist/**`（T01–T06 冻结）、`drawings/**`、`prd/**`、`ledger/**`、
`docs/**`、其他测试。未提交 Git；两个文件均为 UTF-8 无 BOM、LF。

## 2. C-01…C-04（真仓库 + 副本）

执行环境：`py -3.12`（3.12.9），`cwd` = `<仓库根>`，
`$env:PYTHONPATH="<仓库根>/src"`；每条命令单独跑并核对 `$LASTEXITCODE`。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `py -3.12 -m codist.closure check --milestone M1 --json` | **0** | 缺口 0；`closed:true`；事件 seq **75**；`event_digest_matches:false`（见 §6-R4）；本轮 digest `eb1a69c2…` |
| C-02 | `py -3.12 -m codist.closure confirm --milestone M1 --json` | **0** | 缺口 0；`appended:false`、`idempotent:true`；真账本 **81 → 81** 条 |
| C-03 | `py -3.12 -m unittest tests.test_contract_closure_e2e` | **0** | `Ran 1 test in 809.362s ... OK`；四阶段断言见 §4 |
| C-04 | `py -3.12 -m unittest discover -s tests -t .` | **0** | `Ran 920 tests ... OK (skipped=1)`；唯一 skip 是 C-03 的 e2e 在 discover 下的自跳过（见 §6-R5） |
| 附 | `py -3.12 -m codist.drawing check drawings/DRW-0003.md --require-checks` | **0** | `pass`；T07 的 `created` 两份交付物与图纸声明一致 |

C-01 的 `counts`：32 REQ / 41 AC；145 条任务证据 / 41 条 AC 证据；
6 条红转绿控制（`DRW-0001/T01/C-01`、`T02/C-01`、`T04/C-01`、`T05/C-01`、
`T06/C-01`、`T07/C-01`，expect=1、actual=0，pair 均 C-03）按配对规则放行。

## 3. 真账本事件数前后

| 时点 | 事件数 | 链尾 |
|---|---|---|
| T07 开工前 | **81** | `seq=81`、`hash=2016ed830329fc55e26ddee613fb14874f5369ae6a35deee15c53b90bae58e33` |
| T07 收据时 | **81** | 同上；C-02 幂等，未追加 |

M1 的收口事件仍是 **seq 75**，payload 恰为
`{"milestone_id":"M1","evidence_digest":"ea5c7ec5c3a6324f38e1b083093ed2975ac73679a08f45e86c3e3ee9f9fc0df1"}`；
它是历史事实，T07 不改写、不追加第二条。C-03 的副本 e2e 只在临时目录里动账本，
测试末尾逐字节比对真仓库账本当前段，未变化。

## 4. 副本 e2e 四阶段（C-03）

副本准备（`tests/test_contract_closure_e2e.py::_prepare_before_m1_close`）：

1. 仓库（含 `.git`，忽略 `__pycache__`/`*.pyc`/`.lock`）复制到 `TemporaryDirectory`；
2. 账本当前段按 **字节** 截到前 **74** 条（第 75 条必须是 M1 的 `milestone.closed`，
   否则显式失败），事件数 74；
3. 删副本 `ledger/HEAD.json`（原 HEAD 指向截断前的 seq 81，不删会先被 recover 拒为
   `E_SEGMENT_TAMPERED`），跑 `py -3.12 -m codist.ledger recover`，退出 0、HEAD 重建到 74；
4. 副本里先 `codist.plan --write`，让 `docs/PROGRESS.md` 与截断后的账本自洽；
5. 只在副本里给 `tests/test_closed_milestones.py` 的 `RealRepositoryTest` 加 skip
   （它断言“真仓库 M1 已收口”，副本模拟的正是收口前；本仓文件未动）。

| 阶段 | 动作 | 退出码 | 事件数 | 关键断言 |
|---|---|---|---|---|
| (a) 有缺口 | 删 `dispatch/M1/manual.jsonl` 的 AC-05 记录 → `confirm --milestone M1 --json` | **2** | 74 → **74** | `gaps` 含 `AC-05`；无 `milestone.closed`；有缺口不写事件 |
| (b) 补齐 | 恢复 AC-05 原记录 → `confirm` | **0** | 74 → **75** | `appended:true`；恰好一条 `milestone.closed`，seq 75，actor `validator/codist.closure` |
| (c) 判据 | `check --milestone M1 --json` | **0** | **75** | `ok:true`、`closed:true`、`gaps:[]` |
| (d) 幂等 | 再 `confirm` | **0** | **75** | `idempotent:true`、`appended:false`；仍只有一条收口事件 |

四个阶段都在同一个临时副本上顺序执行；每个阶段都是独立子进程（`py -3.12 -m
codist.closure …`），不是进程内 mock。测试结束临时目录销毁，不在仓库里留 root。

## 5. 六个前置 C 断言、冻结门与消费者

T07 汇总复跑（本轮全部退出 0）：

| 任务 | C-01 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| T01 | `py -3.12 -m unittest tests.test_ledger_core_closure` | **0** | `Ran 6 tests ... OK` |
| T02 | `py -3.12 -m unittest tests.test_milestone_close` | **0** | `Ran 13 tests ... OK` |
| T03 | `py -3.12 -m unittest tests.test_drawing_codes_have_fix` | **0** | `Ran 7 tests ... OK` |
| T04 | `py -3.12 -m unittest tests.test_milestone_frozen` | **0** | `Ran 7 tests ... OK` |
| T05 | `py -3.12 -m unittest tests.test_manual_milestone tests.test_contract_checklist` | **0** | `Ran 53 tests ... OK` |
| T06 | `py -3.12 -m unittest tests.test_closed_milestones` | **0** | `Ran 4 tests ... OK` |

- **冻结门一条**：`py -3.12 -m codist.drawing check drawings/DRW-0002.md --require-checks`
  → **0**（`pass`）：M1 已收口的真图按精确重放放行，冻结门没有误伤历史。
- **消费者一条**：`closed_milestones(".")` → **`['M1']`**，退出 0；只读账本事件，
  不读 `docs/closure/M1.json`（T06 的 `RealRepositoryTest` 同时断言默认根与显式根一致）。

## 6. 残留风险（五条）

1. **M1 的 `ac_deferred` 仍是两条未验证**：AC-02→M5、AC-61→M3（记录在
   `docs/closure/M1.json` 的 `ac_deferred`，计入覆盖但不算已验证）。M1 的“全绿”
   不包含它们；到期后由对应里程碑的督导 tick 消费。
2. **`docs/closure/M1.json` 已从文档级收口转为事件投影**：权威是账本 seq 75，投影里的
   `basis`/`document_evidence`/`exceptions`/`review`/`manual` 是历史字段；旧例外
   `milestone-closed-pending`（due `M2/DRW-0003`）已随 T02 收口过期，需要督导另行清理，
   T07 无权改 `docs/**`。
3. **`plan_model` 还看不见 `task.*`（G-12）**：本图的“已受理/已验收”是文档级事实，
   `docs/PROGRESS.md` 与 plan 的任务状态不随评审变化；任务状态机归 DRW-0004，
   T07 不补。
4. **digest 漂移是设计内可见事实**：seq 75 冻结 digest `ea5c7ec5…`，今天复跑得到
   `eb1a69c2…`（全量测试输出随用例数增长而漂移）；`check`/`confirm --json` 的
   `event_digest_matches:false` 报告它，`confirm` 按 `milestone_id` 幂等退 0、不追加。
   若要求 digest 稳定，应另开任务改证据口径，不能回写历史事件。
5. **e2e 的可执行性约束**：副本必须带 `.git`（`portability check --all` 与
   `test_scope_reverse` 的提交快照依赖它），并做两处副本内自洽修正（`plan --write`、
   skip 真仓库消费者断言）；e2e 在 `unittest discover` 下自跳过（否则 closure 的
   M1 证据会在副本里递归，单条证据命令 600s 上限必超时），只由 C-03 的显式模块路径
   运行。若后续 `.git` 布局或 `RealRepositoryTest` 改名，e2e 会带差异显式失败并提示
   适配；单次 C-03 约 4 次 closure 复跑（实测约 15 分钟），不适合放进 discover。

## 7. 提议

**`propose(continue)`**：D-01 / D-02 完成，C-01…C-04 与六个前置 C-01 全绿；
真账本 81 → 81 条，M1 事件未被改写；e2e 的四阶段在隔离副本上各有一条断言。
没有产品缺口需要 `fix-only`；§6 的五条是已登记风险与督导侧清理项，不是 T07 的
施工未完成。
