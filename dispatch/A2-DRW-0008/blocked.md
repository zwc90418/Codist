# DRW-0008 rev5：第二轮阻塞

`propose(repair)`：先补 REQ-85 / AC-104.4 的源码越层增量门，再继续 `@7` 迁移。seq281 授权升版，不授权本 worker 修改生产代码，也不豁免此分句。图纸与原 dry-run 保持原样。

- 规则：`prd/PRD-0001.md:2963` 要求「allowlist 外新增违反拒」。`arch/ARCH-0001.md:348` 禁止 domain → cli；`arch/ARCH-0001.md:2451` 的 `G-ARCH-LAYER-SCAN`（`supervisor` / `M3`）明确说明现门只拦候选自报项，不比对真实源码越层。
- 入口：`src/codist/arch_register.py:219` 是 `check` / `register` 共享语义门，`:232` 仅在 `violations` 非空时报 `E_ARCH_RATCHET_NEW`。`src/codist/arch_layers.py:142` 只校验自报项形状。`src/codist/arch_clock.py:110` 的时钟允许清单不是层依赖允许清单。
- 实测：`python -m dispatch.A2-DRW-0008.tools.probe_layer_gate` 在隔离根走真实 `python -m codist.arch check`。合法 cli → domain 退 0；只改变源码，新加未登记的 domain → cli，ARCH 字节不变，仍退 0 且无 finding；同一坏源码加 `violations` 自报才退 2，报 `E_ARCH_RATCHET_NEW /violations`。见 `run/05-layer-gate.out`。这不能写成 AC-104.4 的拒绝证据。
- 恢复条件：督导授权并派工，在 ARCH 的共享生产入口比对源码导入、层合同与已确认的 V1–V12 基线。用同一夹具锁住「合法边放行、登记的存量例外按其限期处理、未自报的清单外新增边拒绝并定位源码」，再按确认后的 pin 续做图纸证据。不把 `G-ARCH-LAYER-SCAN` 或自报门当作已验。
- 单独挂账：AC-104.3 的 CheckContext 注入仍是限期允许清单例外与 `G-3`（`supervisor` / `M3`），V5 原 M2 已逾期。时钟扫描和 ctx builder 测试都不是注入通过；续修图纸时仍须在 `done_when.fail` / `must_not` 点名。

## 第一轮记录（历史）

`propose(repair)`：先授权补齐生产门禁，再继续 `@7` 迁移。seq281 授权升版和重钉，本轮禁止改 `src/`。未改图纸、未追加 rev5 dry-run、未放宽验收。

下表 CLI 观察均在独立临时根调用 `codist.arch check --json`，复跑命令和实测退出码见 `run/04-audit-probe.out`。注册也调用相同的 `check_block`（`src/codist/arch_register.py:380`）；未运行注册来产生这些结果。

| REQ / AC 分句 | 现有生产行为与缺口 |
|---|---|
| REQ-83 / AC-102.1：无差距各自拒 | `no_gap`：有目标与退役切片、无差距，退出 0、无 finding。ARCH schema 和语义门都不检查差距。 |
| REQ-83 / AC-102.1：无退役日期各自拒 | `no_retirement_date`：有差距、有迁移切片但无退役日期，退出 0、无 finding。缺退役日期的门禁未实现。 |
| REQ-83 / AC-102.3：只读计划写出的现状被拒 | `plan_only`：仅引用存在且行号合法的未来计划，退出 0、无 finding。`arch_evidence.check` 不区分计划和现状证据。 |
| REQ-84 / AC-103.2：无优先级／冲突规则拒 | 直接调用 `arch_drivers.check` 分别命中 `E_ARCH_DRIVER` / `E_ARCH_CONFLICT_RULE`；相同坏块经 `arch check` 都退出 0。驱动检查未接入共享语义门。 |
| REQ-84 / AC-103.3：预算只告警 | `uncalibrated_budget`：CLI 和直接检查都没有告警；空预算的直接检查返回 `E_ARCH_BUDGET`（`block`），是格式拒绝，不是未校准预算的告警。 |
| REQ-84 / AC-103.4：检查器调用系统时钟被拒 | `system_clock_checker`：映射含 `date.today()` 的检查器仍退出 0。`stable_view(today=...)` 自身不读墙钟，但没有对新检查器读取墙钟的拒绝门。 |
| REQ-85 / AC-104.1：42/42 映射 | 有逐行唯一性、组件和层合法性检查；没有对 42 项历史模块清单的完整性判定。空映射仍通过 `arch_model.check` 和 CLI。历史正文有 42 项映射，不代表漏项会拒。 |
| REQ-85 / AC-104.3：检查器拿 ctx | `check_context.build` 只构造字典，未被生产检查器调用；`drawing_checks.run_checks` 仍接收 `root`，ARCH 证据检查仍直接读盘（已知例外 V12）。没有统一注入上下文的生产接线。 |
| REQ-85 / AC-104.4：allowlist 外新增违反拒 | `new_violation_with_owner_due`：带 owner/due 的新违反退出 0；`arch_layers._check_violations` 只查形状，不对 V1–V12 允许清单比较增量。 |
| REQ-85 / AC-104.5：缺组件边界反例拒 | `no_component_boundary_negative` 退出 0；对照 `empty_layer_rejects` 退出 2，命中 `E_ARCH_LAYER_DEFINITION /layers/0/rejects`。现有拒绝是逐层反例声明，不是 REQ-85 的逐组件边界行为反例。 |

**恢复条件**：由督导确认生产改动授权及归属，针对上述隔离夹具先收红，再补门禁并收绿；确认历史 42 项的冻结清单后继续迁移。若决定保留延期，须按需求治理另行处理，不能在本轮删掉或标绿。
