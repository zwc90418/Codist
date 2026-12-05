# C4：ARCH `@4` + 把 AC-101/102/103/104 的分句接成机器门

你是施工 worker，走 codex 通道。仓库根 `<repo>`（当前工作目录），Python 用 `python`，`PYTHONPATH=src`。
stderr 噪音可忽略；判断以退出码与证据文件为准。

## 背景（为什么有这一轮）

A② 迁移 `DRW-0008`（M2「ARCH 核心」，AC-101/102/103/104）时做的隔离审计已由独立评审复核
（`dispatch/A2-DRW-0008/audit.md`、`blocked.md`、`audit-review-r1.md`）：

> 审计提的 10 条缺口里，**6 条成立、4 条探针构造错**（探针给 `arch@3` 塞了它不认识的字段）。
> 最确定的生产缺口：同一个缺优先级/缺冲突规则的块，`arch_drivers.check` 拒绝、`arch check` 放行。

operator 已裁决走大修：**连 ARCH schema 一起改，升 `codist/arch@4`，补门，再重钉受影响图纸。**
本轮只做 ARCH 侧；图纸、账本、PRD、注册、签字都不在本轮。

## 现状事实（先自己核对，别信转述）

| 事实 | 位置 |
|---|---|
| `arch check` 只跑 `arch_schema` + `arch_model` + `arch_layers` + `arch_evidence` | `src/codist/arch_register.py:217` `check_block` |
| `arch_drivers.check` 存在但**没接线**：无优先级/无冲突规则/空预算的块 `arch check` 仍退 0 | `src/codist/arch_drivers.py` |
| `arch@3` 没有 `target_state`/`gaps`/`migrations` 字段，所以「缺差距」「缺退役日期」机器判不了 | `src/codist/arch_schema.py` |
| `current_state[].evidence` 只查文件存在与行号，不区分「计划/文档」与「现状代码」 | `src/codist/arch_evidence.py` |
| `arch_layers._check_violations` 只查 owner/due 形状，不与 V1–V12 允许清单比增量 | `src/codist/arch_layers.py:140` |
| `arch_ratchet.check(entries, measured, current_rev)` 存在但没人调用 | `src/codist/arch_ratchet.py` |
| 模块映射没有「当前 `src/codist/*.py` 全覆盖」的完整性判据；空映射也过 | `src/codist/arch_model.py` |
| 检查器读系统时钟没有静态门 | 无 |
| ARCH rev19 实际 `modules` **97 条**（不是 42、不是 67）；模块条目只有 `{id,component,layer}` | `arch/ARCH-0001.md` |
| 其中 **8 个 id 没有对应源码**：`worker_config worker_receipt worker_runtime channel_probe submit activation dry_run teaching` | 计划态模块 |
| `src/codist/*.py` 里 **9 个文件没有模块条目**：`code_registry drawing_arch_pin findings ledger_shapes prd_contract_baseline review_record_gate rules run_debt`（`__init__` 不计） | 漏映射 |

`AC-104.1` 的「42/42」是 M2 的历史分母，已过时；**不许把 42 或 97 写成门禁常数**，
完整性判据一律与真实文件集比。

## 设计（已定，按此实现；偏离要在 `report.md` 里说明理由）

### 1. `codist/arch@4`

- `SCHEMA = "codist/arch@4"`；`LEGACY_SCHEMAS` 加 `codist/arch@3`（`@1`/`@2` 保持只读）。
  `validate()` 对 `@4` 走新必填集；`@3`/`@2`/`@1` 只在 `allow_legacy=True` 时可读；新注册一律 `@4`。
- `@4` 在 `@3` 之上新增**必填**（`@3` 块不追加，历史快照照旧可读）：

