# DRW-0049 / T02 第四轮：关掉复审的三条（其中一条是我裁错的）

复审 `dispatch/DRW-0049/T02/astra-r1.md` 判 rejected，三条都是真偏差，**第一条的根因是我的裁定**：我让你用 `non_exempt_max=0`，于是启动会拒的配置（如 399）仍能签出额度。改法是把"生效行限"收成**一个** IO 入口，两处共用。

## 修 1（我裁错的那条）唯一生效行限入口

在 **`src/codist/ratchet_inputs.py`**（io，现 34 行）新增：

```python
def effective_line_limit(root: Path) -> int
```

语义（必须全部做到）：

1. 读 `.codist/agents.json` 的 `arch` 段（没配置就 `{}`）；
2. 取**已注册锚**：只认账本里已注册的 `arch.registered` 事件给出的 marker（基线路径 + sha256），并核验 `arch/ratchet.json` / 该快照的 sha256 与之一致；
3. **没有注册锚时，基线按空集处理**——不得拿工作副本 `arch/ratchet.json` 冒充"已登记"（复审反例 2）；
4. `non_exempt_max` = 不在该已核验基线里的源文件的最大实测行数；
5. 返回 `arch_review.resolve_line_limit(section, non_exempt_max=…)`——也就是**与启动拒完全同一口径**。

接线：`ledger_store._approve_ratchet` 与 `arch.py` 都只调这个函数，不许各写一份。这样复审反例 1 就死了：399 的配置连生效行限都算不出来（启动级拒绝），自然签不出 `limit=399` 的额度。

额度：`ledger_store` 我已记到 545（现 532）；`ratchet_inputs` 从 34 行长到多少都行（≤400）；`arch_review` 345/400 只许微调。

## 修 2（c7 的"已登记"）无锚不给豁免

同修 1 的第 3 点：**没有已注册锚时，任何行都不享受"历史超限"豁免**，下界按实测算。补用例：
- 未登记：工作副本里手工塞一行 `{"owner":"x","lines":450}`、**不注册也不落事件** → 显式配置仍被启动拒；
- 已登记：真的走 `arch register` 之后，同样的 450 行 → 豁免成立、启动通过。

## 修 3（c6）第一遍就要传运行时行限

`arch check` 现在第一遍没传行限，占位阻断时又提前返回，结果"打印了 `arch.line_limit=600` 却按 400 报增长"。改法：

- 第一遍就用生效行限复核逐文件增长；
- 占位门只**追加**自己的阻断，不许吞掉或改写逐文件判定的结论；
- 补用例：历史锚 450、实测 451、合法配置 600、有有效额度 → 加 `--placeholder` 时只多一条占位阻断，**不得**多报 `E_ARCH_RATCHET_GROWTH`。

## 写集（rev8）

`src/codist/agents_config.py`、`src/codist/arch.py`、`src/codist/arch_review.py`、`src/codist/arch_headroom.py`、`src/codist/ratchet_inputs.py`、`src/codist/ledger_store.py`、`src/codist/ledger_core.py`、`tests/test_m10_ratchet_config.py`、`tests/test_arch_cli_json.py`、`tests/test_m10_ratchet_engine.py`、`dispatch/DRW-0049/T02/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/agents.json`、`arch_ratchet.py`、`ledger_shapes.py`、其他源码、Git 写操作。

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

十组必须全绿；`arch check` 不许出现 `block`；实仓 8 笔旧额度仍有效那条断言保留。

回执 `dispatch/DRW-0049/T02/report-r4.md`：三条逐条对照（含"399 签不出额度"的新用例）、十组证据、行数。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
