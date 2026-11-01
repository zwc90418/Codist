# T09 复核：账本封套与缓存等价（督导，2026-11-01）

> 对象：`dispatch/DRW-0002/T09`。施工者：DSH 子代理 `990f24f9`。
> 结论：**能收**。C-01…C-05 全 0；全量 **829 tests OK / 0 skip**；两轮 codex 只读评审（第二轮原话「能收」）。
> 评审配置：`稳定` / `gpt-6-astra` / `high` / `--sandbox read-only`；日志在仓库外 `F:\codist-review\t09-review{,2}.log`。

## 1. 两轮

| 轮 | 结论 | 发现 | 处置 |
|---|---|---|---|
| 一评（`d1e0881..b256416`） | 不能收 | **P1**：payload 含 `1e400`（解析成 inf）或孤立代理 `\ud800` 时，`envelope_hash` 抛 `ValueError`/`UnicodeEncodeError`，CLI 退 1 + traceback，违反“退 2 + 首行 `{code}: {detail}`”；P2：收据对断言的描述与测试不符 | 修轮 R1（`ae50d54`） |
| 二评（`b256416..4540650`） | **能收** | 未发现阻断；21 组子进程 CLI 检查：六种坏输入 × 三个模式、4096 通过 / 4097 拒 | 收口 |

修法：`envelope_report` 在 hash 复算与 payload 度量两处只把 `(TypeError, ValueError)`（含 `UnicodeEncodeError`）转成 `EnvelopeError(E_LEDGER_SCHEMA)`，不用 `except Exception`；`--full` 的 `E_SEGMENT_TAMPERED` 未变。

## 2. 督导自验

| 检查 | 结果 |
|---|---|
| C-01 `tests.test_ledger_schema` | 0，12 tests |
| C-02 `verify --schema` | 0，`封套 11 字段 / 31 类 / 63 事件` |
| C-03 `verify --payload-limit` | 0，另打印 `payload 上限 4096 字节` |
| C-04 `tests.test_ledger_head` | 0，3 tests |
| C-05 `verify --full` | 0，无输出（语义未变） |
| 全量 `discover` | **829 OK / 0 skip** |
| 其余门禁 | 两图 `drawing check`、`--require-checks`、`plan --check`、`milestones`、`sources --prd`、`prd`、`doctor`、`portability`（清理 0 / 冻结 69）全 0 |

## 3. 事实与边界

- `envelope_report(events)` 是单参数纯函数：不碰文件系统、不读 HEAD、不依赖 cwd；11 字段 / 31 类 / 同源 hash 复算 / payload ≤4096 字节（规范化 JSON 的 UTF-8）。
- 缓存等价：`tests/test_ledger_head.py` 在临时副本里**真删** HEAD（判读面与全量逐字相同、事件数不变、无 `system.recovered`）与**真改坏** HEAD（`last_seq`/`last_hash` 不符）。
- 两个封套码只在 `drawing_codes.OTHER_CODES`（owner T09），不在 T01 的 `ledger_codes.LEDGER_CODES`（被“恰好 5 码”锁死）；`EnvelopeError` 因此是独立异常、由 CLI 单独接住。统一错误层级要 T01 扩闭集，属跨任务。
- `--schema` 仍读 `HEAD.segment`（T01 的段名安全检查）；`HEAD.segment` 指向账本外会先报 `E_HEAD_MISMATCH`，不是 `E_LEDGER_SCHEMA`。这是已知边界，不是本轮缺陷。
- CLI 为保持缺账本时与 `--full` 同报 `E_LEDGER_MISSING`，调了 `Ledger._require_current()`（私有口）；要加公开口得改 `ledger_store`（T01），本任务禁改。

## 4. 债务

- **G-52**：`dispatch/**` 的收据（如 `dispatch/DRW-0002/T09/receipt.md`）没有声明属主，`scope_drift` 对“新增后修改”的收据报 `E_OWNER_UNKNOWN`；图纸也没给 T09 声明收据路径。属声明缺口，owner=supervisor，rev16 处理。
- 派工记录里“前置 814 OK”是快照；实际 `d1e0881` 有 10 条红（PRD rev12 漂移），督导在 `accc802` 一并修平，T09 未碰这些。

## 5. 收口判定

D-01…D-04 全部落地，C 表全绿，P1 在 T09 内修完并复评通过。**T09 可收**。
