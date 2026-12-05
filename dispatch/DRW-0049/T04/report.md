STATUS: blocked

# DRW-0049 rev11 / T04 停工回执

**申请 repair。** AC-210/c5 的只读 `headroom` 已交付；`arch.module.provisional` 未登记，C-01 未通过，不申请受理。

- `src/codist/arch.py:74` 复用生效行限、源码范围和额度计算：逐文件输出 `file`、`lines`，超限行加 `remaining`（默认 +50% 的可申请空间，不是有效授权或已批额度）。支持文本与 JSON，不写账本或项目文件。独立复算：158 个文件、50 个超限，行数与额度零差异。
- `tests/test_m10_provisional.py:24` 四个指定方法已落盘，使用临时根和固定时钟；headroom 用例通过，其余三个被未登记事件挡住。
- 行数（实测 / 上限）：`arch.py` 169/400，`ledger_core.py` 1046/1052，`ledger_shapes.py` 578/580。后两文件未改；未写实际账本、注册制品或 Git，未运行评审。

## 阻塞与续工

1. `src/codist/ledger_store.py:202` 的通用 `Ledger.append` 只向 payload 校验传类型、payload 和 object.kind；本事件进不了有历史上下文的分支。真实回读也在写集外：`src/codist/ratchet_inputs.py:130` 的 `VerifiedLedgerReader.verified_events` 目前只做链/形状校验。临时账本探针表明，只登记闭集、角色和形状会让未知层写入且通过回读（`registration-only-probe.txt`），因此未开启该事件。
2. 请扩写集至 `src/codist/ledger_store.py` 和 `tests/test_event_payload_shapes.py`：在持锁落盘前及 `Ledger.verified_events` 回读上，使用该事件之前已注册且经哈希核验的 ARCH 快照，调用 `arch_headroom.validate_provisional_layer`，拒绝无已注册层或已有正式映射的模块。若要求独立 `VerifiedLedgerReader` 也做同一语义回放，再显式解禁 `src/codist/ratchet_inputs.py`。
3. `tests/test_event_payload_shapes.py:352` 断言 `GOOD` 与事件闭集相同；探针确认新增事件后恰缺这一条正例。另需在已授权的 `src/codist/ledger_shapes.py:573` 为该精确三段事件名保留例外，不放宽其它事件的命名判据。

## 证据

`py -X utf8` 在本会话找不到已安装解释器；以下参数原样改用已验证的 CPython 3.12.9 直接执行，`PYTHONPATH=src`，禁写字节码。文件均在本回执同目录。

| 命令参数 | 退出码 / 结果 | 原始证据 |
|---|---|---|
| `-m unittest tests.test_m10_provisional` | 1；4 个方法，1 通过，3 个事件方法报 `E_CAPABILITY`（含子用例） | `provisional.log` |
| `-m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config` | 0；45 通过 | `ratchet.log` |
| `-m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure` | 0；46 通过（闭集尚未变更） | `ledger-regression.log` |
| `-m codist.arch headroom --json` | 0；行限 400，158 文件，50 超限 | `headroom.json` |
| `-m codist.arch check arch/ARCH-0001.md --json` | 0；无 block，1 条既有预算校准警告 | `arch-check.json` |

单跑 `Provisional.test_headroom_matches_splitlines`：退出 0（`headroom-test.log`）。
