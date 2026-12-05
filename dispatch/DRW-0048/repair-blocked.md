STATUS: blocked

# DRW-0048 rev2：同图任务写权冲突

| 对象 | 复核结果 |
|---|---|
| 上游版本 | `prd check`、`arch check`、`milestones check --now 2026-11-29T23:20:03+08:00` 均退出 0。机器块与已验证账本确认 PRD rev50（seq 1299）、ARCH rev51（seq 1301）、plan rev34（seq 1302）；计划正文摘要与确认事件一致。 |
| rev1 基线 | `py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` 退出 2，唯一发现 `E_DECISION_MISSING /prd`（PRD rev48）。系统 `py.exe` 返回 112，复核时在当前 PowerShell 进程将 `py` 指向已安装的 Python 3.12.9，未改系统配置。 |
| 阻塞一：`src/codist/ledger_shapes.py` | T01 要写 `grant.recorded.scope`，T02 要写 `drawing.closed.basis`，T03 还需由该文件校验显式 `block_code_table`。在 rev1 副本上内存试算，`ownership.check_registration` 报 `E_OWNER_DUPLICATE /architecture/modules/ledger_shapes`；`owner_of` 也拒绝三任务声明同一模块。 |
| 阻塞二：`src/codist/worker.py` | T03 原有重派路由写权；T04 要改真实 `worker run` 的预检调用点。内存试算中 `owner_of` 报 `E_OWNER_DUPLICATE`（T03/T04）；已有移交只指定 T03，不为 T04 授权。 |
| 同一轮需处理的禁区 | T03 要写 `src/codist/supervisor_judge.py`，但 rev1 的 `forbidden` 包含 `src/codist/supervisor*.py`。若继续，需将图内例外精确限定到该文件，并保留其他督导文件禁写。 |

`handover_map` 每模块只取一个生效目标；追加 T01/T02/T03 的移交后只取 T03，不能按 `depends_on` 轮转写权。改用 `declarations.writes` 或无对应属主的 `modified` 均报 `E_SCOPE_DECL_INVALID`，不能替代模块写权。见 `src/codist/ownership.py:149`、`src/codist/ownership.py:576`、`src/codist/ownership.py:850`。

**下一步（督导裁决）**：给 `ledger_shapes.py` 和 `worker.py` 各指定一个写入任务，把同文件的修改步骤归并到对应属主；其余任务保留原有 case，按依赖消费并严格验证，不通过别名、重复移交或降低验收绕过门禁。同时明确 `AC-227/c2` 中 REQ-184 联动验收的承接图：本图不能以授权过期的 `list` 断言替代该项。`dispatch/M9/historical-close/manifest.json` 当前不存在；继续时应明确 21 项清单及一次操作员授权的交付责任，不以夹具冒充历史关闭。

按阻塞分支停止：没有改图纸、干跑或占位，没有注册、运行自评审或执行 Git 写操作；本轮唯一新增为本报告。

## B2 复核：没有可升版的已注册 rev1

**STATUS: blocked** — `DRW-0048` 文档是 rev1 草案，不是已注册 rev1。`drawings/REGISTRY.json` 无此图条目，`Ledger.verified_events()` 中也无此图的 `drawing.validated` 或其他图级事件。核到 seq 1302，PRD rev50（seq 1299）、ARCH rev51（seq 1301）、plan rev34（seq 1302，摘要与 `docs/plan.milestones.json` 一致）；`prd check`、`arch check`、`milestones check --now <当前时间>` 均退出 0。

### 命令与实测

在 PowerShell 设置 `PYTHONPATH` 指向本仓 `src`、`PYTHONIOENCODING=utf-8` 后运行 `py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md`。系统 `py.exe` 找不到解释器，本进程将 `py` 指向已安装的 Python 3.12.9，未改系统配置。rev2 试稿退出 **2**：

