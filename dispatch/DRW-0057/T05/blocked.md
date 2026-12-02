STATUS: blocked

# DRW-0057 rev2 / T05

当前只完成写集内可独立修复的部分，不能报验收。独立评审按仓库指定模型 `gpt-6.2-astra` 尝试启动，退出 1（应用服务初始化权限拒绝），无评审产物；因此不写 `report.md`。

## 四条对照

| 条目 | 实现、契约与变异证据 |
| --- | --- |
| 容差搬家（D-17/D-20） | 保留 `src/codist/ledger_store.py:224` 的 5 秒守卫，未改 T01 时钟夹具。真实 `dispatch activate --at` 走写集外的 `src/codist/activation.py:63`，依赖这条守卫。进程内仅移除未来比较后，grant 20 条、close-basis 7 条全绿，但 `test_future_at_rejected_with_field_out_of_range` 实测从拒绝变成成功（退出 0 而非 2）。不能用删守卫换绿；需要先授权把校验接入实际写入口。 |
| 文件名（D-18） | `src/codist/ledger_store.py:26` 从现有段名生成函数取 `CURRENT_SEGMENT`；`src/codist/drawing_rituals.py:143` 与账本段读写走该常量，不新增文件名字面量。回填字面量的进程内变异被 `test_no_raw_ledger_literal_in_drawing_rituals` 杀死。仓库门的未登记引用从 44 降到 43，余项分布在写集外 11 个文件。 |
| 新码（D-19） | `tests/test_gate_decoupling.py:128` 按 M10 测试隔离分组登记，基线常量和历史码集合不变。`LegacyAndPlanned.test_c4` 证实 `E_TEST_ISOLATION` 目前只由隔离工具产出，未进入 `KNOWN_REJECT_CODES`；原本的 52 对 51 实为 `E_CONFIG`，离线只扣该码即可同时恢复两份冻结摘要。两项码表处理都未擅改。 |
| 回归钉（D-21） | `tests/test_m10_repair.py:31` 查 AST；`tests/test_m10_repair.py:38` 在临时账本要求显式时间路径不调用 `utc_now` / `utc_now_ms` 且事件可验读，目前按预期打红旧守卫；`tests/test_m10_repair.py:49` 验真实派工入口拒绝越界、返回 `E_FIELD_OUT_OF_RANGE`、文案含 `future tolerance`，且段和 HEAD 逐字节不变。字面量与未来反例当前通过。 |

## 命令与退出码

`$python` 为本机 Python 3.12.9，执行时将 `src` 放入 `PYTHONPATH`，并禁写字节码。

| 操作 | 命令 | 退出码 / 结果 |
| --- | --- | --- |
| C-18 | `& $python -X utf8 -m unittest tests.test_m10_rituals` | 0，11 条通过 |
| C-19 | `& $python -X utf8 -m unittest tests.test_m10_repair tests.test_gate_decoupling` | 1，11 条中 2 失败；墙钟和码表各 1 |
| 冻结回归 | `& $python -X utf8 -m unittest tests.test_m10_grant tests.test_m10_close_basis tests.test_plan_segments` | 1，38 条，29 failures / 1 error（含子用例） |
| 图纸 | `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | 112；换 `& $python` 原参数执行为 0（pass） |
| 架构 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 112；换 `& $python` 原参数执行为 0（仅告警） |

| 文件 | 实测修改前 | 修改后 | 净变化 |
| --- | ---: | ---: | ---: |
| `src/codist/ledger_store.py` | 408 | 408 | 0 |
| `src/codist/drawing_rituals.py` | 228 | 228 | 0 |

未跑全量，未改冻结测试、图纸、ARCH、docs、reviews 或真实账本；未注册、未写 Git。继续需要先获准修改实际时间写入口，以及处理码表归属、增量和写集外的段名引用；也需要可用的只读评审通道。
