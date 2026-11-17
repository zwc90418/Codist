# DRW-0003：M2 收口器（里程碑收口事件、三层判据与冻结门）

> 机器块当前是 `codist/drawing@7` / rev17（2026-11-17 A①-6：修 4 P1 + 4 P2、迁 `@7`、重钉 PRD rev33 / ARCH rev19）。
> entry 是 `REQ-56` / `AC-72`；本图只收这两条，`REQ-73` / `AC-92` 归 DRW-0004，不在本图 `scope` 内。
> rev1（seq 72）、rev2（seq 73）、rev3（seq 74）已注册；`@3` 自举与图级收口归 DRW-0004。
> **rev4（2026-11-02，施工期）**：加 `architecture.ceilings.ratchet_exceptions`（`src/codist/closure.py`
> 超 400 行，owner=supervisor，到期=DRW-0005），任务、scope、wiring 与断言一个字不改。
> **rev5（同日）**：codex 第二轮复核发现 rev4 记的 518 行已随 P1 修复涨到 548，且
> `closure_model.py` 402 行也超 400；rev5 只把例外更新为实际 **548 / 402**，其余不变。
> **rev6（同日）**：第三轮复核又发现例外落后于最终实际（**560 / 418**，P2 修完后不再改这两个文件）；
> rev6 只把例外对齐到最终行数，任务/scope/wiring/断言仍不动。
> **rev7（同日）**：T03 的 codex 复核判“拒绝缺 fix”，fix-only 修改 `closure._print_fix` 与
> `_scope` 的坏 plan 守卫，`closure.py` 变为 **585** 行；rev7 只更新例外行数，其余合同不变。
> **rev8（同日）**：T05 的 `checklist.py` 变为 **478** 行（manual 按里程碑派生），超 400；
> rev8 只把 `checklist.py:478` 加入 `ratchet_exceptions`（owner=supervisor、due=DRW-0005）。
> **rev9（同日）**：T06 的 `prd_revision.py` 变为 **470** 行（公开 `closed_milestones`），超 400；
> rev9 只把 `prd_revision.py:470` 加入例外（owner=supervisor、due=DRW-0005）。
> 理由见 `dispatch/DRW-0003/T02/review.md`：T02 收口器把 CLI 分发、证据复跑（含隔离与输出归一化）、
> 投影写出放在同一入口，拆分要新增未声明的模块并重签本图，不在 T02 的 fix-only 轮里做；
> 按 R1 登记 owner 与到期日，DRW-0005 的“变更治理”轮拆分。

> **rev13（2026-11-02，operator 授权）**：T02 的 C-03/C-04 与 T07 的 C-01/C-02 原本是
> `codist.closure check/confirm --milestone M1`——收口执行器复跑自己会把整份证据再跑一遍
> （M1 的 186 条里还有整仓 discover），只能跳过；跳过的命令不能算“已验证”（codex P1）。
> rev13 把它们换成可执行、非自指的收据：隔离夹具的四阶段 e2e、幂等/锁面测试、`ledger verify --full`。
> `operator.override` 见账本 seq 109；任务边界、scope、wiring 与 AC 不变。

## 为什么先做这张图

M1 的交付面已经完成，但“M1 完成了”至今只是一份 `docs/closure/M1.json` 里的 `status: closed`。账本里没有
`milestone.closed` 这类事件，读“已收口集合”的消费者永远读到空集，M2 之后的图也没法靠前置收口判断开工条件。
这一张图把这条链条接通，后面 DRW-0004/0005 才有“前置已收口”这个事实可用。

## 第 1 轮评审的九条 P0（本稿逐条修）

| # | 第 1 轮的 P0 | 本稿怎么修 |
|---|---|---|
| P0-1 | 12 处写 `codist.close`，模块却叫 `closure` | 全文与全部命令统一 `codist.closure`；不造 `close.py` 薄壳 |
| P0-2 | C-03 期望 2 与 C-05 期望 0 是同一条命令 | 拆成 `check`（只判，0/2）与 `confirm`（写事件，0）；幂等用事件数证明，证据不跑自己 |
| P0-3 | “持锁内判据”与“复跑证据”互斥（`E_LEDGER_BUSY`） | 判据与复跑都在账本锁外，只有 append 在锁内；见 T02 的 D-02 |
| P0-4 | L0 第 1 句是 REQ-65 的严格门，且现在必红 | 删掉；L0 只判“里程碑 REQ 被已注册图 scope 覆盖”这一向 |
| P0-5 | 新码 `E_CLOSE_*` 无码表归宿 | 不新增码：收口六种拒绝各指到既有码，重复收口是幂等成功（T03 的判定收据） |
| P0-6 | `milestone.closed` 的 payload 契约缺失 | 写死 `{milestone_id, evidence_digest}`，`validate_payload` 加闭集分支，消费者按 `milestone_id` 读 |
| P0-7 | 移交窗口要关：本图还要 drawing/checklist/drawing_codes/ownership/declarations/prd_revision | DRW-0002 rev17 已一次性交出这 7 个模块的写权（`handover[]` 落在注册产物里） |
| P0-8 | `milestone-not-ready.md` 在 M1 收口后反转 | 归 DRW-0002 rev17/T12：夹具改成自足 root |
| P0-9 | @3 自举死锁 | 本图仍 @2；@3 的升版与自举归 DRW-0004 |

第 1 轮的 P1 里，AC-72 的 `expect_code` 已由 PRD rev14 / REQ-75 接手（归 DRW-0004）；`ac_deferred` 细节在 T02；
manual AC 接线在 T05；冻结注册侧执行点在 T04；C-08（`plan --check` 不稳）从证据里删掉，改成 `ledger verify`。

## 第 2 轮（codex）的八条，本稿怎么处理

| # | 第 2 轮的问题 | 本稿怎么修 |
|---|---|---|
| C2-1 | check 的退出码语义与“未收口退 2 → confirm 直接成功”打架 | 定死：check 只说判据（全绿 0 / 有缺口 2 / 用错 3），与事件写没写无关；confirm 先跑同一份判据，全绿才写，重复写幂等退 0；X-04 与 C-05 都按这个口径 |
| C2-2 | W-02 的负例还拿“scope 里的 REQ 不属于该里程碑”当反例 | 负例改成“摘掉一条 REQ 的覆盖”，覆盖方向只有“里程碑 REQ 被已注册图 scope 覆盖”这一向 |
| C2-3 | T04 指定了未登记的新码，而 T03 又禁止新增码 | 不新增码：冻结用既有 E_MILESTONE_NOT_READY，message 写明“已收口（冻结）”；T03 的收据把这条写清楚 |
| C2-4 | M1 的 C-05 还指着会反转的旧夹具 | DRW-0002 rev18 把夹具的 milestone 改指 M6（前置 M5），rev18 已注册、T12 已执行；路径不变，C-05 不用改 |
| C2-5 | handover 读的是工作树 Markdown，同版改写也能改写权 | T11 补了哈希钉版：机器块的 drawing_hash 必须等于注册表那一条，否则不算已注册（只读已注册产物） |
| C2-6 | docs/closure/M1.json 已在基线里，却声明成 created | 改成 writes（校验器产物，无任务属主） |
| C2-7 | 	ests/test_closure_e2e.py 按模块测试前缀归 closure，T07 的 created 越界 | 改名 	ests/test_contract_closure_e2e.py（不再匹配任何模块前缀），T07 的 created 合法 |
| C2-8 | 本图想同时收 REQ-73 的图级收口，但图级收口要任务终态（M3 才有） | 本图只收 REQ-56 / AC-72（里程碑收口 + 该里程碑冻结）；REQ-73/74/75 与图级收口归 DRW-0004，避免把做不到的事写进合同 |