| 发现 | 证据与处置 |
|---|---|
| `E_REVISION_NOT_MONOTONIC /revision` | 「首次校验必须是 revision 1」：`src/codist/drawing_schema.py:721`。禁注册的本轮无法同时满足首次注册版本规则与 rev2 要求。 |
| `E_ALIGNMENT_REQUIRED /revision` | 缺可信上一版注册文档，不能证明未改动影响锥覆盖条款：`src/codist/alignment.py:254`。不能用工作树 rev1 草案代替注册快照。 |
| `E_DECISION_MISSING /prd` | 预期的 PRD rev50 独立评审门。 |
| `E_DRY_RUN_OPEN`、`E_PLACEHOLDER_MISSING` | 试稿未重签干跑、未生成占位；重签和占位不能消除版本阻塞。 |
| `E_ENTRY_CROSS_AUTHORITY /architecture/entrypoints/2` | EP-03 的验收穿过 T04 的 `worker#main`；续做须用 `resolution_by` 明确 T03/T04 的接线归属，不能把 `worker.py` 写权退回给 T03。 |
| `W_WIRING_NEGATIVE_REUSED`、`E_FIELD_OUT_OF_RANGE` | 续做须分别证明 doctor 与实际 worker 的负例，并把 T02/C-07 的机器 `assert` 压到 300 字以内（完整操作留在 `steps.do`）。 |

### 六条裁决试落点（试稿已撤回）

| 裁决 | 试落字段／续做边界 |
|---|---|
| 1 | `architecture.modules`、`handover`、T01 的 `declarations.modified` / `authority_of` / `deliverables`：T01 独占 `ledger_shapes.py`，登记 `scope`、`basis`、`block_code_table` 三个可选字段；T02 C-04、T03 C-03 只读复验。 |
| 2 | `handover.worker → T04`；T04 独占 `worker.py` 的预检、配置与清单读取；T03 两个代码文件与 `dispatch/M9/redispatch-list.json`。T04 先验清单夹具，T03 后用真实清单验端到端，避免循环依赖。 |
| 3 | `forbidden` 枚举其余 `supervisor*.py`，只在 `architecture.modules` 和 T03 的 `declarations.modified` 放行 `supervisor_judge.py`。 |
| 4 | T02 的 `declarations.modified` / `created` / `deliverables` 与 C-07：`drawing.py`、`closure.py` 和 21 图清单；逐图按同一真实 `historical_close@1` 授权调用 `drawing close --basis ... --capability-ref ...`，清单、事件与报告一致；这不是授权，也未执行。 |
| 5 | T01 的 `expected[X-02]`、`steps[C-02]`：换成 REQ-201 各拒绝例。**另需督导裁定**：已注册 PRD rev50 的 `AC-227/c2` criterion 仍要求 REQ-184 联动，而且命令名为 `test_expiry_listed_and_allocation_invalid`；不能把保留旧命令当成该联动已经验收。 |
| 6 | 顶层 `revision` / `prd`、`architecture.arch`、各任务 `traces.prd` / `prerequisite`，`W-05.negative` 对应 `AC-216/c5` 精确拒绝码，另立 `@2` 正例 `AC-216/c3`。试稿 `drawing_hash` 为 `34ee9087eac8e30c0b238761ba90111214abdc4a7e0448b551ac1853e9b186e0`，由校验器与独立 canonical JSON + SHA-256 复算相同；不是现行稿收据。 |

**下一步**：请督导授权将修复保留为**首次注册候选 rev1**，重钉 PRD rev50 / ARCH rev51 / plan rev34，并明确 AC-227/c2 与 REQ-184 的上游对齐。若坚持 rev2，须先取得真实、合法的 rev1 注册事实及可信快照，不能补造注册表或账本事件。

本轮撤回的仅是自己试画的图纸；未修改干跑、未生成占位、未写实现、未注册、未自评审、未执行 Git 写操作。开工前已有工作区改动全部保留；本轮唯一改动为本阻塞报告。

复原后同一 `drawing check --stage list` 再跑仍退出 **2**，仅报原 rev48 的 `E_DECISION_MISSING /prd`。`git status --porcelain` 对四个候选交付路径无输出；阻塞报告保留为 `?? dispatch/DRW-0048/repair-blocked.md`。全局状态快照从 309 变为 310 行，排除并发新增的 `?? dispatch/M10/PRD51/` 后，逐行状态的 SHA-256 与试画前一致；未触碰并发路径。

## B3：rev1 图纸与干跑已修，PRD rev51 评审门阻塞

**STATUS: blocked** — `reviews/PRD-0001.rev51.review.json` 已落盘，结论 `pass-with-notes`，但两条 P2 `P2-5d9cb60493670b26`、`P2-469a6ea21b915ada` 没有注册门可解析的 `owner` 与 `due`。这不是预期可容忍的 `E_DECISION_MISSING /prd`。由有权的评审负责人为两个 finding 补结构化 `owner` 与合法 `due`，然后重跑下列 `drawing check`；正文中已写的责任人与到期说明不能替代机器字段。本轮未改该评审记录。

