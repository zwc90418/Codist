STATUS: blocked

DRW-0008 rev5 草稿已写入。十条分句重跑为 **9 closed / 1 open**。唯一验收开口是 AC-104.3（`G-3`，owner=supervisor，retire_at=M3，V5 原 M2 期限已过）。本轮在图纸的 `must_not` 和 `done_when.fail` 明示禁止把静态时钟扫描或 builder 单测算成注入证据。

## 十条分句重跑

| 分句 | 门禁实测 | 命令与原始退出码 | 判定 |
|---|---|---|---|
| AC-101.5 | 两次 JSON 校验退出 `0`，stdout 逐字节相同。 | `run/08-r3-targets.out:2` | closed |
| AC-102.1 | 缺证据、假路径、缺差距及缺退役期限四种输入分别退出 `2`。 | `run/08-r3-targets.out:11` | closed |
| AC-102.3 | 用计划支撑现状断言退出 `2`，报 `E_ARCH_PLAN_ONLY_CLAIM`。 | `run/08-r3-targets.out:11` | closed |
| AC-103.2 | 缺优先级或冲突规则分别退出 `2`。 | `run/08-r3-targets.out:11` | closed |
| AC-103.3 | 未校准预算退出 `0`，`W_ARCH_BUDGET_UNCALIBRATED` 留在 `warnings`。 | `run/08-r3-targets.out:19` | closed |
| AC-103.4 | 新增墙钟调用、到期或无效例外退出 `2`，报 `E_ARCH_CLOCK_READ`。 | `run/08-r3-targets.out:27` | closed |
| AC-104.1 | 共享入口拒漏映射、缺文件、虚假规划及重复映射，按当前源码集核对。 | `run/08-r3-targets.out:36` | closed |
| AC-104.4 | 未自报且不在允许清单中的源码边退出 `2`，报 `E_ARCH_LAYER_IMPORT` 并定位行号。 | `run/08-r3-targets.out:45` | closed |
| AC-104.5 | 删除组件 `rejects` 后退出 `2`，报 `E_ARCH_BOUNDARY_MISSING`。 | `run/08-r3-targets.out:11` | closed |
| AC-104.3 | 真实 CLI 调用 `arch_evidence.check(block, root)` 仍退出 `0`。探针记录 `ctx_injected=False`。 | `run/08-r3-targets.out:188` | open · G-3 |

门禁的代码定位及子命令退出码见 `run/03-audit-matrix.out:28`。退出码 `0` 的 unittest 负例断言了相应的生产拒绝。

## rev5 变更

- 图纸由 `@5` rev4 迁到 `@7` rev5。图纸与任务 traces 钉 PRD rev33，`architecture.arch` 钉 ARCH rev20。范围仍为 REQ-82..85 / AC-101..104，保留 T01–T05 与依赖关系。旧版签名从候选稿移除。
- EP-01 保留实际 ARCH 检查命令。把历史接线中的统一坏夹具换为定向负例，并更新属主顺序和既有交付物声明。局部接线的 `service → io` 对应 ARCH 允许清单已有的证据与时钟边（`arch/layers-allowlist.json:4`）。候选图撤下已移交的 drawing 模块声明及相应移交项，避免把 CheckContext 接线写成当前可达。
- 各步保留可复跑命令与期望退出码，`done_when.receipts` 指向本轮实跑。14 条不同的定向命令全部匹配期望退出码，涵盖 11 条接线负例。PRD 指定的 `tests.test_arch_register` 整模块仍为必跑步骤，其中的注册和 rebuild 用例留待督导。见 `run/09-r3-contract.out:8` 与 `run/09-r3-contract.out:137`。

## List 门槛

`python -m codist.drawing check drawings/DRW-0008.md --stage list` 退出 **2**。`run/10-r3-check-list.out:1` 记录三个阻塞，均需由督导按现行门禁处理。

- `E_DRY_RUN_OPEN`。正式收据 `dispatch/DRW-0008/dry-run.md` 仍对应旧稿，需追加 rev5 干跑与处置。
- `E_IMPACT_HOLD`。PRD rev33 × ARCH rev20 为 major，需对 `drawing_register` 阻塞点完成授权处置。
- `E_PLACEHOLDER_MISSING`。由有权角色为 rev5 落评审占位或评审记录。

`propose(continue)`。请督导处理这三个门槛后续跑 list，并执行其余验收。AC-104.3 继续按 `G-3` 挂账。
