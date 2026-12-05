# DRW-0003 / T06 施工收据 —— 事件消费者：读 milestone.closed

> 合同：`drawings/DRW-0003.md` 机器块 `tasks[5]`（T06，只读）。
> 任务书：`dispatch/DRW-0003/T06/prompt.md`。
> 结论：D-01 / D-02 / D-03 已交付。公开 `closed_milestones(".")` 读到 `{"M1"}`，
> 缺事件返回空集，同一 `milestone_id` 的重复事件只留一个；`check_milestone` 仍只读
> 账本、不读 `docs/closure/M1.json`。三条证据与全量 discover 均退出 0。
> **`propose(continue)`**；唯一需督导处理的是 `prd_revision.py` 的行数例外（见 §6），
> worker 无权改图。

## 1. 文件清单

| # | 文件 | 动作 | 说明 |
|---|---|---|---|
| 1 | `src/codist/prd_revision.py` | 修改（455 → **470** 行） | 新增公开 `closed_milestones()`；私有 `_closed_milestones()` 保留 `(set, error)` |
| 2 | `tests/test_closed_milestones.py` | 新建（**84** 行，4 条用例） | 真仓库 M1、缺事件空集（含“投影写着 closed 也不算”）、缺账本空集、重复去重 |
| 3 | `dispatch/DRW-0003/declarations.md` | 新建 | D-02：21 键闭集不变 + 字段逐条落位 + 事件权威 |
| 4 | 本文件 | 新建 | 收据 |

未改：`src/codist/closure.py`、`src/codist/closure_model.py`（rev7 ratchet 例外钉死
585 / 418）、`src/codist/drawing.py`（T04）、`src/codist/checklist.py`、
`src/codist/declarations.py`、`docs/closure/M1.json`、`drawings/**`、`prd/**`、
`docs/plan.milestones.json`、`ledger/**`。未提交 Git；新/改文件均为 UTF-8 无 BOM、LF。

## 2. 交付口径

### D-01 `src/codist/prd_revision.py`

```python
def closed_milestones(root: str | Path = ".") -> set[str]:
    closed, _ = _closed_milestones(root)
    return closed
```

- 数据面仍是 `Ledger(root).verified_events()`：只认通过全链校验的账本事件，不读任何
  落盘 JSON；取 `type == "milestone.closed"` 且 `payload.milestone_id` 为非空字符串的
  事件，收进 `set[str]`。同一 id 的多条事件自然只留一个（乱序夹写也一样）。
- 缺事件 / 账本缺失 / 验证不通过 → 返回空集，**不是“未知即已收口”**。公开 API 按集合
  语义吞掉错误文本；需要错误文本的调用方继续走私有面。
- 保留 `_closed_milestones(root) -> tuple[set[str], str]` 原形态：`check_milestone` 的
  `E_MILESTONE_NOT_READY` 仍能把“账本未通过验证”的原因写进 message。`check_milestone`
  没有改动，仍只读事件、不读 `docs/closure/M1.json`。
- 没有新增声明键，没有改 `declarations.py`；21 键闭集与 `LATEST_SCHEMA=2` 均不变。

### D-02 `dispatch/DRW-0003/declarations.md`

逐条把收口字段落到既有键：

| 字段 / 事实 | 既有键 |
|---|---|
| `milestone.closed` 的类型与 payload 形状（`milestone_id`、`evidence_digest`） | `authority_of`（T01 `ledger_core`） |
| 收口唯一性 `(milestone_id, evidence_digest)`、`confirm` 锁外判据/锁内 append | `idempotency`（T01 / T02） |
| `evidence_digest`、`sort_keys`、注入时钟 | `determinism`（T02） |
| `docs/closure/M1.json` 改写 | `writes`（T02） |
| 本任务新建的测试与收据 | `created`（T06 机器块） |
| `closed_milestones` 的消费者归属、`declarations#check` 的闭集判定 | `authority_of`（T06 机器块） |

T06 自身不新增 `writes` / `idempotency` / `determinism` 条目：只读、无新幂等键、
无新确定性输入。收据同时写明“事件是权威、`docs/closure/M1.json` 只是投影”，并以
“投影写 closed 但账本无事件 → 仍空集”的测试反例钉住。

### D-03 `tests/test_closed_milestones.py`（4 条）

| 用例 | 钉住的事实 |
|---|---|
| `RealRepositoryTest.test_m1_is_read_from_the_ledger` | 真仓库 `closed_milestones(ROOT)` 含 `M1`；默认 `"."` 与显式根结果一致 |
| `MissingEventTest.test_ledger_without_closed_event_is_empty` | 账本有 `note.recorded`、无 `milestone.closed`；旁边放一份写着 `"status":"closed"` 的 `docs/closure/M1.json`，结果仍是空集 |
| `MissingEventTest.test_missing_ledger_is_empty` | 连账本都没有时返回空集，不抛、不猜 |
| `DedupeTest.test_repeated_milestone_id_keeps_one_entry` | `M1 → M2 → M1` 乱序夹写，结果恰为 `{"M1","M2"}` 且长度 2 |

