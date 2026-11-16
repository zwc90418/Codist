# DRW-0021 rev1 干跑记录（REQ-144 只读执行）

- 图纸：`drawings/DRW-0021.md` rev1，`drawing_hash` 前 8 位 `b8846454`
- 干跑 at：`2026-11-16T03:06:37+08:00`
- 执行窗口：`03:02:42`–`03:06:37`（`Asia/Shanghai`）
- 三轴：artifact_kind=drawing / stage=已出图未开工 / runner=只读
- 判定口径：REQ-144 干跑；`review=not_applicable`（不提交、不进提交门、不写评审记录、不跑 codex）
- `drawing_hash` 复算：`PYTHONPATH=src py -B -c "from codist import drawing_parse, drawing_schema; …"` 得全值
  `b8846454efb00449e4726335b3f610fa7526ece952866c6e0ce6965b84cc10a2`，与机器块
  `confirmation.drawing_hash` 逐字相同；`revision=1`、`schema=codist/drawing@7`、`milestone=M7`。
- 执行的只读命令与真实退出码（全部 `py -B` 禁字节码写入，`PYTHONPATH=src`；`{python}` 的真实解释器是
  `py` = Python 3.12.9）：

| # | 命令 | 真实退出码 |
|---|---|---|
| 1 | `py -B -m unittest tests.test_worker_contract.Channels` | 1（ImportError: test_worker_contract） |
| 2 | `py -B -m unittest tests.test_worker_contract.Lifecycle` | 1（ImportError） |
| 3 | `py -B -m unittest tests.test_worker_contract.Submit` | 1（ImportError） |
| 4 | `py -B -m unittest tests.test_worker_contract.Activation` | 1（ImportError） |
| 5 | `py -B -m unittest tests.test_worker_contract.DryRun` | 1（ImportError） |
| 6 | `py -B -m unittest tests.test_worker_contract.Teaching` | 1（ImportError） |
| 7 | `py -B -m unittest tests.test_worker_contract.Regression` | 1（ImportError） |
| 8 | `py -B -m unittest tests.activation.require_active.probe`（W-14 负例） | 1（ImportError: activation） |
| 9 | `py -B -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 |
| 10 | `py -B -m codist.doctor --skills` | 0（输出无五个模块名） |
| 11 | `py -B -m codist.ledger verify --schema --root tests/fixtures/audit/waived` | 0 |
| 12 | `py -B -m codist.ledger verify --schema --root tests/fixtures/m7/events-bad`（W-11 负例） | 2，但报 `E_LEDGER_MISSING`，不是 `E_LEDGER_SCHEMA` |
| 13 | `py -B -m codist.dispatch activate --drawing DRW-0001`（W-06 负例） | 0（无输出；不是期望的 2） |
| 14 | `py -B -m codist.dispatch --help` | 0（无输出，模块没有 CLI） |
| 15 | `py -B -c "import codist.worker_config"` / 共享诊断（`drawing_hash`、`flow_model.BLOCKED_CODES`、`code_registry.KNOWN_REJECT_CODES`、`review_checks.gates`、`DispatchSpec` 字段） | 1 / 均 0 |

- 未执行：`py -B -m codist.drawing check …`（通过时会写 `drawing.validated` 与图纸派生物，
  `src/codist/drawing.py:1082-1095`）。所以本记录**不含** `drawing check` 的裁决。

**豁免与不构成缺口的事项**：本段干跑是 `artifact_kind=drawing` / `stage=已出图未开工` / `runner=只读`，
**「必须已激活」与「有 current 任务」两条前置是 REQ-144 的豁免项，不是缺口**（本图 T04/AC-169 也把
"豁免激活与 current"写成合同）。可复核事实：`ledger/current.jsonl` 末条 `seq=247`，`DRW-0021` 只有一条
`drawing.validated`（seq247，`drawing_hash` 同上），**没有任何 `drawing.registered`**；
`drawings/REGISTRY.json` 里搜不到 `DRW-0021`。

**并发事实**：干跑期间有另一路同在工作区写文件（`reviews/DRW-0021.rev1.review.json`、
`src/codist/prd_revision.py` 03:04:14 等），不是本 worker 写的；本 worker 全程 `py -B`，写权只在
本文件与 `dispatch/DRY-RUN/`。

## 任务边界与判据映射

| 任务 | 目标 | 判据（run.cmd） | 当前仓库事实 | 预期（红/绿/不可判） |
|---|---|---|---|---|
| T01/1 | 通道组、优先级与 deferred 落点的 red 探针 | `py -m unittest tests.test_worker_contract.Channels`（expect 1） | `src/codist/channel_probe.py` 不存在；`tests/test_worker_contract.py` 不存在；实测 **1**，失败原文是 ImportError | 红（red 步，符合；但红的形态与 `expect` 的 AssertionError 不同） |
| T01/2 | Channels c1…c4：优先级串行、全失败 deferred（无 started/ended）、用组与优先级不符拒、worker 改通道拒并留 `capability.denied`（AC-170） | `py -m unittest tests.test_worker_contract.Channels`（expect 0） | 同上；`dispatch.once` 存在（`src/codist/dispatch.py:455`）但不调探针；`review_channel.py` 存在但无 `probe_serial` 可调；实测 **1** | 红（green 步，施工前应为红） |
| T02/1 | 阶段序列与提交合同的 red 探针（Lifecycle） | `py -m unittest tests.test_worker_contract.Lifecycle`（expect 1） | `src/codist/submit.py` 不存在；实测 **1**（ImportError） | 红（red 步，符合） |
| T02/2 | Lifecycle c1…c7：讨论豁免、缺报告拒、越级拒、stale 拒、提交→签署→注册通过、签署不判 stale、代码 reviewing 补齐（AC-167） | `py -m unittest tests.test_worker_contract.Lifecycle`（expect 0） | `submit#stage_chain` 不存在；`review_checks.gates` 可调用（提交门口径可复用）；实测 **1** | 红（green 步） |
| T02/3 | 提交门 findings 处理的 red 探针（Submit） | `py -m unittest tests.test_worker_contract.Submit`（expect 1） | `submit#submit_gate` 不存在；实测 **1** | 红（red 步，符合） |
| T02/4 | Submit c1…c11：无 @2 报告、P0/P1 未清、讨论豁免、argue、waive、stale、P2 移交与未接收（AC-168） | `py -m unittest tests.test_worker_contract.Submit`（expect 0） | 同上；实测 **1** | 红（green 步） |
| T03/1 | `drawing.activated` 与幂等键的 red 探针 | `py -m unittest tests.test_worker_contract.Activation`（expect 1） | `src/codist/activation.py` 不存在；`ledger_core` 闭集无 `drawing.activated`；实测 **1** | 红（red 步，符合） |
| T03/2 | Activation c1…c5：未激活拒派、同版本幂等、旧版不放行新版、非督导拒、手工与 tick 同事件（AC-175） | `py -m unittest tests.test_worker_contract.Activation`（expect 0） | `activation#activate`/`require_active` 不存在；`dispatch.main` 不存在（见缺口 3）；实测 **1** | 红（green 步） |
| T04/1 | 只读 runner 与豁免路径的 red 探针 | `py -m unittest tests.test_worker_contract.DryRun`（expect 1） | `src/codist/dry_run.py` 不存在；实测 **1** | 红（red 步，符合） |
| T04/2 | DryRun c1…c5：未激活可干跑、写权 runner 拒、记录晚于注册拒、写仓库拒、未注册图纸完整成功路径（AC-169） | `py -m unittest tests.test_worker_contract.DryRun`（expect 0） | `dry_run#run` 不存在；本记录是**手工只读执行**的等价物，不是该模块产出；实测 **1** | 红（green 步） |
| T05/1 | 教学增量与复跑证据判定的 red 探针 | `py -m unittest tests.test_worker_contract.Teaching`（expect 1） | `src/codist/teaching.py` 不存在；实测 **1** | 红（red 步，符合） |
| T05/2 | Teaching c1…c4（AC-177） | `py -m unittest tests.test_worker_contract.Teaching`（expect 0） | `teaching#require_increment` 不存在；实测 **1** | 红（green 步） |
| T05/3 | M6 收口夹具：教学门不追溯 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed`（expect 0） | `closure.check` 存在；夹具存在；实测 **0**（输出 L0/L1 与摘要） | 绿（今天已成立） |
| T06/1 | 回归 Channels（AC-170/c1…c4） | `py -m unittest tests.test_worker_contract.Channels`（expect 0） | 同 T01/2；实测 **1** | 红（green 步） |
| T06/2 | 回归 Lifecycle（AC-167） | `py -m unittest tests.test_worker_contract.Lifecycle`（expect 0） | 同 T02/2；实测 **1** | 红（green 步） |
| T06/3 | 回归 Submit（AC-168） | `py -m unittest tests.test_worker_contract.Submit`（expect 0） | 同 T02/4；实测 **1** | 红（green 步） |
| T06/4 | 回归 Activation（AC-175） | `py -m unittest tests.test_worker_contract.Activation`（expect 0） | 同 T03/2；实测 **1** | 红（green 步） |
| T06/5 | 回归 DryRun（AC-169） | `py -m unittest tests.test_worker_contract.DryRun`（expect 0） | 同 T04/2；实测 **1** | 红（green 步） |
| T06/6 | 回归 Teaching（AC-177） | `py -m unittest tests.test_worker_contract.Teaching`（expect 0） | 同 T05/2；实测 **1** | 红（green 步） |
| T06/7 | 回归 M6 收口夹具 | `py -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed`（expect 0） | 实测 **0** | 绿（今天已成立） |
| T06/8 | doctor 自检面看见五个新模块（X-01） | `py -m codist.doctor --skills`（expect 0） | 命令实测 **0**，但输出只有 5 片 skill 行数 + 路由 + "32 条 `{python} -m codist.*` 引用全部被工具支持"；**没有任何模块清单段**，`doctor.py` 里也零处引用这五个模块 | 不可判（退出码对上、判据 token 无落点） |
| T06/9 | 既有账本 schema 仍通过 | `py -m codist.ledger verify --schema --root tests/fixtures/audit/waived`（expect 0） | 夹具存在；实测 **0**（"11 字段 / 39 条 / 2 事件"） | 绿（今天已成立） |
| T06/10 | Regression：doctor 清单 + `drawing.activated` 闭集两组断言（X-02） | `py -m unittest tests.test_worker_contract.Regression`（expect 0） | 类不存在；`ledger_core` 闭集无该事件；实测 **1** | 红（green 步） |

### 任务字段（task_id / done_when / expected / must_not / deliverables / traces）

- **T01**（build，REQ-145；AC-170）：`done_when.evidence`=C-01/C-02；`expected`=X-01（run C-02）；
  `must_not` 4 条（不为 worker 另造通道机制、全失败不得写 started/ended 或耗预算、worker 不得改配置/选组、
  组不得只有供应商+模型）；`deliverables`=D-01 `channel_probe.py`、D-02 `dispatch.py`（once 接探针）、
  D-03 Channels 类、D-05 `review_channel.py`（调用适配）、D-04 收据；`traces`=PRD rev33 `133accf1…`、
  REQ-145、AC-170。
- **T02**（build，REQ-142、REQ-143；AC-167、AC-168）：evidence=C-01…C-04；expected=X-01（C-02）/X-02（C-04）；
  must_not 5 条（不得只判"有没有 report"、不得 P1 未清先收 P2、不得把提交门套到代码 worker/讨论阶段、
  签署不得判 stale、不得接受 @1 或哈希不符的报告）；deliverables=D-01 `submit.py`、D-02 Lifecycle+Submit 类、
  D-03 收据；traces=REQ-142/143、AC-167/168。
- **T03**（build，REQ-150；AC-175）：evidence=C-01/C-02；expected=X-01（C-02）；must_not 4 条
  （幂等键不得只含 id、非督导不得写 activated、激活判定不得写进手工命令、不得为干跑补激活事件）；
  deliverables=D-01 `activation.py`、D-02 `dispatch.py`（`activate` 子命令）、D-03 Activation 类、
  D-04 收据、D-05 `ledger_core.py`、D-06 `ledger_shapes.py`；traces=REQ-150、AC-175。
- **T04**（build，REQ-144；AC-169）：evidence=C-01/C-02；expected=X-01；must_not 4 条（干跑不得写仓库/
  提交/要求报告、不得"先激活再干跑"、记录不得落机器块或 confirmation、不得复用可写 runner）；
  deliverables=D-01 `dry_run.py`、D-02 DryRun 类、D-03 收据；traces=REQ-144、AC-169。
- **T05**（build，REQ-152；AC-177）：evidence=C-01/C-02/C-03；expected=X-01（C-02）/X-02（C-03）；
  must_not 4 条（不得只收"已更新"声明、不得把教学债降级 P3/免 owner、不得追溯 M6、worker 不得自判）；
  deliverables=D-01 `teaching.py`、D-02 `closure.py`、D-03 Teaching 类、D-04 收据、
  D-05 既有夹具 `tests/fixtures/review/p2-debt/closed`；traces=REQ-152、AC-177。
- **T06**（integration，回归 AC-170、AC-175）：evidence=C-01…C-10；expected=X-01（C-08）/X-02（C-10）；
  must_not 4 条（新模块不得只进 docs、不得抢登 DRW-0020 的 `dispatch.started/deferred`、两份 docs 不得
  各写一套口径、不得声称六个 AC 已通过）；deliverables=D-02 `doctor.py`、D-03 Regression 类、
  D-04 `docs/WORKER.md`、D-05 `docs/DISPATCH-TEMPLATE.md`、D-06 收据、D-07 既有夹具 `tests/fixtures/audit/waived`；
  traces=REQ-145/150、AC-170/175。

### wiring 负例（16 条）的真实退出码

- 13 条指向 `tests.test_worker_contract.<Class>.<method>`（W-01/02/03/04/05/07/08/09/10/12/13/15/16），
  今天一律退 **1**（ImportError），不是各条声明的 `E_*`。
- W-06 `py -m codist.dispatch activate --drawing DRW-0001`：实测 **0**（期望 2）—— `dispatch` 模块没有
  `main`，也没有 `if __name__` 入口，`-m` 只是把模块导入后静默退出。
- W-11 `py -m codist.ledger verify --schema --root tests/fixtures/m7/events-bad`：实测 **2**（期望 2），
  但报的是 `E_LEDGER_MISSING: current.jsonl seq=1: 账本前段不可用`，不是期望的 `E_LEDGER_SCHEMA`。
- W-14 `py -m unittest tests.activation.require_active.probe`：实测 **1**（期望 0），`tests/activation/` 不存在。
- 绑定的码本身已登记（`KNOWN_REJECT_CODES` 实测 True）：`E_FIELD_MISSING`、`E_FIELD_OUT_OF_RANGE`、
  `E_CAPABILITY`、`E_REVIEW_RECORD_STALE`、`E_REVIEW_DEBT_SHAPE`、`E_DOCTOR_MISSING`、`E_LEDGER_SCHEMA`。

## 缺口

1. 缺口 1：五个新模块全部不存在 —— `src/codist/channel_probe.py`、`submit.py`、`activation.py`、`dry_run.py`、`teaching.py` 都不在 `src/codist/` 里（逐项 `Test-Path` = False），`dispatch.once` / `closure.check` / `ledger_core.validate_payload` / `doctor.check_skills` 虽在，但都没有本图要的接线。19 条 green 判据现在全红。（处置：顺延到 T01–T05 各自 D-01/D-02。）
2. 缺口 2：`tests/test_worker_contract.py` 不存在 —— 本图 T01 的 `created` 登记"路径归属"，但文件**由 DRW-0020 首建**（§3）；两图今天就都能出图、都指向同一份尚不存在的文件，19 条指向该文件的步骤命令一律退 1（ImportError），另外 4 条走 CLI/夹具的步骤（`T05/3`、`T06/7`、`T06/8`、`T06/9`）退 0。（处置：顺延 —— 施工顺序必须是 DRW-0020 先建文件、本图只追加 `Channels/Lifecycle/Submit/Activation/DryRun/Teaching/Regression` 七个类；这条与 DRW-0020 缺口 2 是同一事实。）
3. 缺口 3：`codist.dispatch` 没有可执行入口 —— `dispatch.py` 里没有 `def main`、也没有 `if __name__` 保护（grep 零命中）；`py -B -m codist.dispatch --help` 实测 **0 且无输出**，`py -B -m codist.dispatch activate --drawing DRW-0001` 实测 **0**（W-06 期望 2 且要 `E_FIELD_MISSING`）。这条负例今天**碰巧"不是 2"**，不能被当成"红得对"。（处置：顺延到 T03 —— `dispatch#main` 是该任务的 `produces`；W-06 只有在 `main` 落地后才能作为负例成立。）
4. 缺口 4：`tests/fixtures/m7/events-bad/` 不存在（T06 的 `created` 才建它）—— `py -B -m codist.ledger verify --schema --root tests/fixtures/m7/events-bad` 实测退 **2** 但报 `E_LEDGER_MISSING`（账本前段不可用），与 W-11 绑的 `E_LEDGER_SCHEMA` 不是同一个拒绝点。**退出码对上、码不对**，今天不能记绿。（处置：顺延到 T06 —— D-03 + D-05 夹具落地后重跑并逐字核对拒绝码。）
5. 缺口 5：`drawing.activated` 既不在 `ledger_core` 的事件闭集（只有 `dispatch.requested`/`dispatch.ended`，能力表也只有这两条给 supervisor），也不在 `ledger_shapes` 的 payload 形状表里；T03 的 D-05/D-06 是这两处的唯一落点。（处置：顺延到 T03 —— 闭集与形状先进，Activation 类才真写得进账本。）
6. 缺口 6：M7 新码在 `src/` 里**零出现**：`E_SUBMIT_NO_REVIEW`、`E_SUBMIT_OPEN_FINDING`、`E_SUBMIT_DISPUTED`、`E_STAGE_SKIP`、`E_DISPATCH_NO_STAGE`、`E_DRAWING_NOT_ACTIVE`、`E_CHANNEL_PRIORITY_MISMATCH` 与 `BLOCK_ROUTE_MISMATCH` 全都没有定义，`KNOWN_REJECT_CODES` 里也没有；`code_registry` 也不在 ARCH rev19 的模块表里。（处置：需要督导决策 —— 图纸 §7.1 把登记列为 M7 收口债（owner=supervisor、到期 M7 收口前），干跑照抄该处置；"负例绑已登记码 + `negative_case` 写清新码对应关系"的做法本身可复核，但新码到底登记还是降级判据，本干跑不代决。）
7. 缺口 7：EP-08 / C-08 的判据形状与命令语义不一致 —— `py -B -m codist.doctor --skills` 实测 **0**，输出是"5 片 skill 行数 + 路由 + 32 条 `{python} -m codist.*` 引用全部被工具支持"，**没有模块清单段**；`doctor.py` 里对 `channel_probe`/`submit`/`activation`/`dry_run`/`teaching` 零处引用。（处置：需要督导决策 —— 验收要求"输出含五个模块名"，而 `--skills` 今天只统计 skill 切片；是扩 `--skills` 还是新增 `--modules` 类子命令，需在 T06 施工前定；D-02 只写了"纳入清单"没写落在哪个子命令。）
8. 缺口 8：两条"既有夹具"判据今天已经绿，不需要施工 —— `tests/fixtures/review/p2-debt/closed` 存在且 `codist.closure check --milestone M6 --root …` 实测 **0**；`tests/fixtures/audit/waived` 存在且 `codist.ledger verify --schema --root …` 实测 **0**。（处置：已处置 —— 只登记为"现在绿"，施工轮复跑保留即可。）
9. 缺口 9：三条跨图前置 `package_installed(codist.worker_config/worker_receipt/worker_runtime)` 今天**真实为假**（`import codist.worker_config` 实测退 1）；`depends_on` 的跨图写法在 DRW-0020 注册前会报 `E_DEPEND_UNKNOWN_DRAWING`。（处置：顺延 —— DRW-0020 注册后由督导升级成 `depends_on DRW-0020/Txx`，与 §3/§7.4 一致；本图不提前写指不到的边。）
10. 缺口 10：`review_channel.py` 存在但不调用 `channel_probe.probe_serial`（该符号不存在），D-05 的"只改调用点、不复制优先级算法"在符号落地前无法执行；`probe_serial` 的"同一函数、两组配置"对账也没有可复核对象。（处置：顺延到 T01。）
11. 缺口 11：`docs/WORKER.md` 被两图同时认领且方向相反 —— 本图 T06/D-04 说"按 REQ-140…152 更新"，DRW-0020 T06/D-01 说"新建"同一路径；文件今天不存在（`Test-Path` = False），而本图 T06 的 `created` 只登记了 `tests/fixtures/m7/events-bad/`，没有这条路径的归属约定。（处置：需要督导决策 —— 归 DRW-0020 建、本图只追加，或反过来；并在两图 `created` 里对齐，否则并行施工会互相覆盖。）
12. 缺口 12：AC-169 的执行体 `dry_run#run` 不存在 —— 本记录是**按 REQ-144 合同手工只读执行**的产物，不是 `codist.dry_run` 跑出来的；记录本身已满足"绑 hash8 + `at` + 三轴 + 缺口"的形状，但它不证明 `dry_run` 模块存在，也不证明 AC-169 已通过。（处置：已处置 —— 本记录即"注册前干跑"证据；T04 施工后由工具复跑一次并与本记录对照，`review` 仍记 `not_applicable`。）

