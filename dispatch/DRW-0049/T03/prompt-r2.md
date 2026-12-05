# 派工：DRW-0049 / T03 施工（AC-210 的七个正式用例）——第二轮

你是施工 worker（codex `gpt-6.2-sol`，high，工作区 `F:\codist`）。

你上一轮**停工判断是对的**：`arch headroom` 与 `arch.module.provisional` 两个生产面当时都不存在。它们现在都已交付并受理（`T04`），本轮从零开始做正式用例，不需要改任何源码。

## 已经就位的东西（不要重复实现、不要改）

- `python -m codist.arch headroom [--root] [--json]`：逐文件 `splitlines()` 实测 + 生效 `arch.line_limit` + 超限文件 `remaining`（只读，不写账本）。
- `arch.module.provisional`：已进事件闭集（第 46 类），payload `{module, layer, reason}`（三项非空字符串），**只有 supervisor 能写**；追加时用持锁内已核验的注册 ARCH 快照校验，回读时同样校验。
- `ledger_core.provisional_layer_violations` 是"模块能不能挂到该层"的唯一判定；`arch_headroom.validate_provisional_layer` 只是薄委派。
- `arch_ratchet.check_repository(..., limit=…)`、`arch_headroom.allowed_to/pick_allocation`、`arch_review.resolve_line_limit`、`ledger_store._approve_ratchet`、`agents_config.parse`（`arch` 段）、`arch check`（打印 `arch.line_limit`）。
- 实仓棘轮基线已结算到 **ARCH rev56**（`arch/ratchet-baselines/ARCH-0001.rev56.json`）。你的用例**必须自己造临时基线**，不许依赖实仓基线数值。

## 先读

1. `drawings/DRW-0049.md`（**rev17**）的 **T03** 块（`deliverables`、`declarations`、八步 `steps`）。
   注意 T04 已受理（seq 1484），它交付的面在 rev15–rev17 之间又改过两处，**以当前工作树代码为准**：
   `arch headroom` 现在输出 `remaining`（按有效分配回放）与 `default_remaining`（常设 +50% 规则下的可申请额），
   `E_CONFIG` 已登记进拒绝码闭集（`codist.codes.OTHER_CODES`），层拒绝码是 `E_LEDGER_SCHEMA`。
2. `prd/PRD-0001.md` 的 **AC-210**：七个 case 命令必须逐字一致，名字不许改、不许加、不许减：

```
c1 tests.test_m10_ratchet.Ratchet.test_allocated_inside_headroom
c2 tests.test_m10_ratchet.Ratchet.test_over_half_requires_single_grant
c3 tests.test_m10_ratchet.Ratchet.test_hundred_percent_is_hard_cap
c4 tests.test_m10_ratchet.Ratchet.test_expired_allocation_turns_red
c5 tests.test_m10_ratchet.Ratchet.test_headroom_is_authoritative
c6 tests.test_m10_ratchet.Ratchet.test_line_limit_config_takes_effect
c7 tests.test_m10_ratchet.Ratchet.test_invalid_line_limit_rejected
```

3. 已有测试风格：`tests/test_m10_ratchet_engine.py`（引擎级）、`tests/test_m10_ratchet_config.py`（配置面）、`tests/test_m10_provisional.py`（临时根 + 固定时钟）。
4. `dispatch/DRW-0049/T04/report-r4.md`、`dispatch/DRW-0049/T02/report-r6.md`：前两个任务交付了什么、边界在哪。

## 要做什么

新建 **`tests/test_m10_ratchet.py`**，类名 `Ratchet`，七个方法名逐字如上。

- **离线、可重复**：每个用例用临时项目根（临时 `src/codist/*.py` 源文件、临时 `.codist/agents.json`、临时账本、临时棘轮基线），注入固定时钟；**不读实仓账本、不读实仓 `arch/`、不依赖执行顺序、不联网**。
- **打真路径**：走 `codist.ledger_store.Ledger.append`、`arch_ratchet.check_repository`、`codist.arch.main([...])`，不要 mock 掉判定本身；只用 `patch` 注入时钟、根目录或"外部依赖的返回值"。
- **逐条读 PRD 的 `criterion` 再写断言**（别按方法名字面猜）：
  - c1 额度内增长不报 `E_ARCH_RATCHET_GROWTH`，且账本里确有 `ratchet.allocated`；
  - c2 默认额度 = 单文件硬限的 +50%（400 → 额外 200 行），按**生效 `arch.line_limit`** 算而不按文件当前行数；超 50% 无单次授权即拒；
  - c3 超 100% 即便有单次授权也拒（边界：恰好 100% 可用、多一行拒）；
  - c4 到期或撤销后未结算的额度失效、重新变红（用固定时钟跨过 `expires_at`，别用真实睡眠）；
  - c5 `arch headroom` 输出行数等于 `splitlines()`；新模块只能挂既有层，借临时映射**新增层或换层必须拒**（正反两侧都要有断言）；
  - c6 运行时改配置后 `arch check` 打印新 `arch.line_limit`，历史基线仍按固定 400 口径、不重算；
  - c7 负数、非整数（含布尔）、显式值低于非豁免存量最大值时**启动拒并给 `fix`**；已登记历史超限基线不计入下界；缺省 400 仍有效。

## 写集

只允许新建/改：`tests/test_m10_ratchet.py`、`dispatch/DRW-0049/T03/**`。

禁止：任何 `src/**`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、其他测试文件、Git 写操作。**发现生产代码有缺口就停手**，在 `blocked.md` 写清"哪条 case 打不通、缺什么"，不要改源码、不要放宽断言、不要用 mock 掩盖。

## 证据（每条真跑，退出码如实写）

```
py -X utf8 -m unittest tests.test_m10_ratchet
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_allocated_inside_headroom
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_over_half_requires_single_grant
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_hundred_percent_is_hard_cap
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_expired_allocation_turns_red
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_headroom_is_authoritative
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_line_limit_config_takes_effect
py -X utf8 -m unittest tests.test_m10_ratchet.Ratchet.test_invalid_line_limit_rejected
py -X utf8 -m unittest tests.test_m10_ratchet_engine tests.test_m10_ratchet_config tests.test_m10_provisional
```

另外：`git diff --check` 必须 0。文件行数别写成两千行（测试不受 400 行约束，但一个类七个方法不该超过 ~700 行）。

## 回执

`dispatch/DRW-0049/T03/report.md`（覆盖上一轮）：首行 `STATUS: done`；列七条 case 各自打到的生产路径与断言要点、证据命令与退出码、有没有已知边界。有未完成项写 `blocked.md`（首行 `STATUS: blocked`）。

不要写"目标"句式，不要开宿主 Goal，不要跑 `scripts/review.py`，写完回执即回 idle。
