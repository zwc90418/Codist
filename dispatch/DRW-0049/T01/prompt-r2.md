# DRW-0049 / T01 第二轮：额度算术的祖父口径 + 形状正例

图纸已升到 **rev2**（`drawing.validated` + `task.activated` 1401 + `drawing.activated` 1402），验收与写集以 rev2 为准。rev2 只加一件事：把 `tests/test_event_payload_shapes.py` 交给 T01 补一条 `ratchet.allocated` 正例。

## 一、先修：祖父文件的额度算术（你上一轮标记的那条，我裁定如下）

你的疑问是对的：`ledger_core.py` 984 行确实高于"400 × 2 = 800"，所以**绝对上限口径不适用于已登记的历史超限文件**。REQ-184 的 +50% / +100% 是**增量**口径，不是绝对尺寸口径：

- 默认额度：`to ≤ max(current, limit) + limit // 2`（limit=400 时即最多 +200 行）
- 单次授权：`to ≤ max(current, limit) + limit`（最多 +400 行；再高一律拒）
- `current` 是**实测**行数（`splitlines()`），`limit` 是生效的 `arch.line_limit`
- 已登记历史超限基线（`grandfathered`）只影响"下界不重算"，不改变上面的增量公式

把 `ceiling` / `headroom` 改成这个口径（保留 `resolve_limit` / `validate_arch_section` / `grandfathered` / `validate_provisional_layer` 的现有行为），并在 `tests/test_m10_ratchet_engine.py` 里加两条断言：

1. `current=979, limit=400` 时默认上限 **1179**、单次授权上限 **1379**，`to=984` 放行；
2. `to=1180`（超过默认 +200）在无单次授权时被拒。

## 二、再修：形状正例（rev2 已把这些文件交给你）

`tests/test_event_payload_shapes.py` 的 `GOOD` 表按"闭集每一类各一条正例"派生断言，现在 18 条用例里 **4 error + 1 failure**（`KeyError: 'ratchet.allocated'`）。在该表补一条 `ratchet.allocated` 的正例，payload 用：

```json
{"file": "src/codist/agents_config.py", "from": 400, "to": 405, "grant_seq": 1397, "milestone": "M10A"}
```

只补这一条，别动别的正例或按钮。

## 三、写集（rev2）

允许改/建：`src/codist/arch_headroom.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/arch_ratchet.py`、`tests/test_m10_ratchet_engine.py`、**`tests/test_event_payload_shapes.py`**、`dispatch/DRW-0049/T01/**`。

行数上限不变：`ledger_core ≤ 994`、`ledger_shapes ≤ 552`、`arch_ratchet ≤ 400`、`arch_headroom ≤ 400`。

## 四、证据（全部要原样贴）

```
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_m10_grant
py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

判据：前四条**全绿**（`test_event_payload_shapes` 必须 18/18 或更多、0 error 0 failure）；`arch check` 只剩 `ledger_core.py` 与 `ledger_shapes.py` 的 `E_ARCH_RATCHET_GROWTH`（额度由我记，不是你的事）。

回执覆盖 `dispatch/DRW-0049/T01/report-r2.md`。不要写账本、不要改 `arch/`、不要跑 `scripts/review.py`、不要开宿主 Goal。
