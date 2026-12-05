# DRW-0049 / T04 第六轮：硬限处的余额 + 把 `E_CONFIG` 登记进拒绝码闭集（rev16）

复审（`dispatch/DRW-0049/T04/astra-r6.md`）判：**两条越权路径已堵住，P0/P1 无**，剩两条 P2。这轮只做这两条，别动已经通过的实现。

## P2-1 硬限处漏报余额

`src/codist/arch.py:88` 只在 `lines > limit` 时才查分配，所以"恰好等于硬限、但已有分配"的文件不显示 `remaining`。复审的探针：`400 → 405` 的分配在 400 行时报不出 `remaining: 5`，要长到 401 行才显示 4。

**要求**：给 `lines > 限` 的文件**以及存在有效分配的文件（含恰好等于硬限）**都输出 `remaining` 与 `default_remaining`；把 `400 → 405` 在 **400/401/405** 三个读数上分别锁成 **5 / 4 / 0**（写进 `tests/test_m10_provisional.py`）。别为每个文件重扫账本——一次读取、按文件分组。

## P2-2 负例绑的不是返回码

`W-11` 声明 `E_TYPE_MISMATCH`，但 EP-03 对非法 `arch` 段的**结构化返回码是 `E_CONFIG`**，前者只出现在 message 里。复审的判据：`findings[0].code` 必须等于 `E_CONFIG`。

**根因**：`E_CONFIG` 是 `codist.arch` 一直在用、却从未登记进拒绝码闭集的码。权威表是 `codist.codes.OTHER_CODES`（`code_registry` 只做并集），文档 `docs/DRAWING-CODES.md` 逐行派生。

**要求**：
1. `src/codist/codes.py` 的 `OTHER_CODES` 登记 `E_CONFIG`（组 "9.10 配置入口"，owner `T04`，给一条**可执行** fix：按 fix 修 `.codist/agents.json` 的形状/类型/取值，改完重跑，不要靠默认值掩盖非法配置）。
2. `docs/DRAWING-CODES.md` 补同样一行（否则 `tests.test_drawing_codes_have_fix` 的文档比对会红）。
3. `tests/test_m10_provisional.py` 的 `test_headroom_rejects_malformed_arch_section` 改成断言 **`findings[0].code == "E_CONFIG"`**（原因码 `E_TYPE_MISMATCH` 仍检查 message 子串，但**不许拿它替代返回码**）。

**注意顺序**：图纸里 `W-11` 的 `negative.error_code` 现在仍是 `E_TYPE_MISMATCH`，因为校验器不允许引用未登记的码（`E_WIRING_NEGATIVE_CODE_UNKNOWN`）。你把这轮做完、我复核后会用 rev17 翻绑定——**你不要改图纸**。

## 写集（rev16）

`src/codist/arch.py`、`src/codist/arch_headroom.py`、`src/codist/codes.py`、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/ledger_store.py`、`src/codist/ratchet_inputs.py`、`docs/DRAWING-CODES.md`、`tests/test_m10_provisional.py`、`tests/test_event_payload_shapes.py`、`tests/test_arch_schema_versions.py`、`tests/test_ledger_core_closure.py`、`dispatch/DRW-0049/T04/**`。

行数额度：`ledger_core` 1104/**1170**、`ledger_shapes` 580/**580 已满**、`arch` 180/400、`arch_headroom` 202/400、`ledger_store` 413/545、`ratchet_inputs` 335/400、`codes` 272/400。

**不改**：层白名单、`arch_ratchet.py`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、AC-210 的用例名与数量、已通过的越权反例。

## 证据（每条真跑）

```
py -X utf8 -m unittest tests.test_m10_provisional
py -X utf8 -m unittest tests.test_drawing_codes_have_fix tests.test_code_registry
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m unittest tests.test_ledger_read tests.test_ledger_split tests.test_ledger_recover tests.test_ledger_head
py -X utf8 -m codist.arch headroom --json
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
git diff --check
```

回执 `dispatch/DRW-0049/T04/report-r6.md`（首行 `STATUS: done`）。写清：三个读数的实测值、`E_CONFIG` 登记后哪些既有测试的说法变了、`headroom` 在实仓对 `ledger_core`（1104/1170）的读数。

不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