### 五条裁决落点

| 裁决 | 机器落点 |
|---|---|
| 1 | `architecture.modules/ledger_shapes`、`handover → T01`、T01 `authority_of`/D-03/C-01/C-08、W-07：登记并深验 `scope`、`basis`、`block_code_table`。T02 C-04、T03 C-03/C-05 只读复验。 |
| 2 | `worker → T04`，T04 `authority_of`/D-03/C-02/C-03；EP-03 `resolution_by=[T04]`。T03 代码写集仅 `flow_model.py` 与 `supervisor_judge.py`，D-04 交 `dispatch/M9/redispatch-list.json`；T04 先用夹具，T03 再用真实清单验证，依赖无环。 |
| 3 | `forbidden` 枚举现存 14 个其余督导模块，仅 `supervisor_judge.py` 进入 T03 写集，W-09 走实际声明符号。 |
| 4 | T02 `drawing.py` + `closure.py`、D-04 `dispatch/M9/historical-close/manifest.json`、C-07 / `AC-212/c7`：一次真实授权绑定 21 图，逐项核对关闭事件和报告；未在本轮执行历史关图。 |
| 5 | T01 C-02 / `AC-227/c2` 指向 `tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid`，验撤销前通过、撤销后同一未结算分配被真实 REQ-184 读侧拒绝；过期标记另验。 |

### 三项评审修补

| 项 | 落点 |
|---|---|
| 账本兼容与历史关图 | T01 C-01/C-06/C-08、T02 C-01/C-04/C-06/C-07：旧必填键与历史读取不变，只按被撤事件 seq 定位；后两类关图不计 `verified`，不扩大 REQ-73/AC-92 例外。 |
| 显式重派与第九码 | T03 C-01–C-05、W-03/W-05/W-09：`BLOCK_NO_ROUTE`；W-05 负例走 `AC-216/c5`，拒绝码只认 `E_FIELD_OUT_OF_RANGE`；正例由 `e2e` 单独调用 `AC-216/c3`。 |
| 真实派工预检与干跑时间 | T04 C-02/C-03/C-05、W-04/W-06 分开验证 doctor 和真实 worker；运行时行限、未起子进程/未扣次数、成功时仓外 TEMP/TMP 均有明确断言。干跑取真实墙钟、逐条处置；按工具重生成 rev1 占位。 |

### 复核与下一步

- 已验证账本事实为 PRD rev51 / seq 1304、ARCH rev52 / seq 1306、plan rev35 / seq 1307；`prd check`、`arch check`、`milestones check --root . --now <当前时间>` 均退出 0。`DRW-0048` 不在图纸注册表或已验证账本。机器块只保留 rev1，PRD/ARCH 钉住上游摘要；`drawing@7` 无独立 plan 版本字段，保留 `milestone_confirmed(M10A)` 并以 plan rev35 的确认事实核对。按本轮只改机器块的范围，未改正文旧版说明。
- `py -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` 退出 **2**，仅 `E_FIELD_MISSING /findings`；其余发现为 0。另逐条复核 21 个 PRD case、4 个入口与 9 条 wiring；交付声明不是测试通过收据。
- `drawing_hash: c9b986559bb1eb06fc5c32fe43381ae03c6de7be1f385c941482ae54b1fffaec`，干跑 `at: 2026-11-29T23:53:55.107+08:00`，晚于上游确认、未发生本图注册。校验器哈希、独立 canonical JSON + SHA-256 复算、干跑与占位逐字相同，4 项缺口逐项有处置。旧签名已从候选稿撤下；上游评审门修复后，由督导或操作员按本稿哈希和实际时刻签字，不用旧签或倒填。
- `git status --porcelain`：本轮改 `drawings/DRW-0048.md`、`dispatch/DRW-0048/dry-run.md`、`reviews/DRW-0048.rev1.placeholder.json`，收尾落本阻塞报告（进场已是未跟踪文件），不写成功的 `repair-report.md`。扣掉本轮三个制品及并发新增的上游评审，原 322 行状态清单的 SHA-256 与开工前一致；未改其它路径、未写实现、未注册、未自评审、未写 Git。