## 第 3 轮（签后复核）的五条，rev2 怎么修

| # | 第 3 轮的问题 | rev2 的修法 |
|---|---|---|
| C3-1 | check 与 confirm 的合同仍互相矛盾（“未收口退 2 → confirm 写事件”） | 定死一句话：判据全绿时 check 退 0（有没有事件都一样）；有缺口时 check 与 confirm 都退 2 且不写事件；confirm 只在全绿时写，重复写幂等退 0。T02/D-04、T07/D-01、X-04、C-05 四处同步 |
| C3-2 | W-02 的负例方向仍反（把“图 scope 含别的里程碑 REQ”当反例） | 负例改成“摘掉一条 REQ 的覆盖”；must_not 改成“不得要求单图 scope ⊆ 里程碑 REQ 集（反向归属归 REQ-65）” |
| C3-3 | e2e 改名没同步命令：交付物是 	est_contract_closure_e2e.py，C-03 仍跑 	ests.test_closure_e2e | C-03 与 T07 的证据同步改成 	ests.test_contract_closure_e2e |
| C3-4 | M2 的收口证据里塞了对自己的负向检查（check --milestone M2 永远期望 2） | C-05 改成在隔离副本上造固定缺口、由 	ests.test_milestone_close 内部断言退 2；外层命令退 0，不拿本仓 M2 当自己的负例 |
| C3-5 | 哈希钉版仍让工作树漂移改变写权（承接图从 active 集合消失，写权退回旧图） | handover_map 的 active 集合改成**注册表里的图号**（
egistered_ids），工作树内容只影响“这张图自己声明什么”，不影响“它是否已注册”；新增收据 	est_registered_target_survives_worktree_drift |

## 第 4 轮（rev2 的签后复核）遗留两条，rev3 怎么修

| # | 遗留问题 | rev3 的修法 |
|---|---|---|
| C4-1 | T02/D-04 的交付物说明里还留着“check 未收口退 2”，与 X-04/C-05 的新口径打架 | D-04 改成“check 有缺口退 2、判据全绿退 0（与事件无关）；confirm 只在全绿时写、重复写幂等退 0” |
| C4-2 | 工作树漂移仍可能撤销移交（显式传 locks 的调用方不带注册图号） | owner_of 一律用注册表图号做 active 集合（
egistered_ids(root)）；纯内存复现：改 DRW-0003 的标题后，ledger_core 仍是 DRW-0003/T01、drawing 仍是 DRW-0003/T04 |

## 三层判据

- **L0 覆盖闭包**：该里程碑的每条 REQ 被至少一张已注册图的 `scope` 覆盖；每条 AC 被某张图的 `traces.ac_refs`
  引用，且在同一张图里被某个任务认领；判据依赖后续里程碑的 AC 写进 `ac_deferred[]`，决定不做的 REQ 写进
  `deferred[]`——有记录才计入覆盖，且不计为已验证；没有记录即判未覆盖。
- **L1 执行闭包**：任务的 `done_when.evidence` 与每条 AC 的 `verify` 当场复跑，退出码必须等于 `expect_exit`；
  manual AC 必须有人工记录（谁、何时、依据链接）。复跑发生在**账本锁外**。
- **L2 收口**：L0 与 L1 全绿才允许 `confirm` 写事件；事件带 `evidence_digest`，复核方式是重跑并比对 digest，
  不存原始输出。同一证据只收口一次；已收口的里程碑内的图冻结（REQ-73 的机器面在 T04）。

## 边界

- 本图**不判断据内容的对错**，只判“图上声明的证据能不能复跑、覆盖有没有洞”。实现是否正确仍归评审。
- 本图**不实现** `drawing amend`（REQ-38）、预算（REQ-39）、严格门（REQ-64/65）、升版影响面（REQ-66）、
  评估器（REQ-68）、锚点哈希（REQ-70）、产物闭包（REQ-71）、`expect_code`（REQ-75）与重开（REQ-74）：
  它们归 DRW-0004/0005。收口器只消费已注册的事实。
- 本图**不改** M1 的图纸与 AC，也不删 `ac_deferred[]`／`deferred[]` 里的既有条目；它给“M1 已收口”
  补一条可复核的事件，并把 M1 的证据投影成 `docs/closure/M1.json`。

## rev16（A6b：`@6` + ARCH pin + ref rev28，2026-11-05）

本轮把本图升到 `codist/drawing@6`，钉 `ARCH-0001` rev3（`arch_hash=42e3bd4f…`，账本 seq152）：

- **EP-03** 的 `ref{DRW-0001,25,EP-02}` 升到 `ref{DRW-0001,28,EP-02}`：EP-02（`ledger verify --full`）在 rev26/27/28 三版里签名未变；`entrypoint` 不变。

DRW-0001 rev28 注册前，本图 `check --stage list` 会报 `E_ENTRY_REF_UNKNOWN_REVISION`（预期）；督导先注册 0001 rev28，再复跑本图。scope / tasks / steps / wiring / 交付物一条未删；`confirmation` 留空。

## rev17（A①-6：修 4 P1 + 4 P2、迁 `@7`、重钉 PRD rev33 / ARCH rev19，2026-11-17）

补审（`reviews/DRW-0003.rev16.review.json`，fail：P1×4 / P2×4）逐条修：

- **F-01** W-07 由不存在的 `tests.test_closure_event` 改为 `tests.test_ledger_core_closure.MilestoneClosedContractTest.test_worker_is_refused_and_the_denial_is_recorded`：worker 写 `milestone.closed` 被拒、`E_CAPABILITY`、`capability.denied` 留痕。
- **F-02** T03 C-01 由码表测试改为 `dispatch/A1-DRW-0003/tools/check_closure_reject.py`：真跑 malformed P2 债夹具的 `closure check`，断言 stderr 首行 `E_REVIEW_DEBT_SHAPE:` 且带 `fix:`；码表收据（D-02）保留但不再冒充行为证明。
- **F-03** T07 C-04 改为 `{python} -m unittest discover -s tests -t .`，断言退出 0，覆盖整仓 1000+ 用例。
- **F-04** T07 追加 C-05：`dispatch/A1-DRW-0003/tools/ledger_unchanged.py` 在 e2e 前后比较本仓账本事件条数与链尾哈希，并复跑 `ledger verify --full`。
- **F-05** 页首改成与机器 `scope` 一致：只收 `REQ-56` / `AC-72`，`REQ-73` / `AC-92` 归 DRW-0004。
- **F-06** T01 `must_not` 收窄：禁止的是为新事件另造类型名/别名与自由文本枚举，不是禁止机器块出现 `milestone.closed` 字面量。
- **F-07** W-05 负例由参数错误改为真实业务缺口：P2 债未清的夹具上 `confirm` 退出 2、`E_MILESTONE_NOT_READY`、不写事件。
- **F-08** 四个模块的 `layer` 按 ARCH rev19 改为 `closure=service`、`drawing=cli`、`checklist=domain`、`prd_revision=service`；`service` 层补进 `layers`，W-09 的触发边改从 `EP-02` 起（不再出现 service→cli 的假边）。

