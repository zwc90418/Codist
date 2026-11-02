# DRW-0003 声明闭集判定收据（T06 / D-02）

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[5]`（T06，只读）。
> 结论：**没有新增声明键；`DECLARATION_KEYS` 仍是 21 键闭集。** 收口链路用到的事件
> payload、幂等键、确定性输入、落盘投影与新建文件，全部落在既有键
> `authority_of` / `idempotency` / `determinism` / `writes` / `created` 上。
> T06 自身只读：它的声明增量只有 `authority_of`（消费者归属）与 `created`（两个新文件）。

## 1. 判定：21 键一个没加

| 检查 | 结果 |
|---|---|
| `src/codist/declarations.py` | `git status` 无改动；`DECLARATION_KEYS` 仍是 **21** 个键 |
| T06 机器块 `declarations` | 只有 `authority_of` / `created`，两个都已在闭集里 |
| 新增键三件套 | 未调用 `validate_new_key`，没有 `since_schema > 2` 的版本升位 |
| schema | `LATEST_SCHEMA` 仍为 2；没有 `@3` 图 |

21 键（顺序即 `declarations.py` 文档顺序）：`authority_of`、`checklist`、`concurrency`、
`config`、`contracts`、`created`、`decision_refs`、`decisions`、`determinism`、
`error_taxonomy`、`generated`、`idempotency`、`import_only`、`materialized`、`modified`、
`new_types`、`owners`、`retire`、`states`、`time`、`writes`。

## 2. 收口用到的字段逐条落位

| # | 收口事实 / 字段 | 权威位置 | 既有声明键 | 判定 |
|---|---|---|---|---|
| 1 | `milestone.closed` 事件类型与 payload 恰好两键：`milestone_id`、`evidence_digest` | T01 `ledger_core#EVENT_TYPES` / `ledger_core#validate_payload` | `authority_of` | 字段形状由 `ledger_core` 判；T06 消费者只取 `payload.milestone_id`，没有新字段 |
| 2 | 收口唯一性：`(milestone_id, evidence_digest)` | T01 / T02 的 `idempotency` | `idempotency` | 同一 digest 重复 `confirm` 幂等；T06 对重复事件按 `milestone_id` 集合去重 |
| 3 | `confirm` 的事务边界：判据锁外、`append` 锁内 | T02 `closure#confirm` | `idempotency.transaction` | 未新增锁或新事务；T06 只读，不取写锁 |
| 4 | `evidence_digest`、`sort_keys`、注入时钟 | T02 `closure_model#evidence_digest` | `determinism` | `sort_keys:true`、`clock:injected`、`input_hash:evidence_digest`；T06 不引入时钟/随机 |
| 5 | `docs/closure/M1.json` 的改写 | T02 | `writes` | 投影文件是派生物，已在基线内，不是新写面 |
| 6 | 新建 `tests/test_closed_milestones.py`、`dispatch/DRW-0003/declarations.md` | T06 | `created` | 两条 `created` 已在 T06 机器块里逐条声明 |
| 7 | 已收口集合的唯一消费者口径 | T06 `prd_revision#closed_milestones` | `authority_of` | 只读 `Ledger.verified_events()` 的 `milestone.closed` |
| 8 | `declarations` 21 键闭集的判定 | T06 `declarations#check` | `authority_of` | 闭集仍归 `declarations.check`，T06 没有复制一份键表 |
| 9 | T06 没有新增写路径 | `prd_revision.py` 新增函数只调用 `verified_events()` | `writes`（不新增条目） | 不 append 账本、不写投影、不写 plan、不改 `docs/closure/M1.json` |
| 10 | 重复读取与事件顺序无关 | T06 `closed_milestones()` 返回 `set[str]` | `determinism`（沿用既有语义） | 无时钟、无随机、无跨事件顺序依赖；两次读取恒等 |

T06 **不重复声明** `writes` / `idempotency` / `determinism`：它没有新增写路径、没有新增
幂等键、没有新增确定性输入。这三类字段的归属仍由 T01 / T02 的既有条目覆盖，T06 只是
消费它们产生的事件事实。

## 3. 事件是权威，`docs/closure/M1.json` 只是投影

- 账本事件：`seq=75`、`type="milestone.closed"`、`actor={"role":"validator","id":"codist.closure"}`、
  `payload={"milestone_id":"M1","evidence_digest":"ea5c7ec5…0df1"}`。
- 投影文件：`docs/closure/M1.json` 自述 `not_an_event:false`、
  `note:"事件级收口：事件是权威，本文件是投影。"`、`ledger_seq:75`；
  其 `evidence_digest` 与事件同值。
- 代码路径：`closed_milestones()` → `_closed_milestones()` → `Ledger.verified_events()`。
  `src/codist/prd_revision.py` 没有读 `docs/closure/M1.json`（全文只在新增 docstring
  里提到投影，没有任何文件读取）；`check_milestone()` 也仍只经 `_closed_milestones()`
  读事件。
- 反例已钉进测试：临时账本只有一条 `note.recorded`、却放了一份写着
  `{"milestone":"M1","status":"closed"}` 的 `docs/closure/M1.json`，`closed_milestones()`
  仍返回空集；账本缺失或验证不通过同样返回空集（“没有事件”不是“已收口”）。
- 真仓库的 `codist.prd_revision scan --root .` 退出 0：`DRW-0003` 的里程碑是 M2，
  它的前置 M1 由账本事件而非投影文件放行。

## 4. 复跑

| 命令 | 退出码 | 结果 |
|---|---|---|
| `py -3.12 -m unittest tests.test_closed_milestones` | **0** | `Ran 4 tests ... OK` |
| `py -3.12 -m unittest tests.test_declaration_model tests.test_ledger_schema` | **0** | `Ran 20 tests ... OK` |
| `py -3.12 -m codist.prd_revision scan --root .` | **0** | `pass` |
| `py -3.12 -c "from codist.declarations import DECLARATION_KEYS; print(len(DECLARATION_KEYS))"` | **0** | `21` |
| `py -3.12 -m unittest discover -s tests -t .` | **0** | `Ran 919 tests ... OK` |