## 缺口处置表

| # | 处置 | 证据/去向 |
|---|---|---|
| 1 | 顺延 T01–T05（各 D-01/D-02） | 五个 `src/codist/*.py` `Test-Path` 全 False；命令表 #1–#8、#15 实测退 1 |
| 2 | 顺延：DRW-0020 先建文件，本图只追加七个类 | `tests/test_worker_contract.py` = False；命令表 #1–#8 的 ImportError 原文；与 DRW-0020 缺口 2 同一事实 |
| 3 | 顺延 T03（`dispatch#main` 是它的 produces） | `grep 'def main|__main__' src/codist/dispatch.py` 零命中；命令表 #13 = 0、#14 = 0 且无输出 |
| 4 | 顺延 T06（D-03 夹具 + D-05 回归），落地后重跑核对码 | 命令表 #12 = 2 且报 `E_LEDGER_MISSING`；`Test-Path tests/fixtures/m7/events-bad` = False |
| 5 | 顺延 T03（D-05 `ledger_core` + D-06 `ledger_shapes`） | `src/codist/ledger_core.py:83-84`、`:141-142`；`ledger_shapes` 无 `drawing.activated` |
| 6 | 需要督导决策：新码登记口径或降级判据；照抄 M7 收口债 owner/到期 | 七个码在 `KNOWN_REJECT_CODES` 实测 False；`grep` 在 `src/` 零命中；图纸 §7.1 |
| 7 | 需要督导决策：模块清单落 `--skills` 还是新子命令 | 命令表 #10 = 0 且输出无模块名段；`grep` `doctor.py` 对五模块零引用 |
| 8 | 已处置：只登记"现在绿"，施工轮复跑 | 命令表 #9 = 0、#11 = 0；两个夹具目录 `Test-Path` = True |
| 9 | 顺延：DRW-0020 注册后升级为 `depends_on DRW-0020/Txx` | `import codist.worker_config` = 1；图纸 §3/§7.4 |
| 10 | 顺延 T01（`probe_serial` 落地后只改调用点） | `review_channel.py` 存在；`channel_probe.py` `Test-Path` = False |
| 11 | 需要督导决策：`docs/WORKER.md` 归属与追加顺序 | `Test-Path docs/WORKER.md` = False；两图 T06 的 D-04/D-01 指向同一路径 |
| 12 | 已处置：本记录即证据；T04 施工后由工具复跑对照 | 本文件头部 hash8/`at`/三轴；`dry_run.py` `Test-Path` = False |

