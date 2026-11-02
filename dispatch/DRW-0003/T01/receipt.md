# 收据：DRW-0003 / T01 —— milestone.closed 事件、能力表与 payload 契约

- 合同：`drawings/DRW-0003.md` 机器块 `tasks[0]`（rev3，seq 74，只读）
- 任务书：`dispatch/DRW-0003/T01/prompt.md`
- 施工日期：2026-11-02
- 结论：按合同完成；未提交 Git；未改合同与未授权的产品文件。

## 1. 改动文件

| # | 文件 | 性质 | 改了什么 |
|---|---|---|---|
| 1 | `src/codist/ledger_core.py` | 合同 D-01 | `EVENT_TYPES` 增 `milestone.closed`（闭集规模仍只由该常量派生）；`_CAPABILITIES` 增 `"milestone.closed": frozenset({"validator"})`；`validate_payload` 增分支与 `_validate_milestone_payload`：payload 必须恰好 `{milestone_id, evidence_digest}` 两键，`milestone_id` 匹配 `M[0-9]+`，`evidence_digest` 走既有 `_is_hex64`；错误一律既有 `LedgerError`，不新增错误码。封套 11 字段、`MAX_PAYLOAD_BYTES`、`envelope_report` 语义未动 |
| 2 | `tests/test_ledger_core_closure.py` | 合同 D-02（新建） | 五条断言：类型在闭集、仅 validator 可写且合法事件过链校验、worker 被拒并留 `capability.denied`、payload 缺键/多键各拒一次、闭集规模只从 `len(EVENT_TYPES)` 派生并与封套报告 `type_count` 一致 |
| 3 | `tests/test_capability_table.py` | 督导授权附带动手 | docstring 去掉写死的「31 个」；`assertEqual(len(EVENT_TYPES), 31)` 改为从 `len(covered)` / `len(EVENT_TYPES)` 派生，不再钉数字 |
| 4 | `tests/test_ledger_schema.py` | 督导授权附带动手 | `report` 期望的 `type_count: 31` 改为 `len(EVENT_TYPES)`；两处输出字符串 `封套 11 字段 / 31 类 / …` 改为 f-string 拼 `len(EVENT_TYPES)`；docstring 去掉写死的「31 类」 |

未动：`drawings/**`、`prd/**`、`ledger/**`、`docs/closure/**`、`AGENTS.md`。未新增事件类型（只加 `milestone.closed`）、未新增错误码。

## 2. 证据

执行环境：`{python}` = `py -3.12`（3.12.9），`cwd` = 仓库根，`$env:PYTHONPATH="<仓库根>/src"`。

| 命令 | 退出码 | 关键输出 |
|---|---|---|
| `{python} -m unittest tests.test_ledger_core_closure` | 0 | `Ran 5 tests in 0.050s` / `OK` |
| `{python} -m unittest tests.test_capability_table tests.test_ledger_schema` | 0 | `Ran 18 tests in 0.067s` / `OK` |
| `{python} -m unittest discover -s tests -t .` | 0 | `Ran 867 tests in 70.610s` / `OK` |
| `{python} -m codist.ledger verify --full` | 0 | 成功路径不打印输出（stdout/stderr 均空）；链校验通过 |

C-01 / C-02 与图纸 `steps` 一一对应，均退出 0。

## 3. 全量测试条数

全量 **867 条 OK / 0 skip**。新增文件 5 条用例全部计入；原 862 条无回归（867 − 5 = 862）。

## 4. 附带动手的理由

加第 32 类事件会让两处写死的 `31` 变红。这两处属主是已收口的 DRW-0001/T01、本任务未声明它们，按督导授权作「附带动手」：

- `tests/test_capability_table.py`：闭集规模断言改为与能力表覆盖数比较，规模仍只从 `EVENT_TYPES` 派生；
- `tests/test_ledger_schema.py`：`type_count` 期望与两处 CLI 输出改为从 `len(EVENT_TYPES)` 派生。

两处都**没有**把 `31` 直接替换成 `32`，产品语义不变。

**但断言口径有损失（codex 评审 P2-1 指出，已补）**：原先 `test_capability_table` 的
`assertEqual(len(EVENT_TYPES), 31)` 是规模 ratchet；改成 `len(covered)` 后，它与前一条
`covered == set(EVENT_TYPES)` 是同义反复，删类型或悄悄加类型都抓不到。补法是
`tests/test_ledger_core_closure.py` 新增第 6 条：`set(EVENT_TYPES) - {"milestone.closed"}` 必须
**等于** 31 类历史集合基线 `LEGACY_EVENT_TYPES`。这不是把 32 写死：加第 33 类时必须同时改历史基线。

## 5. 备注

- `milestone.closed` 的 payload 校验走既有 `LedgerError`（默认 `E_SEGMENT_TAMPERED`，与 `prd.registered` / `drawing.validated` 同路径）；越权写入走既有 `CapabilityError`（`E_CAPABILITY`）并由 `ledger_store` 留 `capability.denied`，本任务未改 `ledger_store`。
- 收据文件自身是 `dispatch/DRW-0003/T01/receipt.md`；本任务未在 `ledger/` 写任何事件。

propose(continue)
