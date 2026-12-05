# 派工：DRW-0049 / T02 施工（`arch.line_limit` 配置面 + 既有入口输出与启动拒）

你是施工 worker（codex `gpt-6.2-sol`，high，工作区 `F:\codist`）。图纸 `DRW-0049` rev3 已注册，T01 已受理，T02 现在开工。

## 先读

1. `drawings/DRW-0049.md` 的 **T02** 块（`deliverables` D-02/D-03/D-09、`declarations`、三步 `steps`）——那是合同。
2. `prd/PRD-0001.rev51.json` 的 `REQ-184` 与 `AC-210` 的 **c6 / c7**。
3. T01 已交付：`src/codist/arch_headroom.py`（`resolve_limit`、`validate_arch_section`、`allowed_to`、`pick_allocation`）、`src/codist/arch_ratchet.py:265` 的 `check_repository(..., limit=LINE_LIMIT)`。
4. `src/codist/agents_config.py`（**400 行整**）、`src/codist/arch.py`（112 行）。

## 要做什么

### 1) `agents_config`：只允许 `arch` 段，深验委派出去（+≤10 行）

- 顶层段的允许集加 `arch`；其他未知段照旧拒。
- `parse` 增加一个**可选**的深验回调参数（关键字参数，缺省 `None`）：给了就把 `arch` 段交给它，它抛错就原样传播；没给就只做"是对象"这一层。
- **不要**在 `agents_config` 里写额度算术（那是 `arch_headroom` 的权威）。

### 2) `arch`：既有 `check` 入口读配置、印生效值、坏配置启动拒

- `arch check` 启动时读 `.codist/agents.json`（走 `agents_config`），拿 `arch` 段 → `arch_headroom.validate_arch_section(section, non_exempt_max=…)`。
- `non_exempt_max` = **不在棘轮基线里的**源文件的最大实测行数（已登记的历史超限文件不算）。取不到配置就按缺省 400。
- 校验失败：非零退出，输出里带 `E_CONFIG` 语义与可执行的 `fix`（例如"把 arch.line_limit 设为 ≥N 或删掉 arch 段"）。
- 校验通过：把生效值传给 `arch_ratchet.check_repository(..., limit=<生效值>)`，并在**文本与 `--json` 两种输出**里打印 `arch.line_limit`（c6）。
- **历史基线仍按固定 400 口径校验，不重算**（c6 后半句）：`arch_review` 的固定 400 判定一行不许改。

### 3) `tests/test_m10_ratchet_config.py`

用隔离的项目根（临时目录 + 最小 `src/codist/*.py` + `.codist/agents.json`），至少覆盖：

- c6：配置 `line_limit: 600` 时 `codist.arch check` 输出里有 `arch.line_limit`，且额度判定用的是 600（例如 400 行的文件涨到 550 在 600 下不再触发 `E_ARCH_RATCHET_GROWTH`）；
- c7：`line_limit: -1`、`"400"`（字符串）、`400.0`、`true` 各被启动拒且给 `fix`；
- c7：显式配置 **低于非豁免存量最大值** 被拒；已登记的历史超限文件（基线里有 `owner`）**不抬高**下界；
- 缺省 400 仍然有效。

### 4) 关掉反例 B：追加时 `limit` 必须等于生效行限（rev5 已把 `ledger_store` 给你）

复审 r4 说了条件：这条检查必须落在**所有追加都会经过的入口**——`Ledger.append` 里的 `_approve_ratchet`（`src/codist/ledger_store.py:25` 起），不是 `codist.arch` 命令里。

- `_approve_ratchet` 里读当前生效 `arch.line_limit`（经 `agents_config` + `arch_headroom.validate_arch_section`，与 `arch check` 同一条路），要求 `payload.limit == 生效值`，不等就拒、不落事件、给出两个数；
- 用**同一工作区**的生效行限（不许另开一个解析入口、不许在测试里注入假配置绕过）；
- 补用例：配置 400 时写 `limit=401` 被拒（直接走 `Ledger.append`，不经过 CLI）；把注入行限改到 401 后，之前那笔 `limit=400` 的 `to=601` 仍然红。
- **切换期旧分配**：仓里现有 8 笔 `ratchet.allocated` 的 `limit` 都是 400，等于当前生效值，所以开关打开后它们仍然有效——请写一条断言证明这一点（读真实账本），别让"开关一开旧额度全失效"这种事故悄悄发生。

### 5) 关掉反例 D 的广义结论：永不生效的首笔不许占位

复审 r4 构造了：`seq=1` 的授权 10:00 到期，`seq=2` 却以 `at=10:01` 写入（`grant.at <= allocation.at` 成立，所以能入账），结果是这笔**永远不能生效**的记录占了特批，把真正合法的那笔挤掉了（误拒）。

- 在 `ledger_core` 的共享占位判据（`first_ratchet_allocation` 或它调用的成立判定）里排除 `allocation.at >= grant.expires_at` 的记录：它不占位、不授额；
- 追加端与回放端必须是同一判据；
- 补用例：上述序列里第二笔能成功追加，且回放时是第一笔有效、第二笔不授予。

## 写集（rev5 已扩）

只允许改/建：`src/codist/agents_config.py`、`src/codist/arch.py`、`src/codist/ledger_store.py`、`src/codist/ledger_core.py`、`tests/test_m10_ratchet_config.py`、`dispatch/DRW-0049/T02/**`。

禁止：`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/agents.json`（**不许改仓里真的那份配置**，测试用临时根）、其他任何源码、Git 写操作。

## 行数上限

`agents_config.py ≤ 410`、`arch.py ≤ 400`、`ledger_store.py ≤ 534`（现 520）、`ledger_core.py ≤ 1052`（现 1039）、新测试文件不设限但要精炼。**`arch_headroom` / `ledger_shapes` / `arch_ratchet` 不许动**。

## 证据

```
py -X utf8 -m unittest tests.test_m10_ratchet_config
py -X utf8 -m unittest tests.test_m10_ratchet_engine
py -X utf8 -m unittest tests.test_agents_config tests.test_arch_check
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
```

四组必须全绿；`arch check` 不许出现 `block`（`W_ARCH_PLANNED_MATERIALIZED` 与预算未校准是已知告警）。

回执 `dispatch/DRW-0049/T02/report.md`：结论 / 改动清单（路径+行数）/ 证据原样 / c6、c7 逐条对照 / 已知项。不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