## rev2 干跑

- 图纸：`drawings/DRW-0021.md` **rev2**，机器块 `drawing_hash` 前 8 位 `d253d48a`
  （全值 `d253d48a141104210125149e847d5387ed54c9ce445becc4968cbe40b2417a4a`）。
- 本段 `at`：`2026-11-17T01:18:48+08:00`（`Asia/Shanghai`）。执行顺序可核：rev2 评审记录
  `reviews/DRW-0021.rev2.review.json` 先落盘；本段在它之后、**督导注册之前**执行。干跑开始时账本
  末条是 `seq=249`（`operator.override`，2026-11-16T17:01:27Z）；最后一次 `milestones.confirmed`
  是 `seq=248`；没有 `DRW-0021` rev2 的 `drawing.validated`。
- 隔离副本：`%TEMP%\codist-dryrun-20261117-011832`（`%TEMP%` 下；复制 `src / tests / prd / arch / ledger / drawings /
  reviews / docs / skills / reqdiscuss` 与两图 dispatch 目录；排除 `.git`、`run`、`__pycache__`、
  日志）。三轴：`artifact_kind=drawing` / `stage=已出图未开工` / `runner=只读`。
- 不写真账本：真实 `ledger/current.jsonl` 的 sha256 在干跑前后同为 `304c5e25f74cdbe39b2ca852551fdb0be0cf7eee7e7806901c31a0c59338a142`；
  副本内的账本另行计算，不回流。
