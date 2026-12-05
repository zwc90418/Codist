# DRW-0020/T03 r3 收据

`Ledger.append` 持写锁读取并校验当前段和归档段，再调用 `ledger_core` 校验生命周期和对象身份。`started` 需要同 ID 的 `requested`，`ended` 需要同 ID 的 `started`，两者都拒绝重复写入。`deferred` 只落一条退避事件，已有 `started` 或 `ended` 时拒绝。四类事件的 dispatch 对象 ID 均须匹配 `payload.dispatch_id`。拒绝用例逐字节比较段文件和 HEAD，也覆盖 HEAD 原本缺失的情况。

`ended` 缺 `outcome` 时，`E_FIELD_MISSING` 在诊断文本中，`PayloadSchemaError.error_class` 仍为 `payload_schema`，账本拒绝码仍为 `E_SEGMENT_TAMPERED`，码表闭集保持原样。

新派发验证了同 ID 的 `requested → started → ended`，runner 运行中同 ID 调用报 `conflict`；已完成的同 ID 请求只读返回 `duplicate`。

## 命令与退出码

使用 Python 3.12.9，`PYTHONPATH=src`。命令列为 `python -m unittest` 的参数，完整命令与退出码在对应日志。

| 参数 | 退出码 | 日志 |
|---|---:|---|
| 修复前复现（6 项，含子用例） | 1（9 处断言失败） | `run/07-r3-red.out` |
| `tests.test_worker_contract.Events`、`tests.test_worker_contract.Budget` | 0（21 项） | `run/07-r3-events-budget.out` |
| AC-171/c1…c5（`tests.test_worker_contract.Budget.test_c1` 至 `test_c5`），逐条执行 | 0、0、0、0、0 | `run/07-r3-ac-171-c1.out` 至 `run/07-r3-ac-171-c5.out` |
| `Stage`、`Types`、`PromptDocs`、`tests.test_dispatch_events`、`tests.test_skills_inventory`、`tests.test_m6_review` | 0（190 项） | `run/07-r3-regression.out` |

## 单轮时间

预算上限来源为 `worker_runtime` 只读映射（模块常量、非墙钟）。`requirements`、`arch`、`management`、`code` 各 120 秒。无 `worker_type` 的旧规格沿用 `timeout_s`，命令 runner 取 `timeout_s` 与预算上限的较小值。

下表均为 2026-11-20 UTC。测试从临时账本的真实封套读取注入时点，以 `started.at → ended.at` 得到实际耗时。每轮从该类型上限独立起算，超时耗尽该轮，重试与变更额度分别记账。c2 的 runner 规格请求 300 秒，实际 150 秒仍按 120 秒轮限判为超时。

| 用例 | started.at | ended.at | 实际分钟 | 剩余分钟 |
|---|---|---|---:|---:|
| c4 排队 5 分钟、探针 20 分钟 | 01:25:00Z | 01:26:30Z | 1.50 | 0.50 |
| c2 超时 | 01:25:00Z | 01:27:30Z | 2.50 | 0 |
| c3 第 1 轮 | 02:01:00Z | 02:02:30Z | 1.50 | 0.50 |
| c3 第 2 轮 | 02:07:00Z | 02:09:30Z | 2.50 | 0 |
| c3 第 3 轮 | 02:19:00Z | 02:20:45Z | 1.75 | 0.25 |

c5 只读回放 `D-legacy-pair`。两条事件分别为 `2026-11-14T03:00:00Z` 的 `requested` 和 `2026-11-14T03:04:00Z` 的 `ended`。回放保留旧口径的 4 分钟与 `returned`，新增事件 0 条，原始账本字节完全相同，HEAD 仍缺失。`PRD-0001` rev32 注册后的记录按三事件契约回放，缺 `started` 即拒。

## SHA-256

| 文件 | T03 开工基线及来源 | T03 r3 验证版本 |
|---|---|---|
| `ledger_core.py` | `7d78036255e4f40ca0802b68ac29cbe35a8f1e34c98bf6d62c73545b9e695650`（`git show HEAD:`，`f64c9d1`） | `0dfb3eb18c8dbebaed9b04260e32b9803f9cc1c2fff07cb90eebcf2efba242c8` |
| `ledger_shapes.py` | `defa63f5353a85dec02471c2f061ea11452842a696ce7d3b9449a6b533fb9e6f`（同一 `HEAD`，与 T01 收据一致） | `9620b2743761d05ecec2eb73ae2bc8a16879149b0b7f1c14db810cee405db374` |
| `dispatch.py` | `47bb81b58dd8be9078cab6108909c3f66ab71051d97b5d9486348237cb49bbe7`（`../T02/receipt.md` 记录的修改后值） | `ef783711dcf944c7c5fd42049cc1f11864dff42ba527a2ac3a38f8b2133eab91` |

`dispatch.py` 的基线采用 T02 收据已有摘要。T02 r3 小节未另记修改后摘要，无法独立核对 r3 交接时的文件字节。

| 其他文件 | T03 r3 验证版本 |
|---|---|
| `ledger_store.py` | `9454a1a047efd0f962fc5f0f8e31c6a874f06291addd79f8abd32fdc5b92af87` |
| `worker_runtime.py` | `b5a48b67088588698af572fccc4d98ad708f6b626a7296e495cdef5872834e60` |
| `test_worker_contract.py` | `e3a3556b2f74f1d6932cc0b49758d1c978eac1fd0b9724ec63b9133412fef560` |
| `test_dispatch_events.py` | `fcb6634eac25cd1f1eb3c3bcd1b6e6234e955893aef22b914b9005ff3b9a864b` |

重试总额度、变更额度和真实探针全失败路径沿用原图纸分工。本轮验证覆盖单轮预算及其独立性。

STATUS: done
