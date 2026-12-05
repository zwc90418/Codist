# 任务书：DRW-0003 / T06 —— 事件消费者：读 milestone.closed，并证明声明闭集不变

> 你是施工 worker。只做 T06。合同：`drawings/DRW-0003.md` 机器块 `tasks[5]`（T06），只读。

## 必须读

1. `drawings/DRW-0003.md` 的 T06。
2. `src/codist/prd_revision.py`（已有私有 `_closed_milestones`、`CLOSED_EVENT`、`check_milestone`）。
3. `src/codist/declarations.py` 的 21 键声明闭集。
4. `docs/closure/M1.json`（T02 已经把它写成事件投影）。

## 要交付的三件

**D-01 `src/codist/prd_revision.py`**
- 新增公开 `closed_milestones(root: str | Path = ".") -> set[str]`：只读账本**验证过**的事件，取
  `milestone.closed` 的 `payload.milestone_id`；缺事件返回空集；同一 milestone_id 重复只留一个。
- 保留 `_closed_milestones` 的 `(set, error)` 形态给 `check_milestone`（它要错误文本）；`check_milestone`
  仍只读事件，**不许**改成读 `docs/closure/M1.json`。
- 不得新增声明键；`declarations` 的 21 键闭集不变。

**D-02 `dispatch/DRW-0003/declarations.md`**
判定收据：逐条说明收口用到的字段都落在既有声明键上（`idempotency` / `determinism` / `writes` / `created`），
21 键一个没加；并写清“事件是权威、`docs/closure/M1.json` 只是投影”。

**D-03 `tests/test_closed_milestones.py`**
三条：
1. 真仓库（M1 已收口）`closed_milestones(".")` 包含 `"M1"`；
2. 缺事件的临时账本返回空集，不是“未知即已收口”；
3. 同一 milestone_id 的两条事件只留一个。

## 证据

```powershell
cd <仓库根>; $env:PYTHONPATH="<仓库根>/src"
py -3.12 -m unittest tests.test_closed_milestones
py -3.12 -m unittest tests.test_declaration_model tests.test_ledger_schema
py -3.12 -m codist.prd_revision scan --root .
```

## 禁止

- 不把“没有事件”当成“已收口”；不读落盘 JSON 当权威；不新增声明键。
- **不要改 `src/codist/closure.py` / `closure_model.py` / `src/codist/drawing.py`**：前两个的行数被
  `DRW-0003` rev7 的 `ratchet_exceptions` 钉死（585/418），drawing.py 属 T04。
- 不提交 Git；UTF-8 无 BOM。

## 收据 `dispatch/DRW-0003/T06/receipt.md`

文件清单、三条证据的命令→退出码、`closed_milestones(".")` 的实际值、`propose(continue|fix-only)`。