- 解释器：`{python}` = `py`（Python 3.12.9）；全部 `py -B`，`PYTHONPATH=src`。

### 步骤命令与真实退出码（23 步，逐任务）

| # | 任务/步 | 命令 | exit | 这一步现在能跑到哪 |
|---|---|---|---|---|
| 1 | T01/1（red，expect 1） | `{python} -m unittest tests.test_worker_contract.Channels` | 1 | red 步：exit 1；失败形态是 `AttributeError`，不是 `AssertionError`；AttributeError: module 'tests.test_worker_contract' has no attribute 'Channels' |
| 2 | T01/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Channels` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Channels' |
| 3 | T02/1（red，expect 1） | `{python} -m unittest tests.test_worker_contract.Lifecycle` | 1 | red 步：exit 1；失败形态是 `AttributeError`，不是 `AssertionError`；AttributeError: module 'tests.test_worker_contract' has no attribute 'Lifecycle' |
| 4 | T02/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Lifecycle` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Lifecycle' |
| 5 | T02/3（red，expect 1） | `{python} -m unittest tests.test_worker_contract.Submit` | 1 | red 步：exit 1；失败形态是 `AttributeError`，不是 `AssertionError`；AttributeError: module 'tests.test_worker_contract' has no attribute 'Submit' |
| 6 | T02/4（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Submit` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Submit' |
| 7 | T03/1（red，expect 1） | `{python} -m unittest tests.test_worker_contract.Activation` | 1 | red 步：exit 1；失败形态是 `AttributeError`，不是 `AssertionError`；AttributeError: module 'tests.test_worker_contract' has no attribute 'Activation' |
| 8 | T03/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Activation` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Activation' |
| 9 | T04/1（red，expect 1） | `{python} -m unittest tests.test_worker_contract.DryRun` | 1 | red 步：exit 1；失败形态是 `AttributeError`，不是 `AssertionError`；AttributeError: module 'tests.test_worker_contract' has no attribute 'DryRun' |
| 10 | T04/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.DryRun` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'DryRun' |
| 11 | T05/1（red，expect 1） | `{python} -m unittest tests.test_worker_contract.Teaching` | 1 | red 步：exit 1；失败形态是 `AttributeError`，不是 `AssertionError`；AttributeError: module 'tests.test_worker_contract' has no attribute 'Teaching' |
| 12 | T05/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Teaching` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Teaching' |
| 13 | T05/3（green，expect 0） | `{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | 退 0：`M6 判据：L0 1 REQ / 1 AC；L1 1 任务证据 / 1 AC 证据`，`缺口 0`，夹具已绿 |
| 14 | T06/1（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Channels` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Channels' |
| 15 | T06/2（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Lifecycle` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Lifecycle' |
| 16 | T06/3（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Submit` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Submit' |
| 17 | T06/4（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Activation` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Activation' |
| 18 | T06/5（green，expect 0） | `{python} -m unittest tests.test_worker_contract.DryRun` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'DryRun' |
| 19 | T06/6（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Teaching` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Teaching' |
| 20 | T06/7（green，expect 0） | `{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | 退 0：`M6 判据：L0 1 REQ / 1 AC；L1 1 任务证据 / 1 AC 证据`，`缺口 0`，夹具已绿 |
| 21 | T06/8（green，expect 0） | `{python} -m codist.doctor --skills` | 0 | 退 0：只输出 5 片 skill 行数 + 路由 + `32 条 {python} -m codist.* 引用全部被工具支持`，**没有模块清单段**（判据 token 无落点） |
| 22 | T06/9（green，expect 0） | `{python} -m codist.ledger verify --schema --root tests/fixtures/audit/waived` | 0 | 退 0：`封套 11 字段 / 39 类 / 2 事件`，既有账本 schema 仍通过 |
| 23 | T06/10（green，expect 0） | `{python} -m unittest tests.test_worker_contract.Regression` | 1 | green 步：exit 1；AttributeError: module 'tests.test_worker_contract' has no attribute 'Regression' |

### 结论口径

- 六条 red 探针都退 1，但失败形态是 `AttributeError`（`tests/test_worker_contract.py` 存在、
  类不存在），不是 `expect` 写的 `AssertionError`；实现与探针都还没落地。
- 指向 `tests/test_worker_contract.<Class>` 的 19 条步骤（6 条 red + 13 条 green）全部退 1，
  失败形态同上，不是 `AssertionError`。
- `T05/3`、`T06/7`（M6 收口夹具）、`T06/8`（`doctor --skills`）、`T06/9`（既有账本 schema）
  今天退 0；`T06/8` 的判据 token 仍无落点，按“退出码对上、输出无模块清单”记为不可判，见缺口 7（rev1）。
- 本段**不**执行 `codist.drawing check`（会写 `drawing.validated`），也不提交、不进提交门、
  不跑 codex；`review=not_applicable`。

### rev2 缺口

rev1 的 1–12 条缺口与处置**保留**；其中缺口 2 的「`tests/test_worker_contract.py`
不存在」已被下面的缺口 13 更新（文件已存在但缺类），其余事实与处置仍成立：五个新模块仍不存在、
`dispatch#main` 仍不存在、`drawing.activated` 仍未进闭集、`tests/fixtures/m7/events-bad/` 仍未建、
`doctor --skills` 仍无模块清单、两个既有夹具仍绿；本轮新增只有一条，因为共享契约测试文件的
**事实变了**（rev1 记“不存在”，本轮记“存在但缺类”）：

