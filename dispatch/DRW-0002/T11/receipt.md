# DRW-0002 / T11 收据：把写权移交改成注册产物里的数据

> 任务：T11「把写权移交改成注册产物里的数据」（rev17，kind=fix，`drawing_hash = 8a52883a…`，账本 seq 70）
> 执行者：督导（本轮无 worker 派工；M3 的派工链还没建，按 M1 的收口做法由督导做并留收据）
> 结论：**完成**。C-01 / C-02 / C-03 三条证据全绿；`HANDOVER` 常量已删除，属主派生只读注册产物。
> 与 rev16 的关系：rev16 的 T11 想把 `ledger_core` 一条条交出去，撞上自锁（改表要 `ownership` 的写权，而写权又只能由表给出）。
> 那次代码改动**已回滚**；rev17 把 T11 重定义为“把移交本身变成数据”，本收据对应 rev17 的 T11。
> 注册顺序说明：rev17 的注册本身要读 `handover` 键，所以代码先落地、再注册图纸（rev17 正文记明这是 bootstrap 例外）。

## 一、改了什么

| # | 路径 | 改动 |
|---|---|---|
| 1 | `src/codist/ownership.py` | 删掉 `HANDOVER` 常量（模块 → 承接图/任务的硬编码表）；新增 `Handover` / `handover_entries` / `handover_map` / `handover_issues`；属主派生规则①改读注册产物里的 `handover[]`；注册期的跨图重复声明检查也改读这份数据；`HANDOVER` 只剩只读的“自持视图”（承接图=声明图）给旧收据核对 |
| 2 | `src/codist/drawing_schema.py` | 顶层白名单加 `handover`（数组）：结构层只管白名单与类型，语义（模块必须本图声明、承接任务必须存在、同一条不许写两遍）在 `ownership.handover_issues` |
| 3 | `tests/test_owner_handover_data.py` | 新增 7 条收据：未注册不动派生、注册后改指、候选图算已注册、后写覆盖先写、形状四码、源码里没有可改的移交表、自持视图只读 |
| 4 | `tests/test_drawing_schema.py` | 新增 4 条结构收据：`handover` 是已知键、必须是数组、未知键仍拒、语义规则留在 ownership |
| 5 | `tests/test_ownership.py` | 把「移交表赢过两图声明」改成显式给一条 `handover` 记录（原来靠常量） |
| 6 | `tests/test_milestones_propose_prd.py` | 断言不再写死 `rev13` / `72 条需求`，改成从当版 PRD 读（PRD 每版都会涨，写死就是每次升版必红） |

## 二、三条证据

| 证据 | 命令 | 结果 |
|---|---|---|
| C-01 | `{python} -m unittest tests.test_owner_handover_data` | 通过：7 tests OK |
| C-02 | `{python} -m unittest tests.test_ownership tests.test_owner_handover tests.test_scope_drift_owners tests.test_drawing_schema` | 通过：61 tests OK |
| C-03 | `{python} -m codist.drawing check drawings/DRW-0002.md --require-checks` | 通过：`pass`；重复校验不追加事件（账本仍是 70 条） |

## 三、断言逐条对账

| 断言（rev17 的 X） | 事实 |
|---|---|
| X-01 C-01 全绿；生效/未生效/后写覆盖各命中一次 | 命中：`test_unregistered_target_is_only_a_record`、`test_registered_target_takes_the_module`、`test_later_entry_wins_self_then_handover` |
| X-02 C-02 全绿；只有新增的 `handover` 条目改变派生 | 命中：既有断言里唯一改过的是 `test_handover_table_wins_over_two_declarations`（改成显式数据），其余派生不变 |
| X-03 rev17 full check 通过（含 `--require-checks`）；13 条移交全部解析成合法目标 | 命中：6 条自持 + 7 条交出，`handover_issues` 无 finding |

## 四、残留风险（不隐瞒）

1. **`drawing_schema` 的写权在 rev17 从 T01 临时移到 T11**：迁移任务必须改那个文件，而它原来是 T01 的。这是 REQ-74 重开语义的手工替代；机制落地后不再需要这种搬运。
2. **一处测试修改没有 OWNERS 条目**（`tests/test_milestones_propose_prd.py`）：它按模块测试派生不到（文件名不对应任何模块），登记为缺口 G-6。
3. **`HANDOVER` 只读视图仍读进程 cwd**：只为旧收据与文档服务，不参与任何判定；真正的派生走 `handover_map(blocks)`。
4. **移交生效条件是“承接图已注册”，不是“声明图已收口”**：REQ-73 要的是后者，而收口模型正是 DRW-0003 要建的东西。等它落地后，生效条件应改成“声明图已收口 + 承接图已注册”，这是 M2 内的后续收口项。
5. **T12（夹具自足化）尚未执行**：它依赖 T07，且要等 M1 的收口证据表稳定后再跑；本收据只覆盖 T11。
