# 评审：DRW-0003 / T01

> 对象：`milestone.closed` 事件、能力表与 payload 契约（`drawings/DRW-0003.md` T01，rev3）。
> 施工：DSH 子代理 `8ce6e661`。评审：codex `gpt-6-astra` / high，`--sandbox read-only`，只读。
> 评审原文：`dispatch/DRW-0003/T01/review-prompt.md` 的 codex 答复（本文件摘要）。

## 1. 结论

**能收。** codex 未发现 P0/P1，报 2 条 P2；两条都已处置。

## 2. codex 的 2 条 P2 与处置

| # | P2 | 处置 |
|---|---|---|
| 1 | 原 `len(EVENT_TYPES) == 31` 的规模 ratchet 被换成同义反复，删类型/悄悄加类型都抓不到 | 已补：`tests/test_ledger_core_closure.py` 新增第 6 条，`set(EVENT_TYPES) - {"milestone.closed"}` 必须等于 31 类历史集合基线 `LEGACY_EVENT_TYPES`；不是把 32 写死 |
| 2 | 收据写“断言口径不变”不准确 | 已改：收据 §4 明写失去的检测能力与补法 |

## 3. 督导独立复跑（不看 worker 回执当证据）

| 命令 | 退出码 | 结果 |
|---|---|---|
| `{python} -m unittest tests.test_ledger_core_closure` | 0 | 6 tests OK（P2 补丁后） |
| `{python} -m unittest tests.test_capability_table tests.test_ledger_schema` | 0 | 18 tests OK |
| `{python} -m unittest discover -s tests -t .` | 0 | 868 tests OK / 0 skip |
| `{python} -m codist.ledger verify --full` | 0 | 通过；账本仍 74 条事件，本任务未写账本 |

## 4. 复核对齐

- 事件闭集 31 → 32，能力表只给 validator，导入期一致性检查仍在。
- `milestone.closed` payload 恰好两键；`milestone_id` 匹配 `M[0-9]+`，`evidence_digest` 是 64 位十六进制。
- 未新增错误码；未改 `ledger_store`；未碰 `drawings/prd/ledger/docs/closure/AGENTS.md`。
- 附带动手只改两处写死的 31，已按督导授权记录；P2-1 的历史基线补上了被换掉的 ratchet。

## 5. 残留风险

- payload 形状错误仍复用 `LedgerError` 的默认码 `E_SEGMENT_TAMPERED`（与 `prd.registered` 同路径），
  语义上不是“段被篡改”。这是既有口径，本图不新增码（G-8），记入 T03 的码面判定。