13. 缺口 13：`tests/test_worker_contract.py` 已经存在（17786 字节，2026-11-16 20:50），但里面只有
    `ReviewEntry` / `CodeTypeBoundary` 两个类；本图需要的 `Channels / Lifecycle / Submit / Activation /
    DryRun / Teaching / Regression` 七个类一个都没有。23 条步骤里 19 条指向该文件的类，实测退 1，
    失败原文是 `AttributeError: module 'tests.test_worker_contract' has no attribute '<Class>'`，
    **不是**各步 `expect` 写的 `AssertionError`。（处置：顺延到 T01 —— 本图只在 DRW-0020 首建的
    文件里追加七个类区段，不整文件重写；与 §3 的测试文件归属一致。证据：命令表 #1–#12、#14–#19、
    #23 的 `AttributeError` 原文；`ast` 读出的类名只有 `ReviewEntry` / `CodeTypeBoundary`。）


### rev2 缺口处置表

| # | 处置 | 证据/去向 |
|---|---|---|
| 13 | 顺延到 T01：在 DRW-0020 首建的契约测试文件追加七个类区段，不整文件重写 | 19 条命令的 `AttributeError` 原文；`tests/test_worker_contract.py` = True（17786 字节）；`ast` 类名 `ReviewEntry`/`CodeTypeBoundary` |
