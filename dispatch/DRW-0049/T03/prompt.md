# 派工：DRW-0049 / T03 施工（AC-210 的七个正式用例）

你是施工 worker（codex `gpt-6.2-sol`，high，工作区 `F:\codist`）。T01（额度引擎与 `ratchet.allocated` 载体）、T02（`arch.line_limit` 配置面与追加等值门）已交付；T03 是**集成验收**：把 `AC-210` 的七个 case 命令做成真证据。

## 先读

1. `drawings/DRW-0049.md` 的 **T03** 块（`deliverables`、`declarations`、八步 `steps`）。
2. `prd/PRD-0001.rev51.json` 的 `AC-210`：**七个 case 命令必须逐字一致**，名字不许改：

```
c1 tests.test_m10_ratchet.Ratchet.test_allocated_inside_headroom
c2 tests.test_m10_ratchet.Ratchet.test_over_half_requires_single_grant
c3 tests.test_m10_ratchet.Ratchet.test_hundred_percent_is_hard_cap
c4 tests.test_m10_ratchet.Ratchet.test_expired_allocation_turns_red
c5 tests.test_m10_ratchet.Ratchet.test_headroom_is_authoritative
c6 tests.test_m10_ratchet.Ratchet.test_line_limit_config_takes_effect
c7 tests.test_m10_ratchet.Ratchet.test_invalid_line_limit_rejected
```

3. 已交付的接缝：`arch_ratchet.check_repository(..., limit=…)`、`arch_headroom.allowed_to/pick_allocation`、`arch_review.resolve_line_limit`、`ledger_store._approve_ratchet`、`agents_config.parse`（`arch` 段）、`arch check`（打印 `arch.line_limit`）。
4. 已有测试风格：`tests/test_m10_ratchet_engine.py`（引擎级）、`tests/test_m10_ratchet_config.py`（配置面）。

## 要做什么

新建 **`tests/test_m10_ratchet.py`**，类名 `Ratchet`，七个方法名逐字如上。要求：

- **离线、可重复**：每个用例用临时项目根（最小 `src/codist/*.py` + 临时 `.codist/agents.json` + 临时账本），注入固定时钟，不读实仓账本、不依赖执行顺序。
- **打真路径**：走 `codist.ledger_store.Ledger.append`、`arch_ratchet.check_repository`、`arch check` 的 CLI 入口（能用 `codist.arch.main([...])` 就在进程内调），不要 mock 掉判定本身。
- **每个 case 对应 PRD 的 c1–c7 语义**（逐字读 PRD 的 `criterion` 字段，别按方法名的字面意思猜）：
  - c1：额度内增长不报 `E_ARCH_RATCHET_GROWTH`，且账本里有 `ratchet.allocated`；
  - c2：默认额度 = 单文件硬限的 +50%（400 → 额外 200 行），且按**生效 `arch.line_limit`** 算、不按文件当前行数；超 50% 无单次授权即拒；
  - c3：超 100% 即使有单次授权也拒；
  - c4：到期或撤销后未结算的额度失效、重新变红；
  - c5：headroom 行数用 `splitlines()` 实测；新模块只能挂既有层（借临时映射新增层或换层必须拒）；
  - c6：运行时改配置后打印新 `arch.line_limit`，历史基线仍按固定 400 口径、不重算；
  - c7：负数、非整数（含布尔）、显式值低于非豁免存量最大值时启动拒并给 `fix`；已登记历史超限基线不计入下界；缺省 400 仍有效。

## 写集

只允许新建/改：`tests/test_m10_ratchet.py`、`dispatch/DRW-0049/T03/**`。

禁止：任何 `src/**`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、其他测试文件、Git 写操作。**发现生产代码有缺口就停手**，在回执里写清"哪条 case 打不通、缺什么"，不要改源码也不要放宽断言。

## 证据

```
py -X utf8 -m unittest tests.test_m10_ratchet
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_allocated_inside_headroom
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_over_half_requires_single_grant
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_hundred_percent_is_hard_cap
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_expired_allocation_turns_red
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_headroom_is_authoritative
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_line_limit_config_takes_effect
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_invalid_line_limit_rejected
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

九条命令都要贴退出码；`arch check` 不许出现 `block`。

回执 `dispatch/DRW-0049/T03/report.md`：结论 / 七个 case 逐条对照（c1–c7 各自打了哪些真路径）/ 九条证据 / 已知项。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
