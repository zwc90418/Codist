# DRW-0049 / T01 第五轮回执

**结论：第 1–6 条按裁定修复，第 7 条关掉里程碑收口后的旧额度；四组指定验证全部通过。** 未发起新复审，不改变 `astra-r2.md` 的历史结论。

| 条目 | 裁定落实与回归证据 |
| --- | --- |
| 1 · 单次特批 | 追加在同一账本锁内拒绝已分配的 `single_grant=true`，不落事件。回放跨文件按最小 `seq` 绑定唯一一笔，不按 `at` 排序，也不因最早一笔不可用而放给后来一笔。夹具验证 A、B 各申请 `400→800`，B 追加被拒；手工造入 B 且给它更早的 `at`，仍只有 A 得到额度。 |
| 2 · 实测基数 | `check_repository` 的源码 `splitlines()` 实测传给 `pick_allocation`。回放用 `min(from, measured)` 算额度，另拒 `from > measured`。`700→900`、实测 450、批准行限 400 时无效，上限 650；`451→500` 即使没超算术上限也因 `from > measured` 无效。这里使用检查时的实测，不声称留存了分配时的源码快照。 |
| 3 · 授权在前 | 锁内用实际将写入封套的同一时间戳比较 `grant.at <= allocation.at`，按带偏移量的时刻比较。倒签追加被拒且事件流水不变；同一时刻用 `Z` 和 `+08:00` 表达仍可通过。到期、撤销仍由回放判断。 |
| 4 · 批准行限 | `limit` 对历史形状是可选正整数，对新追加必填。回放优先使用事件记录的行限；`limit=400` 的 `400→601` 在运行行限 401 下仍被拒。只有缺 `limit` 的旧记录回落到调用方行限，详见下节。 |
| 5 · 锚点与收紧 | 锚点 400、实测 550 时，跳过不覆盖锚点的 `500→650`，旧 `400→600` 生效。再写合法的 `400→540` 后，门禁判红，不回退到 600。 |
| 6 · 公开判据 | `allocation_valid(..., limit=..., measured=...)` 与生产选择器共用额度上限校验。常设授权的边界 600/601、特批的边界 800/801，两条路径的结果一致；`400→801` 为假。 |
| 7 · 收口失效 | 分配仍可继承授权的 `milestone`。按回放时刻，只要对应 `milestone.closed` 可见，继承和显式指定的额度都失效；其他里程碑的收口、未来才可见的收口不影响当前额度。 |

## 第 7 条没关掉的部分

M10A 尚未收口时，M10B 的工作可能消耗 M10A 对同一文件的额度。账本没有能证明某次文件增长属于 M10B 的消费事实。未收口期间的跨段借用是账务问题，不是当前门禁可判的事实；本轮没有封堵，也不推断消费归属。

## 历史行限兼容

逐文件当前最新的 4 条历史记录（`seq` 1414–1417）均未记录 `limit`，继续用调用方注入的行限；新追加不走这条兼容路径。只读核验实际流水共保留 11 条缺 `limit` 的分配事件：除最新 4 条外另有 7 条更早的旧记录。历史回放若选到这些早期记录，同样按缺字段回落；没有改写或回填账本。

## 指定证据

| 命令 | 结果 |
| --- | --- |
| `py -X utf8 -m unittest tests.test_m10_ratchet_engine` | 24 项通过，退出码 0 |
| `py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure` | 44 项通过，退出码 0；45 类断言不变 |
| `py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor` | 54 项通过，退出码 0 |
| `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | `findings: []`，退出码 0；仅保留基线已有的 `W_ARCH_PLANNED_MATERIALIZED` 和 `W_ARCH_BUDGET_UNCALIBRATED` |

系统 `py` 启动器未识别已安装的解释器；仅在验证会话中将 `py` 转发到 Python 3.12.9，`PYTHONPATH` 指向工作区 `src`。按 `splitlines()` 实测并以字节换行数复核：`arch_headroom` 194/400，`ledger_core` 1022/1040，`ledger_shapes` 553/580，`ledger_store` 501/520，`arch_ratchet` 328/400。

`tests/test_m10_grant.py` 前后 SHA-256 一致：`6c33d4cb57c8b814adbccc82ca0d19ce092e53e277bb5e9011287f04e733725f`。未写生产账本、未改 `arch/`、未运行 `scripts/review.py`、未启用宿主 Goal。本会话的 Git 元数据目录只读，未暂存或提交。
