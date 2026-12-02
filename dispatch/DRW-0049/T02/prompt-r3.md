# DRW-0049 / T02 第三轮：追加门不要基线下界（不然又要动注册核验链路）

你的 `propose(repair)` 又对了一次：算 `non_exempt_max` 要 `arch_ratchet` 的已注册基线核验，那依赖 `Ledger`，环第二次出现。**我的裁定是不算它。**

## 裁定 1：追加门只回答"配置此刻说的是几"

`_approve_ratchet` 的等值检查**不需要** `non_exempt_max`：

```python
limit = arch_review.resolve_line_limit(section, non_exempt_max=0)   # 纯语法 + 缺省 400
if payload["limit"] != limit: 拒
```

理由：
- c7 的"显式值低于非豁免存量最大值 → **启动拒**"是**启动面**的义务（`arch check` 已经在做，且证据已有），追加面重复判会引入第二次基线核验，也就是你说的那个环；
- 追加面只需要知道"现在配置写的几"，好把 `payload.limit` 钉死，防的是**写大**；写小只会让额度更紧，不构成绕过；
- 回放端仍有 `min(payload.limit, 注入行限)` 兜底。

**因此：`arch_ratchet.py` / `ratchet_inputs.py` 不动。** 不要为这一条判据改造注册核验链路。

## 裁定 2：`arch_headroom.py` 给你，但只许做薄委派

rev7 已把 `src/codist/arch_headroom.py` 加进 T02 写集，并写明**只允许**：

```python
def validate_arch_section(section, *, non_exempt_max=0) -> int:
    return arch_review.resolve_line_limit(section, non_exempt_max=non_exempt_max)
```

签名不变、异常与 `fix` 文案不变、额度算术与回放判据一行不动。

## 这一轮要交的东西

1. 追加门按裁定 1 接上，`tests/test_m10_ratchet_config` 里那条 `test_appending_with_limit_different_from_configuration_is_rejected` **转绿**（改前红、改后绿，就是反例 B 的正式收据）。
2. `arch_headroom.validate_arch_section` 薄委派。
3. 复跑并贴出：`tests.test_m10_ratchet_config`、`tests.test_m10_ratchet_engine`、`tests.test_arch_cli_json`、`tests.test_event_payload_shapes`、`tests.test_arch_schema_versions`、`tests.test_ledger_core_closure`、`tests.test_m10_grant`、`tests.test_arch_review`、`tests.test_arch_v4_gates`、`tests.test_arch_ratchet_anchor`，以及 `codist.arch check --json`。
4. 真实账本那条"8 笔旧额度开关后仍有效"的断言保留（你已经做了，很好）。

## 写集（rev7）

`src/codist/agents_config.py`、`src/codist/arch.py`、`src/codist/arch_review.py`、`src/codist/arch_headroom.py`、`src/codist/ledger_store.py`、`src/codist/ledger_core.py`、`tests/test_m10_ratchet_config.py`、`tests/test_arch_cli_json.py`、`tests/test_m10_ratchet_engine.py`、`dispatch/DRW-0049/T02/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/agents.json`、`arch_ratchet.py`、`ratchet_inputs.py`、`ledger_shapes.py`、其他源码、Git 写操作。

行数：`agents_config ≤410`、`arch ≤400`、`arch_review ≤400`（342）、`arch_headroom ≤400`（191）、`ledger_store ≤534`（520）、`ledger_core ≤1052`（1046）。

回执 `dispatch/DRW-0049/T02/report-r3.md`：两条裁定逐条落实 + 那条用例的红转绿 + 十组证据。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