| 字段 | 形状 | 缺/非法时 |
|---|---|---|
| `modules[].status` | 闭集 `existing` / `planned` | `E_ARCH_MODULE_STATUS` |
| `modules[].status=existing` | `src/codist/<id>.py` 必须存在 | `E_ARCH_MODULE_MISSING_FILE` |
| `modules[].status=planned` | 必须在 `target_state[].modules[]` 里被点名 | `E_ARCH_MODULE_GHOST` |
| `current_state[].evidence[].kind` | 闭集 `code` / `migration` / `dependency` / `artifact` | `E_ARCH_EVIDENCE_KIND`；`plan`/`docs` 当现状证据 → `E_ARCH_PLAN_ONLY_CLAIM` |
| `components[].rejects[]` | 非空字符串数组：「什么样的坏图/坏改动会被这个组件边界拒」 | `E_ARCH_BOUNDARY_MISSING /components/<i>/rejects` |
| `target_state[]` | `{id, statement, modules[], req_refs[]}`，非空 | `E_ARCH_TARGET_MISSING` |
| `gaps[]` | `{id, from, to, owner, retire_at}`，非空；`retire_at` = `YYYY-MM-DD` 或 `M<数字>` | 空 → `E_ARCH_GAP_MISSING`；缺 owner/retire_at → `E_ARCH_GAP_INCOMPLETE` |
| `migrations[]` | `{id, step, owner, retire_at}`，`step` 从 1 连续、`retire_at` 单调不减 | `E_ARCH_MIGRATION_STEP` / `E_ARCH_MIGRATION_ORDER` |
| `drivers[].calibrated` | `bool`；`false` → **只告警** `W_ARCH_BUDGET_UNCALIBRATED` | 不进 block |

- 告警通道已存在（`arch_schema.warning` 产出 `severity: "warn"`）。确认口径：
  **warn 不进 findings、不改退出码**；`arch check --json` 里 findings 与 warnings 分开可读。
- `content_digest` 口径不变（去 `confirmation` 的 canonical sha256）。

### 2. 接线（全部进 `check_block`，且都是真门）

1. `arch_drivers.check(block)`：缺优先级 / 缺冲突规则 / 空预算 → block。
2. `arch_ratchet.check(...)`：允许清单外新增违反 → block。基线文件 `arch/ratchet.json`（本轮新建），
   形状 `{path: {owner, due, lines}}`；实测行数按文件行数**确定性**统计；`current_rev` 由调用方注入；
   清单外新增 → `E_ARCH_RATCHET_NEW`；清单内增长 → `E_ARCH_RATCHET_GROWTH`；`due` 过期未还 → `E_ARCH_RATCHET_OVERDUE`.
3. `arch_model.check_completeness(block, root)`：双向判据——
   - `src/codist/*.py`（除 `__init__.py`）每个文件必须恰好有一条 `existing` 映射（未映射 → `E_ARCH_MODULE_UNMAPPED`，重复 → `E_ARCH_MODULE_DUPLICATE`）；
   - 每条 `existing` 映射必须有文件（缺 → `E_ARCH_MODULE_MISSING_FILE`）；`planned` 必须有 `target_state` 背书。
   - **不比较常数**：判据是「文件集 vs 映射集」的差集。
4. 时钟静态门：`CHECK_MODULES` 里的检查器模块源码出现 `date.today(` / `datetime.now(` / `time.time(`
   → `E_ARCH_CLOCK_READ`，除非该 (path, 行) 在 `arch/clock-allowlist.json` 且带 `owner`+`due`；
   `due` 过期 → block。允许清单只保留既有 V5 例外（`checklist.py:442/461`、`portability.py:107`）。
5. 组件边界反例：每个 `components[]` 必须有非空 `rejects[]`（`E_ARCH_BOUNDARY_MISSING`）。

### 3. `ARCH-0001` rev20

- 从 rev19 块**原样继承** `components/layers/modules/technology/build_buy/adrs/forbidden_edges/ceilings` 等，
  只做「补新字段 + 升 `@4` + `revision: 20`」；不许删组件/层/模块，不许改语义。
- 内容如实上提（不许编）：
  - `modules[].status`：8 个无源码的标 `planned`（`target_state` 里点名，对应正文 §2.2/§2.3）；
    其余标 `existing`；**补齐 9 个漏映射文件**到合适组件/层（按正文职责，不确定就写进 `report.md` 的「判断依据」）；
  - `target_state`：正文 §2.2/§2.3 的 M3/M7 计划模块；
  - `gaps`：正文 §3 的 V1–V12 + §12 的 G-2（检查器接线）+ CheckContext 迁移未做；owner 写 `supervisor`，
    `retire_at` 用正文已写的里程碑（别再新造日期）；
  - `migrations`：正文 §5 的 T1–T5 切片；
  - `components[].rejects`：每个组件一条「会被它拒绝的坏图/坏改动」；
  - `drivers[].calibrated`：正文写「未实测」的标 `false`（只告警）；
  - `current_state[].evidence[].kind`：按证据真实类型填。
