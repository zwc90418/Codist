# DRW-0049 / T02 第五轮：只剩一条——无锚时增长基线也必须为空

复审 r2 判 rejected，**第 1、3 条已关**，只剩第 2 条的一半：

> 无注册锚时，配置下界已按空集算；但 `check_repository` 在 `marker is None` 时**仍把工作副本 `arch/ratchet.json` 当增长基线读**（`src/codist/arch_ratchet.py:277`），于是只手改工作副本就能让 400→450 的增长从 `E_ARCH_RATCHET_NEW` 变绿，且完全不必经过额度回放。

它给的反例（必读，与你已有负例的差别就在这里）：**缺省配置**（不写显式 400），无注册锚、无分配，源文件 400 → 450，只在 `arch/ratchet.json` 加一行 `{"owner":"x","lines":450}`。你的负例显式写了 400，所以在 `E_CONFIG` 就结束了，没走到这条分支。

## 唯一改动

`arch_ratchet.check_repository`：**无注册锚（`marker is None`）时，增长基线按空集**，与配置下界同一口径。不要动棘轮算法、不要动额度算术、不要动历史基线的固定 400 口径。

## 必补对照回归

1. **无锚、缺省配置、无分配**：只改工作副本（塞 `{"owner":"x","lines":450}`）→ 400→450 的增长**必须仍红**（`E_ARCH_RATCHET_NEW` 或等价增长阻断）；
2. **有锚、真注册过的 450 行基线** → 豁免成立、绿；
3. 现有 `tests/test_arch_ratchet_anchor`（19 项）与 `tests/test_arch_v4_gates`（11 项）必须全绿——这处改动最容易连带 bootstrap/首个锚的路径，别把它们弄红。

## 写集（rev9）

在原写集基础上加 `src/codist/arch_ratchet.py`（328/400）。其余不变：

`agents_config.py`、`arch.py`、`arch_review.py`、`arch_headroom.py`、`ratchet_inputs.py`、`ledger_store.py`、`ledger_core.py`、`arch_ratchet.py`、`tests/test_m10_ratchet_config.py`、`tests/test_arch_cli_json.py`、`tests/test_m10_ratchet_engine.py`、`dispatch/DRW-0049/T02/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/agents.json`、`ledger_shapes.py`、其他源码、Git 写操作。

## 证据

```
py -X utf8 -m unittest tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_arch_cli_json
py -X utf8 -m unittest tests.test_event_payload_shapes
py -X utf8 -m unittest tests.test_arch_schema_versions tests.test_ledger_core_closure
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

十组全绿、`arch check` 无 `block`、8 笔旧额度断言保留。

回执 `dispatch/DRW-0049/T02/report-r5.md`：唯一改动 + 三条对照回归 + 十组证据。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
