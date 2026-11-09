# M5B / rev29 输入清单（R0 产出，2026-11-09）

> 这是 R1 的输入，不是 PRD。编号、措辞、AC 都还可在 R1 调整；`#02` 已定走 A（扩 REQ-115）。
> **R1 第二轮已按 codex 评审改为 7 条（REQ-117…123 / AC-142…148），`#09` 常量权威延 M6。**
> 本文件保留 R0 原稿作为历史；现行清单见 `dispatch/M5B/PLAN.md` §1/§4 与 PRD rev29。
> 探针结果见 `dispatch/M5B/probe/report.md`（只读测量，非评审结论）。

## 1 探针结论（15 张已注册图）

| 判据 | 实测 | 结论 |
|---|---|---|
| 03 步骤 `do/intent/expect` | 418 步，**0** 步有这三键 | 回溯适用会让 15 张图全失效 → `drawing@7` 生效点必须只打新图 |
| 05 交付物生产索引 | 355 个交付物，**332** 个无 `produces`/`infrastructure` | 只能对新图强制，旧图登记豁免 |
| 07 引用后建文件 | 31 处步骤引用无 `created` 覆盖（0001/0002/0004/0011/0012） | 判据要把 `authority_of`/`infrastructure` 也算生产者，否则误报既有模块 |
| 10 测试/夹具生产者 | 0 处（启发式口径） | 以 R2 判据实现为准 |
| 11 入口→端口 | 7 个入口没有从它出发的 wiring 边（0002×3、0003、0004、0012×2） | 判据按路径判，不按边数 |
| 12 触发器 | 3 个任务的 `touches` 含非闭集词 | 新图强制 |
| 判据漏水 | 0 处 `authority_of` 指向未声明模块 | 当前图未触发；仍是真口子，R2 一并修 |
| 02 command/manual | 140 AC：command 97 / manual 31 / file 3 / cases 9 | 「一条命令是否承载两判据」要判据落地后才能量 |

## 2 rev29 需求清单（9 条新 REQ + 1 条扩写）

编号从 **REQ-117** 起，AC 从 **AC-141** 起；每条 AC 用 `cases`，c1 起编号。

| 编号 | 候选 | statement 草稿（R1 定稿时润色） | 契约 | 与现有 REQ 的分工 |
|---|---|---|---|---|
| **REQ-115 扩写** | 02 | 追加：要表达「合法通过 + 非法拒绝」两个判据时不得用单条命令；`command` 只承载单条只读判据；`manual` 必须写为什么机器判不了、谁判、何时判（到期） | `prd@3` | AC-141 新增 2 条 case；REQ-115 原文不动，只追加 |
| REQ-117 | 03 | 每个施工步骤必须写 `do`/`intent(red|green)`/`expect`；只写 `run` 的步骤不算施工步骤；负例的 `expect` 必须指向一条真实调用边 | `drawing@7` | 与 REQ-42（字段级 intent）分工：42 管字段，117 管步骤 |
| REQ-118 | 04 | 每个 ARCH 组件必须带 `req_refs`；组件→REQ 覆盖可机判；某 REQ 不被任何组件承载时报 **warning** 并点名 | `arch@4` | 新；与 REQ-92（技术选型）无关 |
| REQ-119 | 05 | 每个交付物必须有生产索引：`produces` 或 `infrastructure{owner,reason}` 二者必居其一，且指向真实路径；只有文件覆盖没有能力索引不算通过 | `drawing@7` | 与 REQ-71（DAG 六件事）分工：71 判关系，119 判文件级索引 |
| REQ-120 | 07 | 任一步骤引用的模块/测试/夹具必须由不晚于该任务的 `created` 覆盖；安装/脚手架/依赖落地排在首次 import 之前；引用不到任何任务的同样拒 | `drawing@7` | 扩现有 `E_STEP_USES_LATER_ENTRYPOINT` 的范围 |
| REQ-121 | 08 | 图纸的技术选型必须是 ARCH `technology`/`build_buy` 的子集；出现未登记的库或方案即拒；同一能力两种实现并存拒 | `drawing@7` | 与 REQ-92（ARCH 选型必填）分工：92 管 ARCH，121 管图纸子集 |
| REQ-122 | 09 | 同一常量在 PRD/ARCH/图纸中只有一个权威取值；两处不一致即拒并点名两处与取值；新常量先登记再引用 | `drawing@7` | 新；与 R4（AGENTS 纪律）同源，落成可执行判据 |
| REQ-123 | 10 | 被引用的测试方法/夹具类/测试文件必须由某任务 `created` 覆盖；「后续任务补齐」不算；与入口生产者同一套（声明、覆盖、两向都查） | `drawing@7` | 与 REQ-113 分工：113 管入口模块，123 管测试/夹具 |
| REQ-124 | 11 | wiring 必须给出每个入口到它实际使用的端口/适配器的路径；路径不存在即拒并点名缺哪条边；多入口共用一条边不算各有路径 | `drawing@7` | 与 REQ-58/59（属主/宿主自检）分工：124 判可达性 |
| REQ-125 | 12 | 任务的 `touches` 必须反映实际改动的文件类型与层；照抄同一组机制、把模块名当触发器都不算如实；判定不了就拒 | `drawing@7` | 与 REQ-61（声明闭集）分工：61 判闭集，125 判如实 |