- `confirmation` 一律**不写**（签字由督导做）。
- 顶部 prose 补「rev20 变更说明」：引本轮裁决、`@3→@4` 新增了什么、哪些门接线了、
  哪些仍靠 V 允许清单（给到期），以及「42 是历史分母，现在的完整性判据是文件集差集」。

## 证据（必须真跑，落盘到 `dispatch/C4/run/`）

- `run/01-arch-check-before.out`：改前 `python -m codist.arch check arch/ARCH-0001.md`（现状）。
- `run/02-gate-probes.out`：**逐门**坏输入探针（临时根，不入库）：每门一行 `<门名>: exit=<n> findings=<codes>`。
  探针必须是 `@4` 合法块的**单字段**变形（schema 对、字段错），不许塞未定义字段。
- `run/03-arch-check-after.out`：改后 `arch check arch/ARCH-0001.md`（唯一允许的残留是
  `E_PLACEHOLDER_MISSING`/评审未落盘类；出现别的码就是没做完）。
- `run/04-target-tests.out`：`python -m unittest tests.test_arch_schema tests.test_arch_schema_versions tests.test_arch_evidence tests.test_arch_drivers tests.test_arch_layers tests.test_arch_layers_declared tests.test_arch_register tests.test_arch_models_declared` + 你新增/改动模块。
- `run/05-clock-scan.out`：允许清单内通过 + 清单外新增被拒 + 过期被拒。
- `run/06-module-completeness.out`：全覆盖通过 + 删一条仍有同组件兄弟的映射被拒 + 映射到不存在文件被拒 + `planned` 无 target 背书被拒。
- `run/07-pair-through-entry.out`：**成对测试走生产入口**：同一完整块分别删 `drivers[].priority`、
  删 `conflict_rule`，对 `arch_register.check_file` 与 `register_file` 断言同码、且 `register_file`
  不产生 `arch.registered` 事件。

## 测试与夹具要求

- `tests/arch_support.py` 的 `arch_block()` 升 `@4` 并补齐新必填，让既有夹具继续合法；
  需要 `@3` 块的测试显式用老构造。
- `tests/test_arch_register.py:35` 的夹具驱动只有 `id`，接线后会红：补齐 `priority/scenario/budget/calibrated`。
- `tests/test_arch_schema_versions.py` 扩：`@3` 只读可读、`@4` 各必填缺失各自拒、`@5` 拒。
- 既有断言不许删；只许新增或修正因 schema 升级而过期的夹具。

## 收据

- `dispatch/C4/receipt.md`：表覆盖「AC 分句 → 门 → 代码位置 → 测试/探针证据」；
  再列「本轮明确不做的分句」及理由（AC-104.3 CheckContext 全量迁移 → `gaps` + ratchet，owner 与到期）。
- `dispatch/C4/report.md`：`STATUS: done|blocked`，列退出码、`arch_hash`（`arch_schema.content_digest`）、
  `arch/ARCH-0001.md` 字节数与 sha256、组件数/模块数（existing/planned 各多少）/新门清单。

## 硬规矩

- 只许写：`src/codist/arch_*.py`、`src/codist/check_context.py`、`src/codist/drawing_codes.py`（如需新码文案）、
  `arch/ARCH-0001.md`、`arch/ratchet.json`、`arch/clock-allowlist.json`、`tests/` 里 ARCH 相关夹具与测试、
  `dispatch/C4/**`。**不要**写 `confirmation`。
- 不许写：`ledger/`、`prd/`、`reviews/`、`drawings/`、`docs/PROGRESS.md`、`docs/TODO.md`、其它 `arch/` 产物。
- 不许 Git 写；不许跑全量套件；不许 `arch register`/`arch rebuild`（注册由督导做）；不许自己起 codex 评审。
- 不许为了变绿删判据、放宽断言、把未验写成已验；某条确实做不到就写 `dispatch/C4/blocked.md`。