## 3. 证据（自行复跑）

执行环境：`py -3.12`（3.12.9），`cwd` = `<仓库根>`，`$env:PYTHONPATH="<仓库根>/src"`，
每条命令单独跑并把 `$LASTEXITCODE` 打出来核对。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---|---|
| C-01 | `py -3.12 -m unittest tests.test_closed_milestones` | **0** | `Ran 4 tests ... OK` |
| C-02 | `py -3.12 -m unittest tests.test_declaration_model tests.test_ledger_schema` | **0** | `Ran 20 tests ... OK` |
| C-03 | `py -3.12 -m codist.prd_revision scan --root .` | **0** | `pass` |
| 附 | `py -3.12 -m unittest discover -s tests -t .` | **0** | `Ran 919 tests ... OK`（0 skip / 0 failure） |

`closed_milestones(".")` 的实际值：**`{'M1'}`**（`sorted(...)` 打印为 `['M1']`）；
账本里 M1 的收口事件是 `seq=75`、`evidence_digest=ea5c7ec5c3a6324f38e1b083093ed2975ac73679a08f45e86c3e3ee9f9fc0df1`。
`declarations.DECLARATION_KEYS` 实测 **21** 键。

## 4. 与里程碑门的接缝

真仓库 `DRW-0003` 的 `milestone` 是 `M2`，其 `after` 含 `M1`。T06 之前 M1 只能由
`_closed_milestones` 从事件读到（T02 已写入 seq 75）；现在公开消费者用同一数据面，
`scan --root .` 退出 0，证明“M1 已由事件收口 → M2 门放行”，没有读投影文件。没有改
`check_milestone` 的三参签名，`drawing.CHECK_MODULES` 的挂载不变。

## 5. 只读性

`closed_milestones` 只调用 `Ledger.verified_events()`：

- 不 append、不 rotate、不写 HEAD、不取写锁；
- 不写 `docs/closure/**`、`docs/plan.milestones.json`、`prd/**`、`drawings/**`；
- 全量 discover 后 `git status --short` 中本任务只新增/修改四个文件
  （`prd_revision.py`、`tests/test_closed_milestones.py`、
  `dispatch/DRW-0003/declarations.md`、`dispatch/DRW-0003/T06/receipt.md`）；
  另外仅有一条先前就存在的未跟踪 `dispatch/DRW-0003/T07/`，本任务未触碰。
  账本与 `docs/closure/M1.json` 未动。

## 6. 规模与行数

| 文件 | 施工前 | 施工后 | 变化 |
|---|---|---|---|
| `src/codist/prd_revision.py` | 455 | **470** | +15 |
| `tests/test_closed_milestones.py` | — | 84 | 新建 |

`prd_revision.py` 在 DRW-0002 时已有“超过 `architecture.ceilings.file_lines: 400`”的旧
例外（455 行）。T06 新增公开函数与文档字符串后为 **470 行**，仍超 400；本任务按指令
没有为压行数删逻辑，也没有改图。请督导在 `DRW-0003` **rev9** 的 `ratchet_exceptions`
登记 `src/codist/prd_revision.py`、470 行、owner 与到期日。`closure.py` /
`closure_model.py` / `drawing.py` 未触碰，rev7 的 585 / 418 钉死不受影响。

## 7. 残留风险

- **R1（需督导登记，非代码未完成）**：`prd_revision.py` 470 行越过 400 的
  `file_lines` 天花板，见 §6。worker 无权改 `drawings/**`。
- **R2（语义取舍）**：公开 `closed_milestones()` 按“未收口”语义把账本验证失败折叠成
  空集，调用方无法区分“没有事件”和“账本坏了”。这是任务书要求的消费者口径；
  需要错误文本的 `check_milestone` 继续用私有 `_closed_milestones()`，两条路径共用同一
  读取实现，不会分叉。
- **R3**：`docs/closure/M1.json` 里的旧 `exceptions` 仍保留
  `milestone-closed-pending`（due `M2/DRW-0003`）等历史字段；T02 已把文件转成投影，
  但按 `must_not` 本任务不动该文件，若督导要清理历史例外应在其他任务里做。
- **R4**：测试 1 用 `closed_milestones(".")` 与 `ROOT` 对照，依赖证据命令在仓库根执行
  （任务书即如此要求）；若从其他 cwd 跑单测，`"."` 会指向别的目录而失败，这是默认
  参数的字面语义，不是实现缺陷。

## 8. 提议

**`propose(continue)`**：D-01 / D-02 / D-03 完成，C-01…C-03 与全量 discover 全绿；
M1 由事件被消费者读到，声明闭集仍 21 键，未改任何禁止文件。唯一未闭环项是 §6 的
**行数例外**，属督导改图权限，不是 T06 的代码缺口。