`@7` 迁移（首个可注册 `@7` revision 的硬门槛）：23 个既有步骤补 `do`/`intent`/`expect`（全部 green：本轮是收口后补账，不是重新施工），18+4 个交付物补 `infrastructure{owner,reason}`；13+1 条 wiring 的负例补 `error_code`；步骤引用的既有测试登记成交付物，T01/T02 与 T02/T07 共用的测试按 `created` 共同创建顺序登记；EP-03 补 W-14 出边。重钉 PRD rev33（`133accf1…`）与 ARCH rev19（`9377c816…`）。任务、scope、wiring 的 from/to 与负例语义、断言一条未删未弱。

- **EP-03 重钉 rev25**：DRW-0001 主 md 的工作树已升到 rev29、`drawings/archive/` 缺 rev28 快照，rev28 的“原图 schema / 声明序 wiring”不可证（`E_ENTRY_REF_RESOLUTION`）；按 `@5` 引用回到已注册且快照可核的 rev25（EP-02 的 `{python} -m codist.ledger verify --full` 签名未变），并补 `resolution_by:["T02"]`——W-14 的 `closure_model#evidence_digest` 属主是 T02。这是上游工作树漂移下的可核选择，不追未注册草稿。

```codist-drawing
{
  "schema": "codist/drawing@7",
  "drawing_id": "DRW-0003",
  "revision": 17,
  "title": "M2 收口器：里程碑收口事件、三层判据与冻结门",
  "milestone": "M2",
  "prd": {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
  },
  "scope": {
    "req_refs": [
      "REQ-56"
    ],
    "ac_refs": [
      "AC-72"
    ]
  },
  "entry": "T01",
  "architecture": {
    "arch": {
      "arch_id": "ARCH-0001",
      "revision": 19,
      "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"
    },
    "layers": [
      {
        "id": "domain",
        "may_depend_on": [],
        "must_not_depend_on": [
          "service",
          "io",
          "cli"
        ]
      },
      {
        "id": "service",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "io",
          "cli"
        ]
      },
      {
        "id": "io",
        "may_depend_on": [
          "domain"
        ],
        "must_not_depend_on": [
          "service",
          "cli"
        ]
      },
      {
        "id": "cli",
        "may_depend_on": [
          "service",
          "domain",
          "io"
        ],
        "must_not_depend_on": []
      }
    ],
    "modules": [
      {
        "id": "closure_model",
        "layer": "domain",
        "path_prefix": "src/codist/closure_model.py",
        "responsibility": "L0 覆盖闭包、L1 执行闭包与 evidence_digest 的纯函数",
        "change_reason": "收口判据或证据摘要规则变化"
      },
      {
        "id": "closure",
        "layer": "service",
        "path_prefix": "src/codist/closure.py",
        "responsibility": "读已注册图纸、账本与落盘 plan，跑判据（锁外），写收口事件（锁内）",
        "change_reason": "收口入口、check/confirm 拆分或落盘方式变化"
      },
      {
        "id": "ledger_core",
        "layer": "domain",
        "path_prefix": "src/codist/ledger_core.py",
        "responsibility": "事件闭集、能力表与 payload 校验；本图只加 milestone.closed",
        "change_reason": "事件类型、能力表或 payload 契约变化"
      },
      {
        "id": "drawing_codes",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_codes.py",
        "responsibility": "码表与 fix 文案；本图只判收口拒绝面是否需要新码",
        "change_reason": "码表或 fix 文案变化"
      },
      {
        "id": "drawing",
        "layer": "cli",
        "path_prefix": "src/codist/drawing.py",
        "responsibility": "图纸校验与注册入口；本图加冻结门（已收口里程碑的图不再收新派工）",
        "change_reason": "注册门禁或冻结判定变化"
      },
      {
        "id": "checklist",
        "layer": "domain",
        "path_prefix": "src/codist/checklist.py",
        "responsibility": "注册前八问与 manual AC 判定；本图把 manual 表从写死 M1 改成按里程碑取",
        "change_reason": "八问或 manual 记录口径变化"
      },
      {
        "id": "prd_revision",
        "layer": "service",
        "path_prefix": "src/codist/prd_revision.py",
        "responsibility": "PRD 升版影响面与里程碑门；本图让它读 milestone.closed 的 payload",
        "change_reason": "里程碑门或事件消费者变化"
      },
      {
        "id": "declarations",
        "layer": "domain",
        "path_prefix": "src/codist/declarations.py",
        "responsibility": "声明闭集与哈希；本图只判收口是否需要新声明键",
        "change_reason": "声明键闭集或哈希规则变化"
      }
    ],
    "forbidden_edges": [
      {
        "from": "domain",
        "to": "io",
        "reason": "纯函数层不得触碰文件系统"
      },
      {
        "from": "domain",
        "to": "cli",
        "reason": "纯函数层不得依赖入口"
      },
      {
        "from": "io",
        "to": "cli",
        "reason": "存储层不得依赖入口；入口只做分发"
      }
    ],
    "ceilings": {
      "file_lines": 400,
      "type_members": 15,
      "method_lines": 60,
      "ratchet_exceptions": [
        {
          "path": "src/codist/closure.py",
          "lines": 585,
          "owner": "supervisor",
          "due": "DRW-0005",
          "reason": "CLI 分发、证据复跑（含隔离复跑与输出归一化）、投影写出三项职责在同一入口里；拆分要新增未在 architecture.modules 声明的模块并重签本图，不能在 T02 的 fix-only 轮里做"
        },
        {
          "path": "src/codist/closure_model.py",
          "lines": 418,
          "owner": "supervisor",
          "due": "DRW-0005",
          "reason": "L0/L1/证据投影三项纯函数同属收口判据；再拆一层只会让调用面变宽，随 closure.py 一起在 DRW-0005 的治理轮拆分"
        },
        {
          "path": "src/codist/checklist.py",
          "lines": 478,
          "owner": "supervisor",
          "due": "DRW-0005",
          "reason": "manual 记录口径与注册前八问同属一个模块；拆出派生函数要新增未在 architecture.modules 声明的模块并重签本图，不在 T05 的 write scope 里"
        },
        {
          "path": "src/codist/prd_revision.py",
          "lines": 470,
          "owner": "supervisor",
          "due": "DRW-0005",
          "reason": "PRD 升版、里程碑门与 closed_milestones 消费面同属一个模块；拆出会改变 check_milestone 的单一读面，随 DRW-0005 的治理轮拆"
        }
      ]
    },
    "entrypoints": [
      {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.closure check --milestone M1 [--json]",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1",
          "expect_exit": 0
        },
        "resolution_by": [
          "T05",
          "T06",
          "T03"
        ]
      },
      {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T02",
        "invoke": "{python} -m codist.closure confirm --milestone M1 [--json]",
        "auth": "none",
        "limits": {
          "timeout_s": 120
        },
        "e2e": {
          "cmd": "{python} -m codist.closure confirm --milestone M1",
          "expect_exit": 0
        },
        "resolution_by": [
          "T04",
          "T01"
        ]
      },
      {
        "id": "EP-03",
        "kind": "cli",
        "ref": {
          "drawing_id": "DRW-0001",
          "revision": 25,
          "entrypoint": "EP-02",
          "reason": "消费既有 codist.ledger verify --full 入口（DRW-0001 T01 创建）：ledger/ledger_core 已随 M1 冻结移交，本图只消费该命令做账本全量校验，没有本图承载符号（operator@2026-11-04T19:18 授权）"
        },
        "auth": "none",
        "limits": {
          "timeout_s": 300
        },
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full",
          "expect_exit": 0
        },
        "resolution_by": [
          "T02"
        ]
      }
    ],
    "wiring": [
      {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "closure#main",
        "negative_case": "缺 --milestone 参数退出 3 并打印用法，不占用 2",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.closure check --json",
          "expect_exit": 3,
          "error_code": "E_USAGE"
        }
      },
      {
        "id": "W-02",
        "from": "closure#main",
        "to": "closure_model#l0_closure",
        "negative_case": "摘掉一条 REQ 的覆盖即判未覆盖，并指出缺的是哪一条（反向归属不是本图的判据）",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_milestone_close.MilestoneCloseTest.test_missing_req_coverage_is_rejected",
          "expect_exit": 0,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-03",
        "from": "closure#main",
        "to": "closure_model#l1_closure",
        "negative_case": "证据退出码与图纸不一致时拒绝，并指出是哪个任务的哪条证据",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_milestone_close.MilestoneCloseTest.test_evidence_exit_mismatch_is_rejected",
          "expect_exit": 0,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-04",
        "from": "closure#main",
        "to": "closure_model#evidence_digest",
        "negative_case": "证据内容变了（AC 命令被改坏）时 digest 与已收口事件不一致，收口拒绝并重算；不许把变化后的证据当成同一条",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_milestone_close.MilestoneCloseTest.test_broken_ac_command_is_rejected",
          "expect_exit": 0,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-05",
        "from": "entrypoint:EP-02",
        "to": "closure#confirm",
        "negative_case": "check 未通过（P2 债未清）时 confirm 退出 2 且不写事件",
        "e2e": {
          "cmd": "{python} -m codist.closure confirm --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m codist.closure confirm --milestone M6 --root tests/fixtures/review/p2-debt/p2-open",
          "expect_exit": 3,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-06",
        "from": "closure#confirm",
        "to": "ledger_core#validate_payload",
        "negative_case": "payload 缺 milestone_id 或 evidence_digest 时拒收",
        "e2e": {
          "cmd": "{python} -m codist.closure confirm --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_ledger_core_closure.MilestoneClosedContractTest.test_payload_must_be_exactly_milestone_id_and_evidence_digest",
          "expect_exit": 0,
          "error_code": "E_SEGMENT_TAMPERED"
        }
      },
      {
        "id": "W-07",
        "from": "closure#confirm",
        "to": "ledger_core#allowed_roles",
        "negative_case": "worker 角色尝试写 milestone.closed 被拒并留痕",
        "e2e": {
          "cmd": "{python} -m codist.closure confirm --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_ledger_core_closure.MilestoneClosedContractTest.test_worker_is_refused_and_the_denial_is_recorded",
          "expect_exit": 0,
          "error_code": "E_CAPABILITY"
        }
      },
      {
        "id": "W-08",
        "from": "closure#confirm",
        "to": "ledger_core#EVENT_TYPES",
        "negative_case": "写一个不在闭集里的事件类型被拒，且不进入账本",
        "e2e": {
          "cmd": "{python} -m codist.closure confirm --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_ledger_schema",
          "expect_exit": 0,
          "error_code": "E_CAPABILITY"
        }
      },
      {
        "id": "W-09",
        "from": "entrypoint:EP-02",
        "to": "drawing#frozen_guard",
        "negative_case": "已收口里程碑里的图再被注册新 revision 时被拒（E_MILESTONE_NOT_READY，message 写明已收口）",
        "e2e": {
          "cmd": "{python} -m codist.closure confirm --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_milestone_frozen",
          "expect_exit": 0,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-10",
        "from": "closure#main",
        "to": "checklist#manual_records",
        "negative_case": "M2 的 manual AC 没有人工记录时判 unverified，不许默认通过",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_contract_checklist",
          "expect_exit": 0,
          "error_code": "E_CHECKLIST_MISSING"
        }
      },
      {
        "id": "W-11",
        "from": "closure#main",
        "to": "prd_revision#closed_milestones",
        "negative_case": "读不到 milestone.closed 时按“未收口”处理，不许把缺事件当已收口",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_prd_revision",
          "expect_exit": 0,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-12",
        "from": "closure#main",
        "to": "drawing_codes#spec",
        "negative_case": "收口拒绝必须带码与 fix，不许只给一句话",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_drawing_codes_have_fix",
          "expect_exit": 0,
          "error_code": "E_MILESTONE_NOT_READY"
        }
      },
      {
        "id": "W-13",
        "from": "closure#main",
        "to": "declarations#check",
        "negative_case": "收口新增的字段若不在声明闭集里，注册时就拒",
        "e2e": {
          "cmd": "{python} -m codist.closure check --milestone M1 --json",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_declaration_model",
          "expect_exit": 0,
          "error_code": "E_DECL_UNKNOWN"
        }
      },
      {
        "id": "W-14",
        "from": "entrypoint:EP-03",
        "to": "closure_model#evidence_digest",
        "negative_case": "账本链被篡改时全量校验拒绝，且该结果不得被当成有效证据摘要（E_SEGMENT_TAMPERED）",
        "e2e": {
          "cmd": "{python} -m codist.ledger verify --full",
          "expect_exit": 0
        },
        "negative": {
          "cmd": "{python} -m unittest tests.test_ledger_e2e",
          "expect_exit": 0,
          "error_code": "E_SEGMENT_TAMPERED"
        }
      }
    ]
  },
  "tasks": [
    {
      "task_id": "T01",
      "title": "milestone.closed 事件、能力表与 payload 契约",
      "kind": "build",
      "depends_on": [],
      "prerequisite": [
        "prd_registered(PRD-0001,17)",
        "milestone_confirmed(M2)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/ledger_core.py",
          "shape": "EVENT_TYPES 增 milestone.closed（规模仍由单一闭集常量派生）；allowed_roles 只给 validator；validate_payload 增分支：payload 必须是 {milestone_id, evidence_digest} 两个键，多一个少一个都拒；封套 11 字段与 payload 上限不变",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 修改既有 ledger_core（事件闭集/能力表/payload 分支），不新建模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_ledger_core_closure.py",
          "shape": "五条断言：新类型在闭集内；validator 可写；worker 被拒且拒绝留痕；payload 缺键/多键各拒一次；闭集规模与常量一致（不写死 32）",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "T01 新建事件与 payload 契约的测试收据"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_capability_table.py",
          "shape": "既有能力表回归：milestone.closed 只给 validator；T01 C-02 原样复跑，不新建",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "既有回归测试，T01 只复跑；不是本图新建"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_ledger_schema.py",
          "shape": "既有账本 schema 回归：封套与事件形状；T01 C-02 与 T06 C-02 复跑，不新建",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T01",
            "reason": "既有回归测试，T01/T06 只复跑；不是本图新建"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 全绿；payload 契约的 5 个断言各命中一次"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "能力表与账本 schema 的既有收据仍全绿：新类型没有旁的写入者"
        }
      ],
      "must_not": [
        "不得让 worker / supervisor 角色写 milestone.closed",
        "不得把 payload 做成自由对象（必须两键闭集）",
        "不得为 milestone.closed 另造类型名/别名，也不得把事件类型写成自由文本枚举（唯一权威是 ledger_core.EVENT_TYPES；机器块里引用该字面量是契约本身）"
      ],
      "steps": [
        {
          "n": 1,
          "action": "加事件类型与 payload 分支",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_ledger_core_closure",
            "expect_exit": 0
          },
          "do": "先落事件闭集与 payload 两键分支，跑契约测试",
          "intent": "green",
          "expect": "tests.test_ledger_core_closure 退出 0：新类型在闭集、validator 可写、worker 被拒且留痕、payload 缺键/多键各拒一次"
        },
        {
          "n": 2,
          "action": "回归能力表与账本 schema",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_capability_table tests.test_ledger_schema",
            "expect_exit": 0
          },
          "do": "回归能力表与账本 schema",
          "intent": "green",
          "expect": "tests.test_capability_table 与 tests.test_ledger_schema 退出 0，新类型没有旁的写入者"
        },
        {
          "n": 3,
          "action": "原样执行 AC-72 的验收命令（本图 scope 的收口判据）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_milestone_close",
            "expect_exit": 0
          },
          "do": "原样执行 AC-72 的验收命令（本图 scope 的收口判据）",
          "intent": "green",
          "expect": "tests.test_milestone_close 退出 0，AC-72 的收口判据可复跑"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03"
        ],
        "fail": [
          "C-01 通过但 payload 多一个键也被收下",
          "C-02 通过是因为能力表没有覆盖新类型"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-56"
        ],
        "ac_refs": [
          "AC-72"
        ]
      },
      "touches": [
        "persistence"
      ],
      "declarations": {
        "authority_of": [
          "ledger_core#EVENT_TYPES",
          "ledger_core#allowed_roles",
          "ledger_core#validate_payload"
        ],
        "created": [
          {
            "path": "tests/test_ledger_core_closure.py",
            "reason": "事件与 payload 契约的收据：按模块测试前缀派生，不单开 OWNERS 条目"
          },
          {
            "path": "tests/test_milestone_close.py",
            "reason": "AC-72 验收测试的初始断言由 T01 先落（事件与 payload 契约），T02 在同一文件扩六组变异；T01 C-03 原样执行 AC-72 的 verify.cmd"
          }
        ],
        "idempotency": {
          "key": [
            "milestone_id",
            "evidence_digest"
          ],
          "unique": [
            "milestone_id",
            "evidence_digest"
          ],
          "transaction": "判据在账本锁外跑；只有 append 在锁内，重复 append 由 digest 唯一性拒"
        }
      }
    },
    {
      "task_id": "T02",
      "title": "三层判据、check/confirm 拆分与 M1 正式收口",
      "kind": "build",
      "depends_on": [
        "T01"
      ],
      "prerequisite": [
        "task_accepted(T01)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/closure_model.py",
          "shape": "纯函数：l0_closure（里程碑 REQ 被已注册图 scope 覆盖、AC 被 traces 引用并被同图任务认领、deferred/ac_deferred 按记录计入覆盖不计已验证）、l1_closure（逐条复跑 done_when.evidence 与 AC verify，判 expect_exit；manual AC 看人工记录）、evidence_digest（按命令/退出码/输出摘要/测试结果哈希排序后取 sha256）。不含时间、不读文件",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 修改/新建收口判据与收据；不新增 ARCH 模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "src/codist/closure.py",
          "shape": "入口：check 只判不写（退出 0/2，2 表示有缺口）；confirm 先跑同一份判据，全绿才 append 事件。复跑在账本锁外，append 在锁内；两条命令共用一份判据结果，不许 confirm 重算",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 修改/新建收口判据与收据；不新增 ARCH 模块"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "docs/closure/M1.json",
          "shape": "M1 收口记录：milestone_id、evidence_digest、每条证据的命令与退出码、ac_deferred[]（AC-02→M5、AC-61→M3，含 owner/due_milestone/destination）、deferred[]（本轮不做且未做的 REQ）；记录以事件为准，文件只是投影",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 的落盘投影或测试收据，不是新模块"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_milestone_close.py",
          "shape": "六组变异各拒一次（摘一条 REQ 覆盖、改坏一条 AC 命令、改一条证据退出码、删一条 manual 记录、收口后再升 revision、同证据重复 confirm）+ ac_deferred 一组（删记录即未覆盖）；另两条：check 有缺口退 2 并逐条列缺口（不是 3），判据全绿时退 0（哪怕事件还没写）；confirm 只在全绿时写一条事件，重复写幂等退 0",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 的落盘投影或测试收据，不是新模块"
          }
        },
        {
          "id": "D-05",
          "kind": "artifact",
          "name": "tests/test_closure_idempotent.py",
          "shape": "同一证据连跑两次 confirm：第二次退出 0、不追加事件、输出注明“已收口”；锁内只做 append（持账本锁时 drawing check 不报 E_LEDGER_BUSY）",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T02",
            "reason": "T02 的落盘投影或测试收据，不是新模块"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 全绿：六组变异与 ac_deferred 一组逐条被拒，全绿路径能写出事件"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "C-02 全绿：重复 confirm 不追加事件，账本事件数不变"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-03",
          "assert": "C-03 全绿：隔离夹具上 confirm 写出唯一一条 milestone.closed，check 退 0，重复 confirm 幂等；不把重跑 M1 收口当证据"
        },
        {
          "id": "X-04",
          "kind": "machine",
          "run": "C-04",
          "assert": "C-04 全绿：check 不取账本锁，另一写者持锁时仍能跑完判据"
        }
      ],
      "must_not": [
        "不得在持锁期间跑证据（会 E_LEDGER_BUSY）",
        "不得让 confirm 跳过判据直接写事件",
        "不得为了过 L0 去改 M1 的图纸或删 ac_deferred 条目",
        "不得要求单张图的 scope 只能是该里程碑 REQ 的子集（反向归属约束归 REQ-65）；L0 只判里程碑 REQ 是否被已注册图的并集覆盖"
      ],
      "steps": [
        {
          "n": 1,
          "action": "写纯函数与判据，跑变异组",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_milestone_close",
            "expect_exit": 0
          },
          "do": "实现 L0/L1 与 check/confirm 共用判据，跑六组变异",
          "intent": "green",
          "expect": "tests.test_milestone_close 退出 0，六组变异与 ac_deferred 一组逐条被拒"
        },
        {
          "n": 2,
          "action": "幂等与锁面",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_closure_idempotent",
            "expect_exit": 0
          },
          "do": "跑幂等与锁面收据",
          "intent": "green",
          "expect": "tests.test_closure_idempotent 退出 0，重复 confirm 不追加事件，check 不取账本锁"
        },
        {
          "n": 3,
          "action": "隔离夹具上正式收口：confirm 写唯一一条事件、check 退 0、重复 confirm 幂等（closure 不能复跑自己）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_contract_closure_e2e",
            "expect_exit": 0
          },
          "do": "隔离夹具上的缺口→补齐→confirm→check 全链路",
          "intent": "green",
          "expect": "tests.test_contract_closure_e2e 退出 0，隔离 root 上写唯一一条 milestone.closed 且不碰本仓账本"
        },
        {
          "n": 4,
          "action": "check 的锁面与幂等：不取账本锁，另一写者持锁时也能跑完",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest tests.test_closure_idempotent",
            "expect_exit": 0
          },
          "do": "check 的锁面：另一写者持锁时仍跑完",
          "intent": "green",
          "expect": "tests.test_closure_idempotent 退出 0，输出不含 E_LEDGER_BUSY"
        },
        {
          "n": 5,
          "action": "缺口面：在隔离副本上造一个固定缺口，check 必须退 2（不拿本仓 M2 当自己的负例）",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest tests.test_milestone_close",
            "expect_exit": 0
          },
          "do": "隔离副本造固定缺口，check 必须退 2",
          "intent": "green",
          "expect": "tests.test_milestone_close 退出 0，其中缺口用例断言 check 退 2 并逐条列缺口"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05"
        ],
        "fail": [
          "C-01 通过但变异组是空跑（同一份数据改两次）",
          "C-03 通过但夹具里出现第二条 milestone.closed",
          "C-04 通过是因为 check 拿了账本锁"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-56"
        ],
        "ac_refs": [
          "AC-72"
        ]
      },
      "touches": [
        "persistence",
        "output"
      ],
      "declarations": {
        "authority_of": [
          "closure#main",
          "closure#confirm",
          "closure_model#l0_closure",
          "closure_model#l1_closure",
          "closure_model#evidence_digest"
        ],
        "created": [
          {
            "path": "tests/test_milestone_close.py",
            "reason": "三层判据的收据：横切 closure 与 closure_model"
          },
          {
            "path": "tests/test_closure_idempotent.py",
            "reason": "幂等与锁面收据：横切 closure 与 ledger_core"
          },
          {
            "path": "tests/test_contract_closure_e2e.py",
            "reason": "T02 先落隔离夹具的缺口→补齐主链，T07 在同一文件扩成完整 e2e；T02 C-03 在隔离 root 上跑它"
          }
        ],
        "writes": [
          {
            "path": "docs/closure/M1.json",
            "reason": "M1 收口投影：事件是权威，文件是派生物，已在基线里，属改写"
          }
        ],
        "idempotency": {
          "key": [
            "milestone_id",
            "evidence_digest"
          ],
          "unique": [
            "milestone_id",
            "evidence_digest"
          ],
          "transaction": "判据在锁外、append 在锁内；同 digest 第二次只返回“已收口”"
        },
        "determinism": {
          "sort_keys": true,
          "clock": "injected",
          "input_hash": "evidence_digest"
        }
      }
    },
    {
      "task_id": "T03",
      "title": "码面判定：收口拒绝面不新增码",
      "kind": "fix",
      "depends_on": [
        "T02"
      ],
      "prerequisite": [
        "task_accepted(T02)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "dispatch/DRW-0003/codes.md",
          "shape": "逐条列收口会拒绝的六种情形，各指到既有码：未收口/已冻结用 E_MILESTONE_NOT_READY（message 写明是哪一种），里程碑不存在用 E_MILESTONE_UNKNOWN，重复收口是幂等成功不是错误；结论是不新增码，理由与代价写清",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "码面判定收据材料，不是代码模块或测试"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_drawing_codes_have_fix.py",
          "shape": "不改：收据复跑证明码表与文档仍互相投影，`drawing_codes` 本图不改一个字",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T03",
            "reason": "既有码表收据，T03 只复跑；不是本图新建"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 全绿：malformed P2 债夹具上的 confirm 真退 2，stderr 首行含 E_REVIEW_DEBT_SHAPE 且紧跟 fix 行；码面没有新增（codes.md 六种情形仍指既有码）"
        }
      ],
      "must_not": [
        "不得新增错误码（新码要同时改码表、docs/DRAWING-CODES.md 与收据三处，而文档属主是已收口的 DRW-0002/T01）",
        "不得把重复收口做成错误码：它是幂等成功"
      ],
      "steps": [
        {
          "n": 1,
          "action": "复跑码面收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_closure_reject.py",
            "expect_exit": 0
          },
          "do": "真跑一次收口拒绝：P2 债形状不成立时 confirm 退出 2",
          "intent": "green",
          "expect": "test_closure_reject 退出 0，断言 stderr 首行是 E_REVIEW_DEBT_SHAPE: 且含 fix: 行"
        },
        {
          "n": 2,
          "action": "原样执行 AC-72 的验收命令（码面判定不新增码）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_milestone_close",
            "expect_exit": 0
          },
          "do": "原样执行 AC-72 的验收命令（码面判定不新增码）",
          "intent": "green",
          "expect": "tests.test_milestone_close 退出 0，收口拒绝仍用既有码，没有新增码"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "C-01 通过但收口实际用了未登记码"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-56"
        ],
        "ac_refs": [
          "AC-72"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "drawing_codes#spec"
        ],
        "created": [
          {
            "path": "dispatch/DRW-0003/codes.md",
            "reason": "码面判定收据：dispatch 下的材料，不属于代码模块"
          }
        ]
      }
    },
    {
      "task_id": "T04",
      "title": "冻结门：已收口里程碑的图不再接受新 revision",
      "kind": "build",
      "depends_on": [
        "T01",
        "T02"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/drawing.py",
          "shape": "注册前置：本图所属里程碑已收口时，任何新 revision 一律拒——码用既有的 E_MILESTONE_NOT_READY，message 写明“该里程碑已收口（冻结），要改先 operator.override 并重新收口”；带合规 operator.override 事件（reason、capability_ref、范围）时放行",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "T04 修改既有 drawing 注册门（冻结门），不新建模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_milestone_frozen.py",
          "shape": "四条：收口后注册新 revision 被拒且码是 E_MILESTONE_NOT_READY；带合规 override 放行；override 缺 reason 或 capability_ref 被拒；未收口里程碑的图不受影响",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T04",
            "reason": "T04 新建冻结门测试收据"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 全绿：冻结门四种情形各命中一次，未收口的图不受影响；没有引入新错误码"
        }
      ],
      "must_not": [
        "不得让 override 变成“口头放行”：没有 reason/capability_ref 就拒",
        "不得让冻结门拦住已收口里程碑之外的工作",
        "不得为此新增错误码（码表文档的属主在已收口的 T01 那边，加码要同时改三处）"
      ],
      "steps": [
        {
          "n": 1,
          "action": "冻结门与 override 校验",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_milestone_frozen",
            "expect_exit": 0
          },
          "do": "冻结门四种情形：收口后注册拒绝、合规 override 放行、缺字段拒绝、未收口不受影响",
          "intent": "green",
          "expect": "tests.test_milestone_frozen 退出 0，四种情形各命中一次且码仍是 E_MILESTONE_NOT_READY"
        },
        {
          "n": 2,
          "action": "原样执行 AC-72 的验收命令（冻结门回归）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_milestone_close",
            "expect_exit": 0
          },
          "do": "原样执行 AC-72 的验收命令（冻结门回归）",
          "intent": "green",
          "expect": "tests.test_milestone_close 退出 0，冻结门不改变 L0/L1 判据"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "C-01 通过但 override 缺字段也放行",
          "C-01 通过但冻结只写进文档、没有机器判定"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-56"
        ],
        "ac_refs": [
          "AC-72"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "drawing#frozen_guard"
        ],
        "created": [
          {
            "path": "tests/test_milestone_frozen.py",
            "reason": "冻结门的收据：横切 drawing 与账本读面"
          }
        ]
      }
    },
    {
      "task_id": "T05",
      "title": "manual AC 判定按里程碑取，不再写死 M1",
      "kind": "build",
      "depends_on": [
        "T02"
      ],
      "prerequisite": [
        "task_accepted(T02)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/checklist.py",
          "shape": "MANUAL_PATH / MANUAL_AC_IDS 从写死 M1 改成按里程碑取（dispatch/<里程碑>/manual.jsonl + 该里程碑 REQ 对应的 manual AC 集合）；M1 的既有记录继续可读",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T05",
            "reason": "T05 修改既有 checklist 的 manual 判定，不新建模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "tests/test_manual_milestone.py",
          "shape": "三条：M1 的六条 manual AC 仍按老路径判；M2 的 manual AC 能用 dispatch/M2/manual.jsonl 判；没有记录时判 unverified，不许默认通过",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T05",
            "reason": "T05 新建 manual 判定测试收据"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_contract_checklist.py",
          "shape": "既有 checklist 八问收据；T05 C-01 原样复跑，不新建",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T05",
            "reason": "既有回归测试，T05 只复跑；不是本图新建"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 全绿；M2 的 manual AC 不再是“永远 unverified”"
        }
      ],
      "must_not": [
        "不得放宽 manual 判定：没有记录就是未验证",
        "不得改 M1 已受理的人工记录"
      ],
      "steps": [
        {
          "n": 1,
          "action": "改成按里程碑取，并复跑旧收据",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_manual_milestone tests.test_contract_checklist",
            "expect_exit": 0
          },
          "do": "manual 判定改成按里程碑取，复跑旧收据",
          "intent": "green",
          "expect": "tests.test_manual_milestone 与 tests.test_contract_checklist 退出 0，M1 六条 manual 仍按老路径判"
        },
        {
          "n": 2,
          "action": "原样执行 AC-72 的验收命令（manual 判定回归）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_milestone_close",
            "expect_exit": 0
          },
          "do": "原样执行 AC-72 的验收命令（manual 判定回归）",
          "intent": "green",
          "expect": "tests.test_milestone_close 退出 0，缺人工记录仍判未验证"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02"
        ],
        "fail": [
          "C-01 通过但缺记录仍被判 verified"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-56"
        ],
        "ac_refs": [
          "AC-72"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "checklist#manual_records"
        ],
        "created": [
          {
            "path": "tests/test_manual_milestone.py",
            "reason": "manual 判定的收据：横切 checklist 与 dispatch 记录"
          }
        ]
      }
    },
    {
      "task_id": "T06",
      "title": "事件消费者：读 milestone.closed，并证明声明闭集不变",
      "kind": "build",
      "depends_on": [
        "T01",
        "T02"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "src/codist/prd_revision.py",
          "shape": "新增 closed_milestones()：从 milestone.closed 的 payload 读 milestone_id（唯一消费者口径），缺事件即视为未收口；里程碑门改用这份数据，不再读落盘文件",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T06",
            "reason": "T06 修改既有 prd_revision 消费者或产出判定收据，不新建模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "dispatch/DRW-0003/declarations.md",
          "shape": "判定收据：本图不新增任何声明键（21 键闭集不变），逐条说明收口用的字段都落在既有键上",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T06",
            "reason": "T06 修改既有 prd_revision 消费者或产出判定收据，不新建模块"
          }
        },
        {
          "id": "D-03",
          "kind": "artifact",
          "name": "tests/test_closed_milestones.py",
          "shape": "三条：M1 收口后 closed_milestones() 读到 M1；缺事件时读到空集（不是“未知即已收口”）；两条事件顺序错乱时按 milestone_id 去重",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T06",
            "reason": "T06 修改既有 prd_revision 消费者或产出判定收据，不新建模块"
          }
        },
        {
          "id": "D-04",
          "kind": "artifact",
          "name": "tests/test_declaration_model.py",
          "shape": "既有声明闭集回归；T06 C-02 原样复跑，不新建",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T06",
            "reason": "既有回归测试，T06 只复跑；不是本图新建"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-01",
          "assert": "C-01 全绿；M1 的收口事件被消费者读到，M2 的里程碑门据此放行"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-02",
          "assert": "声明闭集与账本 schema 的既有收据仍全绿：本图没有偷偷加键"
        }
      ],
      "must_not": [
        "不得让消费者读落盘 JSON 当权威",
        "不得把“没有事件”当成“已收口”",
        "不得新增声明键"
      ],
      "steps": [
        {
          "n": 1,
          "action": "实现消费者并钉住三条断言",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_closed_milestones",
            "expect_exit": 0
          },
          "do": "实现 closed_milestones() 消费者并钉三条断言",
          "intent": "green",
          "expect": "tests.test_closed_milestones 退出 0，M1 可读、缺事件为空集、重复按 milestone_id 去重"
        },
        {
          "n": 2,
          "action": "闭集回归",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_declaration_model tests.test_ledger_schema",
            "expect_exit": 0
          },
          "do": "闭集回归：声明键与账本 schema",
          "intent": "green",
          "expect": "tests.test_declaration_model 与 tests.test_ledger_schema 退出 0，21 键闭集未变"
        },
        {
          "n": 3,
          "action": "原样执行 AC-72 的验收命令（事件消费者回归）",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m unittest tests.test_milestone_close",
            "expect_exit": 0
          },
          "do": "原样执行 AC-72 的验收命令（事件消费者回归）",
          "intent": "green",
          "expect": "tests.test_milestone_close 退出 0，消费者读事件而不是落盘 JSON"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03"
        ],
        "fail": [
          "C-01 通过但消费者读的是 docs/closure/M1.json",
          "C-02 通过但声明闭集其实被改了上下文"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-56"
        ],
        "ac_refs": [
          "AC-72"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [
          "prd_revision#closed_milestones",
          "declarations#check"
        ],
        "created": [
          {
            "path": "tests/test_closed_milestones.py",
            "reason": "事件消费者的收据：横切 prd_revision 与 ledger_core"
          },
          {
            "path": "dispatch/DRW-0003/declarations.md",
            "reason": "声明闭集不变的判定收据"
          }
        ]
      }
    },
    {
      "task_id": "T07",
      "title": "收口 e2e 与收据",
      "kind": "integration",
      "depends_on": [
        "T01",
        "T02",
        "T03",
        "T04",
        "T05",
        "T06"
      ],
      "prerequisite": [
        "task_accepted(T01)",
        "task_accepted(T02)",
        "task_accepted(T03)",
        "task_accepted(T04)",
        "task_accepted(T05)",
        "task_accepted(T06)"
      ],
      "deliverables": [
        {
          "id": "D-01",
          "kind": "artifact",
          "name": "tests/test_contract_closure_e2e.py",
          "shape": "从空账本副本起：有缺口时 confirm 退 2 且不写事件 → 补齐判据后 confirm 写事件 → 再 check 退 0 → 再 confirm 幂等；全过程在临时 root 上跑，不碰本仓账本",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T07",
            "reason": "T07 的 e2e 测试或收据，不是新模块"
          }
        },
        {
          "id": "D-02",
          "kind": "artifact",
          "name": "dispatch/DRW-0003/receipt.md",
          "shape": "收据：六个 C 断言的结果、冻结门与消费者各一条、残留风险清单",
          "req_refs": [
            "REQ-56"
          ],
          "infrastructure": {
            "owner": "T07",
            "reason": "T07 的 e2e 测试或收据，不是新模块"
          }
        }
      ],
      "expected": [
        {
          "id": "X-01",
          "kind": "machine",
          "run": "C-02",
          "assert": "C-02 全绿：check/confirm 的完整链路在隔离夹具上跑通，本仓账本事件数不变"
        },
        {
          "id": "X-02",
          "kind": "machine",
          "run": "C-04",
          "assert": "全量回归：1000+ 条用例全绿，只有新增收据条数增加"
        },
        {
          "id": "X-03",
          "kind": "machine",
          "run": "C-05",
          "assert": "C-05 全绿：本仓账本事件条数与链尾哈希在 e2e 前后一致，ledger verify --full 退出 0"
        }
      ],
      "must_not": [
        "不得在本仓账本上跑 e2e",
        "不得把 e2e 的临时 root 留在仓库里"
      ],
      "steps": [
        {
          "n": 1,
          "action": "check/confirm 的锁面与幂等（隔离夹具）",
          "run": {
            "id": "C-01",
            "cmd": "{python} -m unittest tests.test_closure_idempotent",
            "expect_exit": 0
          },
          "do": "check/confirm 的锁面与幂等（隔离夹具）",
          "intent": "green",
          "expect": "tests.test_closure_idempotent 退出 0，锁面与幂等断言全绿"
        },
        {
          "n": 2,
          "action": "隔离夹具上的全链路 e2e（缺口→拒、补齐→写、check、幂等）",
          "run": {
            "id": "C-02",
            "cmd": "{python} -m unittest tests.test_contract_closure_e2e",
            "expect_exit": 0
          },
          "do": "隔离夹具上的全链路 e2e",
          "intent": "green",
          "expect": "tests.test_contract_closure_e2e 退出 0，缺口→拒、补齐→写、check、幂等四段全绿"
        },
        {
          "n": 3,
          "action": "本仓账本未被 e2e 写脏：只读链校验",
          "run": {
            "id": "C-03",
            "cmd": "{python} -m codist.ledger verify --full",
            "expect_exit": 0
          },
          "do": "本仓账本只读链校验",
          "intent": "green",
          "expect": "codist.ledger verify --full 退出 0，链尾 last_seq=259 与当前账本一致"
        },
        {
          "n": 4,
          "action": "全量回归",
          "run": {
            "id": "C-04",
            "cmd": "{python} -m unittest discover -s tests -t .",
            "expect_exit": 0
          },
          "do": "全量回归：unittest discover 跑整仓套件",
          "intent": "green",
          "expect": "unittest discover -s tests -t . 退出 0，1000+ 条用例全绿（以运行计数为准）"
        },
        {
          "n": 5,
          "do": "比较本仓账本在 e2e 前后的条数与链尾哈希，并跑 ledger verify --full：合法多追加一条也算被改动",
          "intent": "green",
          "expect": "test_ledger_unchanged 退出 0，前后 last_seq 与 last_hash 相同且 ledger verify --full 退出 0",
          "action": "本仓账本前后比较：跑 e2e 并断言事件条数/链尾哈希未变",
          "run": {
            "id": "C-05",
            "cmd": "{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_ledger_unchanged.py",
            "expect_exit": 0
          }
        },
        {
          "n": 6,
          "action": "M1 收口时的历史命令；不放进 evidence 重放",
          "run": {
            "id": "C-06",
            "cmd": "{python} -m codist.closure check --milestone M1",
            "expect_exit": 0
          },
          "do": "M1 收口时的历史命令（只读）",
          "intent": "green",
          "expect": "codist.closure check --milestone M1 退出 0，缺口 0"
        },
        {
          "n": 7,
          "action": "M1 收口时的历史命令；confirm 会写事件，不放进 evidence 重放",
          "run": {
            "id": "C-07",
            "cmd": "{python} -m codist.closure confirm --milestone M1",
            "expect_exit": 0
          },
          "do": "M1 收口时的历史写入命令（不在本仓重放）",
          "intent": "green",
          "expect": "codist.closure confirm --milestone M1 在隔离副本上退出 0；本仓 dry run 不执行写入，只记映射"
        }
      ],
      "done_when": {
        "evidence": [
          "C-01",
          "C-02",
          "C-03",
          "C-04",
          "C-05"
        ],
        "fail": [
          "C-03 通过但本仓账本链被写脏",
          "C-02 有红却只报“已知失败”"
        ]
      },
      "traces": {
        "prd": {
          "id": "PRD-0001",
          "rev": 33,
          "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
        },
        "req_refs": [
          "REQ-56"
        ],
        "ac_refs": [
          "AC-72"
        ]
      },
      "touches": [],
      "declarations": {
        "authority_of": [],
        "created": [
          {
            "path": "tests/test_contract_closure_e2e.py",
            "reason": "收口链路的 e2e 收据：串两个入口"
          },
          {
            "path": "dispatch/DRW-0003/receipt.md",
            "reason": "本图收口收据"
          }
        ]
      }
    }
  ],
  "forbidden": [
    ".git/**",
    "prd/**",
    "drawings/**",
    "reqdiscuss/**"
  ],
  "handover": [
    {
      "module": "ledger_core",
      "to_drawing": "DRW-0008",
      "to_task": "T03",
      "capability_ref": "operator@2026-11-02:thaw-handover#REQ-86"
    },
    {
      "module": "drawing_codes",
      "to_drawing": "DRW-0008",
      "to_task": "T03",
      "capability_ref": "operator@2026-11-02:thaw-handover#REQ-82"
    },
    {
      "module": "drawing",
      "to_drawing": "DRW-0008",
      "to_task": "T05",
      "capability_ref": "operator@2026-11-02:thaw-handover#REQ-85"
    },
    {
      "module": "closure_model",
      "to_drawing": "DRW-0010",
      "to_task": "T01",
      "capability_ref": "operator@2026-11-02:thaw-handover#REQ-86"
    },
    {
      "module": "closure",
      "to_drawing": "DRW-0010",
      "to_task": "T02",
      "capability_ref": "operator@2026-11-02:thaw-handover#REQ-87"
    }
  ],
  "confirmation": {
    "by": "supervisor",
    "at": "2026-11-17T19:32:21+08:00",
    "capability_ref": "operator@2026-11-17T19:30+08:00:A1-continue-DRW-0003#milestone-override",
    "drawing_hash": "fdfe111fb26f4ba517944e49ba13a242b4c4ee4fa6763bf019fc92a74be63342"
  }
}
```
