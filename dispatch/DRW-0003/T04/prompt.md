# 任务书：DRW-0003 / T04 —— 冻结门：已收口里程碑的图不再接受新 revision

> 你是施工 worker。只做 T04。合同：`drawings/DRW-0003.md` 机器块 `tasks[3]`（T04），只读。
> 前提：T02 已经让 M1 有了一条 `milestone.closed` 事件（payload 恰好 `{milestone_id, evidence_digest}`）。

## 必须读

1. `drawings/DRW-0003.md` 的 T04。
2. `src/codist/drawing.py` 的 `check_file` / `validate_machine`（注册入口在这里）。
3. `src/codist/ledger_core.py` 的 `milestone.closed` payload 契约。
4. `tests/drawing_support.py` 的 `minimal_drawing` / `signed_drawing` / `drawing_markdown`。
5. `tests/test_drawing_contract.py` 的注册测试写法。

## 要交付的两件

**D-01 `src/codist/drawing.py`**
加一个注册前置判定（放在 full 路径、拿到 `ledger.verified_events()` 之后、`validate_machine` 之前）：
- 若本图 `milestone` 已有 `milestone.closed` 事件：
  - 若账本里已存在**完全相同**的 `(drawing_id, revision, drawing_hash)` 的 `drawing.validated` → **放行**（重复校验幂等，
    不要让 T07 的 `drawing check drawings/DRW-0002.md` 在 M1 收口后变成红）；
  - 否则若有一条合规 `operator.override` 事件 → 放行；
  - 否则 → findings 加一条既有码 `E_MILESTONE_NOT_READY`，路径 `/milestone`，message 写明
    「该里程碑已收口（冻结），要改先 operator.override 并重新收口」。
- 合规 override：payload 是对象，`reason` 与 `capability_ref` 都是非空字符串，`scope` 是对象且
  `scope.drawing_id == block.drawing_id`；`scope.revision` 若出现必须等于 `block.revision`。
- 只对 full 生效；`--stage list` 只读，不因冻结变红。

**D-02 `tests/test_milestone_frozen.py`**
四条：收口后注册新 revision 被拒且首行/码是 `E_MILESTONE_NOT_READY`；带合规 override 放行；
override 缺 `reason` 或 `capability_ref` 被拒；未收口里程碑的图不受影响。另加一条：**已注册的同版本重复校验在收口后仍放行**。

## 证据

```powershell
cd <仓库根>; $env:PYTHONPATH="<仓库根>/src"
py -3.12 -m unittest tests.test_milestone_frozen
py -3.12 -m unittest tests.test_drawing_contract tests.test_drawing_checks
py -3.12 -m codist.drawing check drawings/DRW-0002.md --require-checks
py -3.12 -m codist.drawing check drawings/DRW-0001.md
```

## 禁止

- 不新增错误码；不改 `docs/DRAWING-CODES.md`；不改 M1 的图纸/PRD/账本。
- 不让冻结门拦住未收口里程碑的图；不让 override 变成缺字段也放行。
- 不提交 Git；UTF-8 无 BOM。

## 收据 `dispatch/DRW-0003/T04/receipt.md`

文件清单、五条证据的命令→退出码、override 的 payload 口径、`propose(continue|fix-only)`。
