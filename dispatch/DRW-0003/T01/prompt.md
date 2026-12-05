# 任务书：DRW-0003 / T01 —— milestone.closed 事件、能力表与 payload 契约

> 你是施工 worker。只做本任务，不改合同，不提交 Git。仓库根由工作目录给出。
> 合同原文：`drawings/DRW-0003.md` 机器块里的 `tasks[0]`（T01）。本合同已注册（rev3，seq 74），**只读，不许改**。

## 必须读

1. `drawings/DRW-0003.md` 的 T01（deliverables / expected / must_not / steps）。
2. `src/codist/ledger_core.py`（`EVENT_TYPES`、`_CAPABILITIES`、`validate_payload`、`envelope_report`）。
3. `tests/test_capability_table.py`、`tests/test_ledger_schema.py`（既有的闭集规模断言）。
4. `AGENTS.md` 的「四条硬规矩」与「代码」。

## 要交付的两件

**D-01 `src/codist/ledger_core.py`**
- `EVENT_TYPES` 增 `"milestone.closed"`；事件闭集规模仍只从这一个常量派生，不在别处抄数字。
- `_CAPABILITIES` 增 `"milestone.closed": frozenset({"validator"})`；能力表与闭集的导入期一致性检查必须仍然成立。
- `validate_payload` 增分支：`milestone.closed` 的 payload 必须是**恰好** `{milestone_id, evidence_digest}` 两个键，多一个少一个都拒；`milestone_id` 非空字符串且形如 `M<数字>`；`evidence_digest` 是 64 位十六进制。错误走既有 `LedgerError`（不新增错误码）。
- 封套 11 字段、`MAX_PAYLOAD_BYTES` 与 `envelope_report` 的语义不变。

**D-02 `tests/test_ledger_core_closure.py`**
五条断言，分开写清楚：
1. `"milestone.closed" in EVENT_TYPES`；
2. `allowed_roles("milestone.closed") == frozenset({"validator"})`，validator 真能 append 一条合法事件；
3. worker 角色 append 被拒（`CapabilityError`），且账本里留一条 `capability.denied`；
4. payload 缺 `evidence_digest`、或多一个键，各被拒一次；
5. 闭集规模与常量一致：用 `len(EVENT_TYPES)` 断言，**不要在测试里写死 32**；再断言 `test_ledger_schema` 的封套报告 `type_count == len(EVENT_TYPES)`。

## 附带动手（督导已授权，必须记入收据）

加第 32 类事件会让两处写死的 31 变红：
- `tests/test_capability_table.py`：docstring 与 `assertEqual(len(EVENT_TYPES), 31)`；
- `tests/test_ledger_schema.py`：`report` 期望里的 `type_count: 31` 与两处输出字符串 `封套 11 字段 / 31 类 / …`。

改法：一律改成从 `len(EVENT_TYPES)` 派生（或用 f-string 拼），**不要**把 31 直接换成 32 了事。
这两个文件属于已收口的 DRW-0001/T01，本任务未声明它们；这是督导授权的附带动手，不改产品语义。

## 证据（必须自己跑，exit 0）

```powershell
cd <仓库根>; $env:PYTHONPATH="<仓库根>/src"
py -3.12 -m unittest tests.test_ledger_core_closure
py -3.12 -m unittest tests.test_capability_table tests.test_ledger_schema
py -3.12 -m unittest discover -s tests -t .
py -3.12 -m codist.ledger verify --full
```

## 收据（写到 `dispatch/DRW-0003/T01/receipt.md`）

必须包含：
- 改了哪些文件（逐个列，含附带动手）；
- 命令 → 退出码 → 关键输出一行的表；
- 全量测试的条数；
- 附带动手的理由；
- 一句 `propose(continue)`（若一切按合同完成）或 `propose(repair|fix-only)` + 理由（若有缺口）。

## 禁止

- 不改 `drawings/**`、`prd/**`、`ledger/**`、`docs/closure/**`、`AGENTS.md`。
- 不新增事件类型（只加 `milestone.closed`）、不新增错误码。
- 不提交 Git、不 reset/checkout/clean、不删别人的未跟踪文件。
- 文件 UTF-8 无 BOM；命令一律 `{python}` 形式，不写机器绝对路径。