## 3 `#02` 的落法（A）

- 改 **REQ-115 statement**（追加两句）+ 新增 **AC-141**（2 条 case：单命令双判据被拒、manual 缺 why/判定者/到期被拒），**不改 AC-139**。
- 代价：REQ-115 的 acceptance 变 → `prd_revision scan` 会判 **DRW-0016 失效**（它的 scope 含 REQ-115）。
- **实现归 M6**：REQ-115 在 plan 里属 M6，M5B 的图不能认领它；AC-141 的校验随 DRW-0016 重建落地。
  rev29 只注册规范。
- 处置（按操作员「M6 的图要动、现阶段不施工」）：**不现在重钉**；R1 落一份授权特例记录
  `dispatch/M5B/waivers/DRW-0016-stale.md`（`operator@2026-11-09:authorize-DRW-0016-stale-until-M6`），
  M6 重建 DRW-0016 时一并重钉。十道门仍应全绿；`prd_revision scan` 的这 1 条 finding 如实报告，不藏。
- 若 R1 发现其它图纸也被判 stale（预期没有），暂停并回报，不自行扩大豁免。

## 4 判据漏水定级（T0.4）

| 口子 | 定级 | 处置 |
|---|---|---|
| `drawing_relations._command_signature` 只取「模块 + 首个非旗标 token」 | **bug**（现有判据误报；DRW-0016 的 `resolution_by` 就是被它逼出来的） | R2 图 A 修，补正反例：同模块不同子命令不折叠、后置入口仍被抓 |
| `authority_of` 指向本图未声明模块不报码 | **bug**（绕 `E_ARCH_MODULE_UNKNOWN`/`E_MODULE_UNREACHABLE`；当前 15 图 0 命中） | R2 图 B 修，复用现有码，补反例 |
| `docs/DRAWING-CODES.md` 的 `invoke` 示例写 `[--resign] FILE` 占位符，校验器按逐参数匹配 | **文档口径** | R2 顺手改为「invoke 必须是一条真实可跑的具体命令」 |

## 5 TODO / 评审债对账（T0.3）

- `prd confirm`：CLI 实测存在（`--by`/`--authorized-by`/`--at`/`--resign`），REQ-105/AC-129 已由 DRW-0015 实现。
  TODO 里「prd confirm 辅助命令」一条应勾掉；勾之前补一次幂等实跑（临时根，不动真实 PRD）。
- 评审债 **18 条** = 15 图 + ARCH rev3/rev4 + PRD rev19。按 `#06`（评审必须早于注册）：
  **已注册版本的补审永远不能回溯放行**；它们只能留作历史债，或在 M6/M7 重建新 revision 时先评审后注册。
  M6 的评审器只负责「不再产生新债」，不承诺清零这 18 条。
- `.tmp-prd-bump/` 是 11-04 的 gitignored 残留（0 个 tracked 文件），可删；等操作员点头。

## 6 契约版本与生效点（T0.5）

| 制品 | rev29 后 | 生效点 |
|---|---|---|
| PRD | `prd@3` | rev29 起的新 AC 必须合 cases/manual 三要素；rev28 及以前按 @2 校验 |
| 图纸 | `drawing@7` | 新注册/新 revision；15 张 @6 图只读兼容，不回溯 |
| ARCH | `arch@4` | ARCH rev15 起；rev14 及以前只读 |

## 7 R1 步骤（督导，不派工）

1. 改 PRD：REQ-115 追加 + AC-141 + REQ-117…125 + AC-142…150；`projection` 与 `confirmation` 用 `prd confirm` 重算。
2. 改 ARCH：rev15（`arch@4`），13 组件补 `req_refs`，覆盖 REQ-01…125；写影响记录 `arch/impacts/PRD-0001.rev29__ARCH-0001.rev15.json`。
3. 改 plan：rev20，新增 M5B（REQ-117…125 + REQ-115），M6 `after` 改 `["M5B"]`。
4. 独立评审（codex gpt-6-astra/high）记录 `reviews/PRD-0001.rev29.review.json`，`at` 早于注册。
5. 注册：`prd register` → `arch register` → `milestones confirm --now`。
6. 跑十道门 + 全量；`prd_revision scan` 的 DRW-0016 finding 按 §3 记录豁免。
7. 更新 TODO：勾掉 `prd confirm` 条，登记 M5B 与本轮结论。

## 8 待操作员确认（不阻塞 R0 收尾）

1. REQ 编号 117 起、AC 141 起可以吗。
2. 9 条新 REQ 的「与现有 REQ 分工」措辞有异议的，R1 前告诉我。
3. `.tmp-prd-bump/` 删不删。
