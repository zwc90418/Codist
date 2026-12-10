# 双机交接（codist）

> 更新时间：**2026-11-29（M9 收口后）**。分支 `main`；交接 HEAD 一律以 `git rev-parse HEAD` 为准（§1 的 hash 只是本文写入时的快照）。
> 本文写"换机后怎么继续"，以及**当前哪些事没做完、为什么**。旧的设计史看 `docs/HANDOFF.md`；派工与评审判据看 `docs/HANDOFF-SUPERVISOR.md`；未关闭项看 `dispatch/M1-CLOSE/issue-inventory.md`。
> 仓库内不写机器路径、主机名、凭据：本文一律用 `{python}`、`<仓库根>`、`$DSH_HOME` 这类占位。
> **下一棒督导先读本页 §「M9 已收口」与 `dispatch/RUN12B/worker-report.md`**（接手时状态、本轮做完什么、遗留全部转入 M10）。
> **2026-12-05 操作员新增，后续各班必守**：每个任务正式 `task.accepted` 后，立即按 [`docs/roles/SUPERVISOR.md`](docs/roles/SUPERVISOR.md) §5.1 完成提交、push、向 `main` 开 PR、合并，并确认本地 `main` 与 `origin/main` 同一 SHA；未完成不得开下一任务或收口。交班必须显式告知，接班者复述、前任核对后方可推进。本文旧状态仅为历史快照。
>
> **2026-12-11 最新通道覆盖**：全部 worker 第一 Codex `gpt-6.2-sol/xhigh`、第二 agy Neon `xhigh`；全部 review 第一 Codex `gpt-6.2-astra/xhigh`、第二 Codex `gpt-6.2-sol/xhigh`。操作员明确 xhigh/extra high 均为思考强度；agy CLI 的 Neon xhigh 档位以 `gemini-4-neon-xhigh` slug 承载，适配器已省略冗余 effort 参数。任意任务两轮不收敛转只读独立调查；云端审计推送不自动暂停推进。以 `.codist/agents.json` 与 `dispatch/M10/operator-authorizations.md` 最新记录为准。
>
> **调查后备（2026-12-05 已验证）**：首选 agy / `gemini-4-carbon-high` / high / 只读；仅当 agy 额度耗尽时，可用 Claude Code / `claude-fable-5-2` / high / 只读。该后备不替换 astra 评审或 sol 施工主通道；凭据只从用户配置/环境读取。执行与零写入模式见督导篇 §2.3，接班者必须一并复述。
>
> **M10C 生命周期 helper（2026-12-05 rev3）**：受支持入口改为 `scripts/ledger_task_event.py`；旧 `dispatch/M9/ledger_task_event.py` 仅保留为历史，REQ-210 生效后不得再使用。接班者不得按旧交接命令补写任务事件。
>
> **2026-12-10T16:51:55+08:00 历史停点**：DRW-0064/T01 仍未验收。Repair 3 包一修正后，督导动态探针确认 R-33（P1）：ARCH committed 同端点记录与投影一致性篡改仍被接受。操作员当时明确“将代码现状推一次 PR 然后停下来”；PR #6 后续已合并，R-33/R-26 已在稳定基线中关闭。
>
> **2026-12-11T00:28:56+08:00 当前交接点**：活动任务仍为 DRW-0064/T01，尚未正式 accepted；Batch 3c 已提交并推送为 `batch3-evidence-waiver@4af15fa3`，PR #9 尚未创建。下一任督导先读 `dispatch/M10/HANDOFF-SUPERVISOR-r7.md`，只读复述并等待操作员确认方向；不得直接派 T02、合并 PR 或追加正式收口事件。

## M9 已收口（2026-11-29）

- **范围**：REQ-08/11/169 + REQ-170…181 —— 机器督导常驻运行时（2s tick 与 15m/1h/3h 退避、findings 裁决与 repair 插入、单实例守护锁与孤儿在途对账、1 激活 + 有序 pending 图纸队列与 repair 压栈、`.done.json` 终态分流与 Pull/Push 双栈唤醒、开工前 preview 与非常规直写、`agents.json` supervisor 段、一屏简报、代决权与四禁区硬拦、K 次不收敛阶梯熔断、仓外租约 epoch 与温/冷双模交接、临时单独任务读写排他）与 `ledger query` 历史检索 / `stage=close` 的 L4 清债台账。
- **收口事实**：`codist.closure confirm --milestone M9` **缺口 0**，`milestone.closed` **seq 1280**；收口后复查抓到一条状态依赖用例（`test_next_stage` 读真实仓，M9 一收口 `select_stage` 换阶段就翻红），修好后同日**重收口 seq 1281**（`evidence_digest 31d2fc39…`）。241 条任务证据 / 17 条 AC 证据 / L0 15 REQ。账本 HEAD **1281**（同日补账：plan rev31 seq 1282、`DRW-0044/T01` 承接边 seq 1283，当前 HEAD **1283**）。
- **一个必须知道的限制**：`evidence_digest` 把每条证据的 `output_sha256` 算进历史比对键，而部分用例输出里带 `%TEMP%` 随机目录名，归一化没抹干净 → **同一份树两次收口会得到不同摘要**（今晚 1280→1281 就是这么来的；M4 当年 seq175/176 两次重收口大概率同因）。这不是数据损坏，但它让"收口可复跑"目前只能验到"缺口 0、退出码一致"，验不到摘要逐字相等。已列 M10-D10。
- **对象**：`PRD-0001` **rev47**（`prd.registered` seq 1134）、`ARCH-0001` **rev48**（`arch.registered` seq 1138）、图纸 `DRW-0042`…`DRW-0047`（DRW-0047 已到 **rev6**，`drawing.validated` seq 1274）。
- **收口期破解的六条「时间旅行」缺口**：不是六条同类误报。astra 只读审计（`run/investigations/ASTRA-gate-audit/audit.md`）核出：4 条是**受理门与收口门口径不同**（红门模块被更宽的绿命令覆盖，命令串不逐字相等），1 条是 `DRW-0043/T01` 已 `task.skipped`（seq 1118，superseded_by `DRW-0046/T01`），1 条是 `DRW-0044/T01` 只注册未受理。处置：按原红命令今日复跑（5 条全 0，含 sha256）写进 `docs/closure/replay-basis/M9.json`，由 `plan_inputs.apply_replay_basis` 翻译成**同命令绿灯配对**，判据一行未改（`closure_model.py` 零改动）。记录见 `dispatch/M9/GATE-CONSISTENCY/README.md`。
- **同一轮修掉的三处真缺陷**：① `review_debt._pending_text` 无条件读不存在的 `P2-DEBT.json.pending`，被只读面读取白名单判违规（`test_ledger_view`）；② `tests/support.py` 债务快照陈旧 68 → **76**（M9 新图与 ARCH rev47/48 占位债）；③ `EVIDENCE_TIMEOUT` 120 → **300**（12 模块套件实测 113.5s、15 模块实测 106.4s，120s 只剩 5% 余量，隔离副本里必超时，表现为「无退出码」）。
- **冷启动复核 RUN12B**：codex 通道（`gpt-6.2-sol`/high）在沙箱 `codist_run12` 从四事件前缀起跑，`run/gates.log` 6 调用 / 2 非零，注册 `DRW-0001` rev1（`drawing_hash 7ff67788…`）；终态自评审两轮都没出结论（app-server `os error 5`、TLS `Invalid peer certificate: UnknownIssuer`），`run.json.review` 如实记 `not_run`。记录见 `dispatch/RUN12B/run.json`。
- **通道现状**：worker p1 `codex/gpt-6.2-sol`、p2 `agy/gemini-4-neon-high`；评审 p1 `codex/gpt-6.2-astra`、p2 `agy/gemini-4-carbon`（`.codist/agents.json`）。agy 额度接近告罄，剩余工作按操作员 2026-11-29 指示全部走 codex。
- **记账债（不影响 M9 判据，但下一棒要接）**：
  1. `DRW-0047/T05` **已受理（2026-11-29，seq 1286）**：三处夹具修复由 codex worker 落地（`tests/test_supervisor_wake.py:92-98/137/198-199`，与 `task.diff` 逐字一致）。受理依据是**宿主三绿**（C-01 `tests.test_supervisor_budget` 15/15 exit 0 / 20.9 s、C-02 30/30 exit 0、C-03 exit 0，证据在 `dispatch/DRW-0047/T05/run/host-verify/`）＋**独立只读评审** `reviews/D-manual-20261129-host.json`（codex `gpt-6.2-astra`，三透镜 arch/biz/break 全 accepted、findings 0）。两次派工 C-01 红是 **codex 沙箱只放开 `--cd`、写不进系统临时目录**（D7）。⚠ 傍晚写进 guidance 的规避法（`TEMP → run\tmp`）**已撤回**：临时工程落仓内会让 `project_root` 解析到真实仓，不带 `--timeout-s` 的 `supervisor wait` 又是无限等待，套件会挂死（栈见 `C-01-hang-stack.txt`）。**这次是靠操作员授权的手工收尾（宿主取 C-01 + 独立评审 + 受理）绕过去的**；`codist.next` 已指向 M10 出图，没有按「图纸 + 任务」重派的入口，这条缺口记为 D11。`DRW-0047/T01` 已在 **seq 1210** 以 `task.skipped(kind=superseded, superseded_by=DRW-0047/T03)` 收尾（操作员 `f01-spec-narrow` 授权），不是遗留。详见 `dispatch/DRW-0047/T05/supervisor-note.md`、`docs/M10-BACKLOG.md` D11/D12。**`DRW-0047` 已于 seq 1287 关图（rev6，收口任务 T05）**：M9 的 23 张图 22 张已收口，只剩 `DRW-0044`（收口任务 T01 是 skipped，按现行 `drawing.close` 规则永远关不了，见 M10-BACKLOG E）。
  2. `DRW-0044/T01 → DRW-0046/T01` 的承接边**已入账**：`task.skipped(kind=superseded, superseded_by=DRW-0046/T01)` **seq 1283**（补上 0043/T01 → 0044/T01 → 0046/T01 三跳），`ledger verify --full` 通过。
  3. `docs/closure/replay-basis/M9.json` 是**过渡机制**（人工签署依据）：M10 把受理版规则钉进 `task.accepted.basis` 后应删除它。
- **M9 收口后的 plan 债已清（2026-11-29，seq 1282）**：`milestones.confirmed` **rev31** 把 `prd` pin 由 rev40 升到 **rev47**（`71a06c7e…`）、`arch` pin 由 rev34 升到 **rev48**（`ff416d9b…`），三方 pin 逐对一致（影响面 `gate=channel① impact minor`）；`REQ-182` 归入**新增的 M10**（不进 M9：M9 的收口事实按 15 REQ / 17 AC 成立，事后回填等于改写已收口的里程碑）。`codist.next` 因此由「done」变成「写 M10 的第一张图纸并注册」（`stage=drawing`）；M10 = 门禁一致性 + 带债授权 + 10 条运行时/记账缺陷，清单见 `docs/M10-BACKLOG.md`，`M10` 的 `req_refs` 目前只有 `REQ-182`。
- **下一棒**：先读 `docs/M10-BACKLOG.md`（过度工程与制度债的清单与优先级）、`dispatch/M9/GATE-CONSISTENCY/README.md`、`run/investigations/ASTRA-gate-audit/audit.md`，再立 M10 图纸。

## M4 已收口（2026-11-06）

- M4 = REQ-72 + 91–101；`ARCH-0001` **rev4**（`arch.registered` **seq171**）、plan **rev10**（`milestones.confirmed` **seq172**）、`DRW-0014` rev1（`drawing.validated` **seq173**）、M4 收口 `milestone.closed` **seq174**；A3/A7 的测试增长使全量证据两次漂移，同日重收口 **seq175** / **seq176**（最新 `evidence_digest=b5e51ec8…`），账本 **176**。
- `closure check --milestone M4` → `closed:true / gaps:[] / event_digest_matches:true`（12 REQ / 17 AC / 42 条任务证据）；全量 **2147 tests OK**；13 张图 `--stage list` 全 0；`arch check` / `milestones check` / `plan --check` / `prd_revision scan` / `claims --strict` / `sources` / `ledger verify --full` 全 0。
- 评审：M4 按 REQ-100 用占位（PRD rev19 / ARCH rev4 / DRW-0014），`reviews/REVIEW-DEBT.json` **16 条**（含 ARCH rev4）；PRD rev19 的“首图评审门”用 adoption 前 + 匹配占位的**过渡豁免**（`src/codist/prd_revision.py::_m4_placeholder_waiver`，4 例测试），不是正式评审，M5 补。
- 遗留：**A3 / A5b / A7 / A8 已清（2026-11-06）**——`16d479b`（夹具隔离 b + `#39` + `drawings/RUN-DEBT.json` 3 条枚举豁免）、`aec724d`（8 份 `dispatch/DRW-0014/T0x/receipt.md` + ARCH rev4 债务 + TODO 对账）、`98302f7`（M4.5 链完整性：`prd --fail-on`、registry rebuild、36 类 payload 形状、跨进程锁）、A8 全链覆盖收据（`dispatch/M4/A8/COVERAGE-RECEIPT.md`：25/25 门禁、REQ 85/101 已覆盖、M1–M4 100%）；测试增长使 M4 证据两次漂移，已重收口 seq175/seq176；M5 评审机器化/裁决；M1–M3 的 `event_digest_matches:false` 不重收口。M4 首次收口提交 `8b4ce6d`。
- 下一棒：先读 `dispatch/M4/A3/report.md`、`dispatch/M4/A5/report.md`、`dispatch/M4/A6/plan.md`；M5 起点是评审机器（`review.jsonl`、17 码、p0–p3、accepted）。

## M4.1 历史（2026-11-05，设计链契约落地）

- `PRD-0001` **rev19**（`8cca728b…`，**101 REQ / 125 AC**）；账本 **170**（seq167 = PRD rev18、seq168 = plan rev8、seq169 = PRD rev19、seq170 = plan rev9）；`docs/plan.milestones.json` **plan rev9**：**M4 = REQ-72 + 91–101**，**M5 = REQ-08/11/19 + 12–18/57**（评审机器化移入 M5）；claims **1203** 条。
- 门禁：`claims check --strict` / `sources check` / `sources check --prd` / `milestones check` / `plan --check` / `prd_revision scan` / `ledger verify --full` / 12 张图 `--stage list` 全 0。
- **`arch check` 预期红**：`ARCH-0001` 仍 pin PRD rev17（`E_ARCH_PRD_NOT_LATEST`），是自举的已知中间态；M4.2 用“影响面记录 + ARCH rev4 + 已注册图 stale 豁免（生效点规则）”转绿，**在此之前不要把 `arch check` 当门**。PRD rev18 是被 rev19 取代的中间版（rev18 新增了 3 条 `out_of_scope`，按 REQ-66 判全量影响、强制作废 12 张图，rev19 已撤回；3 条“不做”留在讨论记录判定里）。
- 需求原文与判定：`reqdiscuss/codist/2026-11-05-architecture-milestones.md`；下一轮（M4.2）做影响面记录、ARCH rev4 与 stale 豁免，再进 M4 图纸。

## M3 收口（2026-11-05）

- 三张 M3 图已注册：`DRW-0011`（施工主链）、`DRW-0012`（变更与依赖）、`DRW-0013`（治理/评估/评审）；
  17 条 M3 REQ 全覆盖。
- 账本 **166 条**（seq166 = `milestones.confirmed` plan rev7 / `prd_rev=17`，pre-M4 补记）；M3 `milestone.closed` 为 **seq164**（首次）与 **seq165**（修掉 `flow note post`
  的随机输出后重收口）。`closure check --milestone M3` → `ok:true` / `gaps:[]` /
  `event_digest_matches:true`（digest `eb628d84…`）。
- 全量 **1808 tests OK**（2026-11-05 pre-M4 全量实跑 `Ran 1808 tests / OK`、exit 0；
  B6 报告时的 **1797** 是旧数）；12 张图 audit 0；`arch check` / `prd_revision scan` / `claims check --strict` /
  `sources check` / `plan --check` / `ledger verify --full` 全 0。
- M1/M2 的 seq159/160 仍 `ok:true` / `gaps:[]`；`event_digest_matches` **只对最新一轮收口有效**：
  seq159/160 之后又追加了 M3 事件（161–165），所以历史里程碑漂移是 append-only 的预期行为，
  **不重收口**（重收口会再 +N 事件，且下一轮注册仍会漂）。
- 已知缺口：review 机器化（REQ-72/14/15/17/57）留 M4；`milestones.confirmed` rev17 **已补记 seq166**
  （plan rev7 / `prd_rev=17`，6 里程碑 / 90 REQ；`milestones check` / `plan --check` 0）。
- `tests/fixtures/{close-cycle,amend-cycle,scope-change}` 是一次性夹具：**根因不是测试没隔离**
  （`tests/test_change_dependency_e2e.py` 已复制临时根），而是图纸步骤直接写静态夹具——
  `docs/closure/M3.json` 有 5 条 `--root tests/fixtures/...` 的 `drawing close/reopen/amend`。
  复位：`git checkout -- tests/fixtures/close-cycle tests/fixtures/amend-cycle tests/fixtures/scope-change`
  并删 `*.rev2.json`；修法与 M4 工单见 `dispatch/PRE-M4/design-notes.md` §1（M4 首轮）。
- B3 四档语义债务（crash→2/auth→4 已落，缺默认推进条件与认证/施工授权失败的区分）随 dispatch
  第二轮在 M4 收，验收为三面正/反例测试。
- 详细证据与命令见 `dispatch/M3/B6/report.md`、三张图的 `dispatch/DRW-00xx/T*/receipt.md`。

## 0. 一分钟接续

```text
git clone https://github.com/zwc90418/Codist.git
cd Codist
{python} -m pip install -e .            # 或：PYTHONPATH=<仓库根>/src
{python} -m unittest discover -s tests -t .
{python} -m codist.prd check prd/PRD-0001.md
{python} -m codist.drawing check drawings/DRW-0001.md
{python} -m codist.drawing check drawings/DRW-0002.md
{python} -m codist.ledger verify --full
{python} -m codist.plan --check
```

预期：测试 **1808 tests OK / 0 skip**（2026-11-05 pre-M4 全量实跑 `Ran 1808 tests / OK`、exit 0；
2026-11-04 第 13 轮实测的 **1270** 是历史快照）；四条校验命令都 **pass / exit 0**；`ledger verify --full` 0；`plan --check` 打印"与派生结果一致"。

`{python}` 必须是 **≥3.12 的真实解释器**（Windows 上别用应用商店别名）。缺 `ledger/HEAD.json` 是正常的（忽略文件，冷启动重建）。

## 1. 当前权威状态（2026-11-05，M3 收口后）

| 对象 | 值 |
|---|---|
| PRD | `PRD-0001` **rev17**（`fbf19548…`，账本 seq 121），90 REQ / 109 AC（rev17 新增 REQ-90/AC-109） |
| M2 图（最新注册） | 7 张全 `audit 0`：`DRW-0003` rev16（`@6`，`f8293f35…`，156/158；rev15 的 136/138 是历史）、`DRW-0004` **rev5**（`@5`，`713236ae…`，**150/151**；rev4 的 139/140 是历史）、`DRW-0005` rev5（`@4`，`d05a0f83…`，115/116）、`DRW-0007` rev3（`@5`，`68d02b9c…`，126/127）、`DRW-0008` rev4（`@5`，`aafd1854…`，128/129）、`DRW-0009` rev2（`@4`，`48680a97…`，117/118）、`DRW-0010` rev3（`@5`，122/123） |
| 其它已注册图 | `DRW-0001` **rev28**（`@6`，`a7f24df2…`，**153/154**；rev27 的 146/147 是历史），`audit` **101 → 0**；`DRW-0002` **rev25**（`@6`，`db8a0d29…`，**155/157**；rev24 的 141/142 是历史） |
| 账本 | **166 条事件**（append-only；`ledger/current.jsonl` 是唯一真值；seq 108 = 旧 M2 收口（历史、未改）；seq 134/143 = 第 2/3 次 M2 收口（历史）；seq 148/149 = 第 13 轮 M1/M2 收口（历史）；seq 150/151 = `DRW-0004` rev5、seq 152 = `arch.registered` ARCH-0001 rev3、seq 153–158 = A6b 三图升 `@6`、seq 159/160 = A6b 后 M1/M2 收口、seq 161–163 = M3 三图、**seq 164/165 = M3 收口**、**seq 166 = `milestones.confirmed` plan rev7 / prd_rev17**） |
| 测试 | **1808 个离线测试，0 skip**（静态计数 `def test_`；督导 2026-11-05 核实末次全量实跑同值；2026-11-04 第 13 轮的 1270 是历史快照） |
| 门禁 | `ledger verify --full` / `plan --check` / `claims check` / `sources check --prd prd/PRD-0001.md` / `portability check --all`（清理 0、冻结 69）/ 12 张图 `drawing check --stage list` = **全 exit 0**（M3 收口时复核；pre-M4 未重跑） |
| M1 收口摘要 | **`milestone.closed` seq 159（A6b 后重收口；seq148 保留历史）**；`event_digest_matches = false`（其后又有 M3 事件，只对最新一轮有效）、`gaps = []`、`ok = true`（L0 32 REQ / 41 AC；L1 166 任务证据 / 41 AC 证据）。旧 seq 75（`ea5c7ec5…`）原样保留 |
| M2 收口摘要 | **`milestone.closed` seq 160（A6b 后重收口；seq149 保留历史）**；`event_digest_matches = false`（其后又有 M3 事件）、`gaps = []`、`ok = true`。旧 seq 108/134/143/149 原样保留 |
| 交接 HEAD | **以 `git rev-parse HEAD` 为准**；第 13 轮提交见 `dispatch/M1/round-2026-11-05a-report.md` |

**历史快照（2026-11-04，第 13 轮）**：账本 **149** / **1270 tests** / `DRW-0004` rev4（139/140）/ M1 seq148 / M2 seq149；保留不删，当前值以本表为准。

**历史版本（保留，不删）**：`DRW-0005` rev3（`@3`，`drawing_hash = df168b59…`，override seq 111 / validated seq 112）与 rev4（`@3`，`682704d1…`，seq 113 / 114）都是已注册历史事实，未原地改写；rev3/rev4 的评审见 `reviews/DRW-0005.rev3.md`、`reviews/DRW-0005.rev4.md`。

### 1.1 M2 第 5 轮（历史）

- **R1 已关闭**（commit `22370a6`）：REQ-71 产物闭包落地 `src/codist/drawing_artifact.py`；`8.16` 新增 5 个 block 码 + 2 个 warning 码；01/03 夹具改为全阶段 CLI 精确断言；全量 **1123 tests OK**。四条边界欠账见 `docs/M2-EXECUTABILITY-DESIGN.md` §3.8.5 与 `docs/TODO.md`。
- **R2 已注册但 P1 未闭合**（commit `c662c9d`）：DRW-0005 rev3 注册（`operator.override` seq 111、`drawing.validated` seq 112，`drawing_hash = df168b59…`）。注册后 codex round5d 抓到 P1：EP-05 的 `invoke` 与 DRW-0002 已登记入口相同，只是把 `created_by` 记成 T03，仍是既有入口换属主；且它实际跑 `prd_checks.check_consistency`，不是 REQ-62 的交付物追溯。rev3 不可原地改写，需 **rev4 + 新的一条 `operator.override`**，待 operator 授权；另两条 P2（W-04/05/06 负例质量、`drawing_selfproof.py` 交付物归属）见 `dispatch/M2/round-2026-11-03b-blocked.md`。
- **R3**：只更新文档状态（`docs/TODO.md` / 设计 §8 / 评审 §5 / 本交接），不改代码/测试/夹具/图纸/账本。

### 1.2 M2 第 6 轮（历史）

- **rev4 已注册**（commit `59c1038` / 文档 `f335e7c`）：删 EP-05；REQ-62 归 T02 的 `drawing_selfproof.check_deliverable_trace`，入口面接 EP-04；W-04/05/06 换三份合法参数夹具。`operator.override` seq 113、`drawing.validated` seq 114，`drawing_hash = 682704d1…`。
- **codex round6**：首次因 API 配额 403 未执行（见 `dispatch/M2/round-2026-11-03c-blocked.md`）；恢复后出结论：**P1 = EP-04 的 `created_by` 仍把 DRW-0002 的既有 CLI 记成本图创建**（REQ-58/AC-74 明确 `created_by` 表示创建者），**P2 = 本交接/TODO/设计 §8/评审 §5 状态与欠账未同步**。
- 处置：rev4 不能原地改，需 **rev5 + schema `@4` + 一条新 override**；operator 2026-11-03 19:46 授权的范围与逐条处置见 `reviews/DRW-0005.rev5.md`。

### 1.3 M2 第 7 轮（2026-11-03）

- **`codist/drawing@4`**：入口新增引用形式 `ref{drawing_id, revision, entrypoint}` + `resolution_by` 数组；新增 9 条 `E_ENTRY_REF_*` 码（8.16 组）；`@1–@3` 只读兼容，首次注册必须 `@4`。
- **DRW-0005 rev5 已注册**：EP-02/EP-03/EP-04 改成引用 DRW-0002 rev21 的既有入口（EP-05 / EP-03 / EP-01），`created_by` 从原图读取；EP-01 保留创建形式。`operator.override` seq 115、`drawing.validated` seq 116，`drawing_hash = d05a0f83…`。
- **codex round7 / 7b / 7c**：round7 判 2 条 P1（链式引用可绕过、加载内容未验真）；round7b 判两处残留（间接目标未逐跳登记核验、md 身份未绑定）；round7c 结论 **P1 无 / P2 无 / 仅 1 条 P3 措辞**，明确回答“EP-04 已如实表达引用既有入口、无换属主嫌疑”。逐条处置见 `reviews/DRW-0005.rev5.md` §6/§7。
- **文档同步（R3）**：`docs/TODO.md`、`docs/M2-EXECUTABILITY-DESIGN.md` §8、`docs/M2-DESIGN-REVIEW.md` §5、本 §1 写 rev5/116；`DRW-0002` handover 的 `capability_ref` 语义错保留欠账（owner=DRW-0002 下次升版）。

### 1.4 M2 第 8 轮（2026-11-03/04，**未收口，停在 blocked**）

- **落地**：`discover` 证据口径（整仓 `unittest discover` 覆盖 `-s/-t/-p` 范围内能被发现的目标，反向不放宽）；新增 `codist.drawing audit`（按 `@4` 规则给已注册老图出只读体检单，带 `as_if_schema`，不注册、不判注册态）；`DRW-0009` rev2、`DRW-0004` rev3 升 `@4` 并注册（audit 分别为 4 → 0、22 → 0）。
- **没落地、要 operator 定**（详见 `dispatch/M2/round-2026-11-04a-blocked.md`）：
  - **B-1**：`E_ENTRY_CROSS_AUTHORITY` 只能表达“双属主”（`created_by` + 一个字符串 `resolution_by`）。`DRW-0007/0008/0010` 的入口忠实串起 5 / 4 / 2 个外部属主的模块，没有不缩声明的合规路；`DRW-0003` 有一条改图语义的 `ref` 路（4 类符号由 DRW-0002 的 `codist.drawing check` / `codist.prd_revision scan` 行使）。codex round8 判定“把 `resolution_by` 扩成数组”是**放宽 REQ-58/AC-74 的属主上限**，需需求授权 + 契约版本化，不是纯类型补齐。
  - **B-2**：`DRW-0002` rev22（只改 handover 的 `capability_ref`）被三道门连拒——scope 门（REQ-73 今天归 M2）→ 删了会 `E_TRACE_EMPTY`/`E_TRACE_AC_UNCOVERED` → 首次注册新 revision 必须 `@4`。工作树改动已回滚，账本没写事件；只能并入将来一次完整 `@4` 升版。
  - **因此没有第 2 条 `milestone.closed`**：M2 的旧收口 seq 108 仍是唯一收口事件，`event_digest_matches` 仍为 `false`。
- **欠账同步**：REQ-74 的三条实现缺口（重开取回写权、repair/fix-only 限制、写权回收）与 `--help` 不是接线证据、`E_ENTRY_CROSS_AUTHORITY` 的属主上限，都已写进 `docs/TODO.md`（带 owner 与到期）。
- **账本预算**：授权 7 条图 override + 1 条重收口，本轮用掉 2 条 override + 2 条 validated（seq 117–120）；剩余 5 条 override 与重收口留到 B-1/B-2 决定之后。

### 1.5 M2 第 9/10 轮（2026-11-04，**已重收口**）

- **第 9 轮**：PRD rev17（REQ-90/AC-109，seq 121）+ `codist/drawing@5`（`resolution_by` 有序多跳数组）；`DRW-0010` rev3 / `DRW-0008` rev3 / `DRW-0007` rev3 升 `@5`（seq 122–127），audit 23/26/29 → 0。`DRW-0003`、`DRW-0002` 留给第 10 轮。
- **第 10 轮**（`dispatch/M2/round-2026-11-04c-report.md`）：
  - codex round9 的三条 P1 修完（`649d4e5`）：discover 的 `-s/-t/-p` 缺值不认覆盖；可信引用 view 带原图 `schema` + 声明序 `wiring`，`@5` 引用链最终入口整链复核接通真实加载路径；`@5` 引用形式自己的 `resolution_by` 按声明序判。
  - `DRW-0008` rev4（seq 128/129）：`arch/ARCH-0001.md` 补 `codist-arch` 机器块，入口/步骤改到 `arch/ARCH-0001.md`；closure L1 的 `DRW-0008/T03/C-02` 退出 1 消失。
  - `DRW-0003` rev14（seq 130/131）：`@5`；交付物回指、AC-72 走查、有序 `resolution_by`、e2e 同签名；scope/wiring 不动。
  - `DRW-0002` rev22（seq 132/133）：`@5`；按 operator B-1① 把 REQ-73/AC-92 移出 M1 图（职责落 `DRW-0004` rev3），T11 改为 REQ-61/AC-78；handover `prd_checks` 的 `capability_ref` 改 `#REQ-70`。
  - **M2 重收口**：`milestone.closed` seq 134（`20bd7597…`）；`closure check` → `event_digest_matches=true`、`gaps=[]`；旧 seq 108 原样保留。账本 127 → **134**（3 override + 3 validated + 1 重收口，授权内）。
  - 仍开着的欠账见 `docs/TODO.md`“M2 收口收尾与第 9/10 轮遗留”段（含 ARCH 块未覆盖 rev2 后模块、`check_registration` 的候选稿时序、M1 摘要仍 false 等）。

### 1.6 M2 第 11 轮（2026-11-04，`fix-round-2026-11-04d`，**P1-1 关 3/4**）

- **契约**：`codist/drawing@5` 的 `ref` 扩展（operator 2026-11-04T19:18 的 A 授权）——允许引用**更早或同里程碑**的已注册入口、**不要求** handover 边，条件是非空 `ref.reason` 且**能证明**目标（直接目标 + 最终入口）的里程碑不晚于本图（顺序取 `docs/plan.milestones.json` 的 `after` 闭包，划分须为全序；不可证就拒）；有 wiring 的引用仍按老口径判 `resolution_by`，纯消费（无 wiring、没有本地承载符号）可省略 `resolution_by` 但**填了不免检**；`@4` 的 `reason` 仍是未定义字段。
- **新码**：`E_ENTRY_RELABELED`（8.16 闭集）——入口 `invoke` 与另一张已注册图的入口**逐字同签名**、本图既没声明/接收该 CLI 模块、这条入口也没有本图 wiring 时，必须写成 `ref`。`run_checks` 与 `codist.drawing audit` 都跑；对照表由 `drawing.load_registered_entrypoints` 提供（只收已注册且可信的图）。
- **落地**：`DRW-0002` rev23（EP-09/EP-10 → `ref{DRW-0001,25,EP-04}`，`plan --write` 两条步骤改 `unittest tests.test_plan`；override 135 / validated 137，`7da7d75e…`）、`DRW-0003` rev15（EP-03 → `ref{DRW-0001,25,EP-02}`；override 136 / validated 138，`a54df381…`）。两图 audit 各 1 → 0，`--stage full --require-checks` `[]` 且幂等。
- **第 2 次重收口复跑**：`closure check --milestone M2` → `ok:true`、`gaps:[]`、`event_digest_matches:true`；`confirm` 返回 `appended:false`、`idempotent:true` —— `DRW-0003` rev15 没改任何 M2 step 命令，证据摘要与 seq 134 **逐字相同**，append-only 语义不追加重复事件。旧 seq 108（`568d71b3…`）与 seq 134（`20bd7597…`）都保留为历史。
- **仍未关闭**：`DRW-0002` EP-11（`codist.milestones check`）没有逐字同签名的已注册孪生入口；改成引用 `EP-09` 会把最终 invoke 变成写账本的 `milestones confirm docs/MILESTONES.draft.md`（集成自检要原样跑它），并让 AC-30/AC-62 的 `check` 步骤 `E_STEP_CMD_UNRESOLVED` + `E_AC_NOT_EXECUTED`。唯一干净出路是给 `DRW-0004` 升一版补入口（第 3 条 override）→ `dispatch/M2/round-2026-11-04d-blocked.md`。
- **账本**：134 → **138**（2 override + 2 validated；授权的第 5 条即“第 2 次重收口事件”按工具语义不需要，未硬写）。
- **codex 三轮**：round11（P0=0 / P1=2 / P2=1：EP-11 残留 + `ref.reason` 未限制里程碑先后 + 纯消费引用填了非法 `resolution_by` 也免检）→ 修完后 round11b（P0=0 / **P1=1** / P2=1：划分表读取器未拒重复 id）→ 再修完后 **round11c：P0=0 / P1=1（只剩 EP-11）/ P2=0**（另 1 条 P3“空里程碑 id”也已修）。结论：`audit` 0 不等于 EP-11 那条人工判定关闭。

### 1.7 M2 第 12 轮（2026-11-04，`fix-round-2026-11-04e`，**彻底收口，P1-1 全关**）

- **授权**：operator 2026-11-04T20:35 原话“派吧，彻底收口M2”，选 A（`operator@2026-11-04T20:35+08:00:authorize-round12-ep11`）。
- **`DRW-0004` rev4**：补 `EP-05 = {python} -m codist.milestones check`（`created_by:"T04"`、`milestones` 现属主、`e2e` 同串、无 wiring）；注册门禁另外逼出两件机械改动——`@4`→`@5`（首次注册只能 `@5`）、PRD rev16→rev17（新 revision 必须钉最新 PRD）；集成任务 T05 追加只读步骤 C-11 跑 EP-05 的 e2e（`E_INTEGRATION_NOT_LAST`）。override **139** / validated **140**，`3c63285b…`。
- **`DRW-0002` rev24**：EP-11 → `ref{DRW-0004,4,EP-05}` + 非空 `ref.reason`，删 `created_by`/`invoke`；override **141** / validated **142**，`641481f1…`。`audit` rev23 **1 → 0**（新码在 `DRW-0004` rev4 注册后立刻抓到 EP-11），两图 `--stage full --require-checks` `[]` 且幂等。
- **AC 口径没放宽**：EP-11 的 `e2e`、`T05/C-08`、`T10/C-19` 与 `AC-30`/`AC-62` 的 `verify.cmd` 全部与引用链最终 `invoke` 逐字相同；`milestones check` 只读（账本 142 → 142，集成自检无副作用）。
- **M2 第 3 次收口**：C-11 使任务证据 77 → 78，`evidence_digest` 由 `20bd7597…` 变 `26f17654…`；`closure check` 首次 `event_digest_matches:false`，`closure confirm --milestone M2` 追加 seq **143**，复跑 `ok:true`、`gaps:[]`、`event_digest_matches:true`。旧 seq 108 / 134 保留为历史。
- **账本**：138 → **143**（2 override + 2 validated + 1 `milestone.closed`，正好用满授权）。
- **codex**：round12 只读复核（模型 `gpt-6-astra`，`-c model_reasoning_effort="high"`），逐条回答 EP-09/EP-10/EP-03/EP-11 四条全关、无未处置 P0/P1；日志 `dispatch/M2/round12-codex.md`。
- **仍未关闭**：`E_ENTRY_RELABELED` 的“逐字签名 vs 同 CLI 家族”边界（是契约范围问题，owner=operator，到期=下一张要登记此类入口的 `@5` 图注册前）。

### 1.8 M1 第 13 轮（2026-11-04，`fix-round-2026-11-05a`，**M1 也照 M2 的方式收口**）

- **授权**：operator 2026-11-04T21:14 原话“也把 M1 也照 M2 的方式收一遍吧”（`operator@2026-11-04T21:14+08:00:authorize-round13-m1-close#milestone-override`）。
- **`DRW-0001` rev26**（override **144** / validated **145**，`450ebb73…`）：`@2` → `@5`、重钉 PRD rev17，`audit` **101 → 0**——46 个交付物补真实 `req_refs`（T01 的测试基线/基线门禁/`.gitignore` 卫生与 T03 的 REQ-44 干跑记录如实登记 `infrastructure`），10 条 command 型 AC 补逐字步骤，9 条入口用本图内有序 `resolution_by`（EP-01/02/03 `["T02"]`、EP-04/08/09 `["T01"]`），6 条 e2e 与 `invoke` 归一，6 条 wiring 由真跑步骤走到。
- **`DRW-0001` rev27**（override **146** / validated **147**，`1e3a792d…`）：rev26 注册后 `tests.test_cli_exit` 的最小根用例暴露 4 条仍靠整仓 `discover` 兜底的 AC（T01 AC-67/AC-70、T04 AC-63/AC-70）；rev27 只补这 4 条逐字步骤，其余一字不动。
- **M1 重收口**：`milestone.closed` seq **148**（`c0b1c0c4…`），`closure check --milestone M1` → `ok:true`、`gaps:[]`、`event_digest_matches:true`；旧 seq 75（`ea5c7ec5…`）原样保留为历史。
- **M2 重收口**：`DRW-0004/T05/C-05` 的 `plan --stdout` 派生输出随账本变化，M2 证据摘要由 `26f17654…` 变 `92467fcc…` → 按 append-only 追加 seq **149**；`closure check --milestone M2` 复跑 `ok:true`、`gaps:[]`、`event_digest_matches:true`；旧 seq 108/134/143 都保留。M2 的图（`DRW-0002/0003/0004/0005/0007/0008/0009/0010`）与 PRD 一字未动，9 张图 `audit` 全 0。
- **范围纠偏**：REQ-06 属 M3（`docs/plan.milestones.json`），本图从未交付任务状态机；rev26 把它从 `scope` 与 T01 `traces` 移出，M1 的 32 条 REQ 一条未减（`dispatch/DRW-0001/rev26/scope-change.md`）。
- **工具事实源**：新增 `drawings/archive/<id>.rev<rev>.md` 历史正文快照，供 `@5` 引用旧 revision 时证明原图 `schema` 与声明序 `wiring`；快照必须过 `drawing_hash` 与账本事件（不猜），`tests/test_entrypoint_reference.py` 两条用例锁住。没有它，`DRW-0001` 升版会让引用 rev25 的 `DRW-0002/0003` 失去 `E_ENTRY_REF_RESOLUTION` 的可证性。
- **账本**：143 → **149**（2 override + 2 validated + 2 `milestone.closed`，正好用满授权 ≤6 条 / override ≤2 条）。
- **仍未关闭**：claims 条款级（REQ-76，owner=supervisor，M3 开工前）、`E_ENTRY_RELABELED` 的 CLI 家族边界（owner=operator）、`DRW-0002/0003` 仍引用 `DRW-0001` rev25（owner=supervisor，两张图下次升版时把 `ref.revision` 升到最新）。

## 2. 已经做完的（可以依赖的事实）

### 2.1 施工任务 T01–T07：全部收口

| 任务 | 交付 | 收口文档 |
|---|---|---|
| T01 | 声明闭集、账本 CLI、码表、注册门 | `dispatch/DRW-0002/T01/review.md` |
| T02 | 属主派生与仓库级 `OWNERS.json`（33 条）、`scope_drift` 拆分 | `T02/review.md` |
| T03 | 五段裁决记录（DEC-01…DEC-28）、不可变与重开检测 | `T03/review.md` |
| T04 | 注册前八问、字段认领、manual 记录形状 | `T04/review.md` |
| T05 | PRD 版本绑定、里程碑门、`scan` | `T05/review.md` |
| T06 | `codist.doctor`、`codist.portability`、9 份文档的机器路径清理 | `T06/review.md` |
| T07 | `drawing_relations`（三条关系 + 干跑门禁 + baseline 约束）；**六项检查器齐，注册锁打开** | `T07/review.md` |

T06 走了 6 个修轮（codex 第 6→10 轮），T07 走了 3 个（第 11→13 轮）。每轮都是"审查判不能收 → 我逐条复现 → 发裁决 → worker 修"。**这些裁决文档是判据，不是建议**，改动前先读。

### 2.2 合同修订 rev15（已注册）

只改口径与账、不新增任务：T07 的三条关系与干跑格式写进 `shape`；T06 `writes` 补 `docs/PORTABILITY-EXEMPTIONS.json`；`ceilings` 加 `ratchet_exceptions`（`ownership.py` 898 行、`prd_revision.py` 455 行等，owner=supervisor、到期 rev16）与 `ratchet_semantics`；新增 **DEC-23…DEC-28**；`schema` 升 `@2`。详见 `dispatch/M1-CLOSE/rev15-batch.md`。

### 2.3 AC-05 硬阻塞已解决

`ledger_store._record_denial`：越权拒绝时**真写**一条 `capability.denied`（validator 角色、尽力而为、不掩盖原错、不回显被拒内容）。收据 `tests/test_ledger_capability_denied.py`（4 条）。这同时把两条"拒绝不写账"的旧断言改成了"拒绝必留痕"。

### 2.4 manual AC 已代签 9/12

`dispatch/M1/manual.jsonl`：AC-05/07/33/34/37/54/58/59/60 = `verified`（每条都写了命令与依据）；**AC-57 未签**（T08 未交付）；AC-02→M5、AC-61→M3 记 `ac_deferred[]`。`docs/closure/M1.json` 是 `status: incomplete`——**不是收口声明**。

### 2.5 DRW-0001 rev24 已注册（2026-10-27 00:02）

- rev24 是历史 M1 合同的前滚稿：`@2`、钉 PRD rev11；账本 **seq 62**，`drawing_hash = feabbf4e…`，registry 里 `DRW-0001` 的最新条目。
- 五遍独立只读干跑（codex，read-only），最终结论是"除签前准备外无阻断"；归档 `dispatch/DRW-0001/dry-run.md`，逐条处置见 `dispatch/DRW-0001/rev24/ruling.md` §6。
- 关键修订：T02 不再与 T01 争 `ledger_store`（新增 `ledger_recover` 模块，登记旧债）；T07 删除对 `docs/DSH-BRIDGE.md` 的 `writes`；C-17 改用 git `e7c3fc4` 的 rev23 冻结快照；`import_only` 先于模块放行；真实持锁、两路径、61 条需求等收据全部接线。
- **rev25 不需要**：registry 最大版本是 23，门禁要求 `latest+1 = 24`；rev24 从未注册，所以本轮签的就是 rev24。
- 注册附带更新了钉住 rev23 事实的测试（`test_decision_record`、`test_scope_reverse`、`test_ledger_busy*`、合并后的 `test_revision_rewritten`），已在 ruling §6 记录为"附带动手"，不是单独施工轮。

### 2.6 T08 PRD 侧契约已收口（2026-11-01）

- 交付：`prd_checks.check_glossary`（`E_TERM_UNDEFINED` / `E_TERM_NO_SOURCE`）+ `prd.py` 接线；`sources.check_baseline` 默认加载、单调性、`baseline --write`；`docs/anchors.baseline.json`（234 锚点，`--write` 的确定性产物）；`tests/test_anchor_baseline.py` 22 条。
- 三条 R1 授权：`codes.py` 加两个术语码、`sources_model.py` 加 `E_ANCHOR_MISSING` / `retired` / `E_SRC_RETIRED_INCOMPLETE`、`docs/PRD.draft.md` 与 `test_codes_have_fix.py` 的码表同步（G-50）。
- 两轮 codex 只读评审（`稳定` / `gpt-6-astra` / `high`）：第一轮判 P1（基线可被静默降级）+ 2 条 P2，修轮 R2；复评又抓到非哈希 verdict 崩溃，修轮 R3。裁决与复现见 `dispatch/DRW-0002/T08/review.md`。
- 现状：**797 tests OK / 0 skip**；C-06 是 16 条 warning（AC-76 因新测试转可达，少了 1 条）。
- **术语表在真实 PRD 上仍惰性**：rev11 没有术语表段落，祖父条款让它不报（**G-49**）。补表 = PRD rev12，要 operator 确认。这一条不能对外说成“PRD 已被术语约束”。

### 2.7 PRD rev12 与 T09（2026-11-01）

- **PRD rev12**（账本 seq 63，prd_hash = 1eb25598…）：机器块新增 `glossary[]` 6 条（HEAD / snapshot / archive / segment / ledger / drawing），每条含定义、写者、时机、字段、空态与来源锚点；digest 不变（需求/验收没动）。代签依据 operator 2026-11-01 指令。
- **T09**（dispatch/DRW-0002/T09/review.md）：ledger_core.envelope_report 纯函数、erify --schema / --payload-limit 两个只读模式、	ests/test_ledger_head.py 两态缓存等价；两轮 codex 评审判「能收」。P1 是“inf / 孤立代理让 CLI 崩”，修在 T09 内。
- 全量 **829 tests OK / 0 skip**；erify --schema = 11 字段 / 31 类 / 63 事件。
- 债务 **G-52**：dispatch/** 收据没有属主声明，scope_drift 对修改过的收据报 E_OWNER_UNKNOWN；图纸 rev16 处理。
### 2.8 修复轮与 M1 文档级收口（2026-11-01）

- 修复轮 1（`repair-2026-11-01-review.md`）：干净 clone 的 1 error（`ledger/HEAD.json` 被 gitignore）与 manual 到期日；全量 845→847。
- 修复轮 2（`repair-2-2026-11-01-review.md`）：`milestones.confirmed.object.rev` 从账本推导（原写死 1），真跑 confirm 写 seq 64 rev2，plan 从 rev11 钉到 rev12；全量 847→**850**。
- M1 文档级收口：`docs/closure/M1.json` status=closed，7 条例外；正式事件待 M2。
- M2 输入缺口：`docs/M2-INPUT-GAPS.md`（需求讨论 / PRD / 图纸 / 工具链四块 + P0–P2 优先级）。
## 3. 没做完的（换机后从这里接）

### 3.1 DRW-0001 rev24：已注册（2026-10-27）

- 已按最终块重签并注册：账本 **seq 62**、`drawing_hash = feabbf4e…`、registry 最新条目。详见 §2.5 与 `dispatch/DRW-0001/rev24/ruling.md` §6。
- 五遍独立只读干跑；最后一遍结论"除签前准备外无阻断"；p2 债务 G-46/G-47/G-48 已挂账。
- `dispatch/DRW-0001/dry-run.md` 是本稿的总干跑记录：对象、rev24、完整哈希、缺口 1–6 的逐条处置与人工时间核验。

### 3.2 T10：没派工（T08/T09 已收口，见 §2.6/§2.7）

| 任务 | 缺什么 | 影响 |
|---|---|---|
| **T09** 账本封套与缓存等价 | `verify --schema`、`--payload-limit`、删/坏 `HEAD.json` 的等价性收据（`tests/test_ledger_head.py`） | AC-02/AC-03/AC-04 的机器半 |
| **T10** 收口 | `tests/test_contract_e2e.py`、干净环境安装收据、`plan --write/--check` 顺序 | M1 的 L1 |

### 3.3 M1 已文档级收口（2026-11-01）

- `docs/closure/M1.json` **status = closed**（`not_an_event: true`），依据 operator 2026-11-01 决定：旧机凭据视为非阻塞；工具尚不成熟，正式 `milestone.closed` 事件待 M2/DRW-0003 补写。
- 证据：**850 tests OK / 0 skip**（工作树与干净 clone）、九道门禁全 0、PRD rev12（`1eb25598…`）、plan 钉 rev12、账本 **64** 事件（seq 64 = milestones rev2）。
- 7 条例外已写进 `M1.json`（凭据非阻塞、milestone.closed 待补、docs/closure 属主、manual gate 未接线、无 task.* 事件、图纸未冻结、check 不校验落盘 plan）。
- M2 的输入缺口与优先级：`docs/M2-INPUT-GAPS.md`。

凭据轮换仍是 operator 的外部项（见 §3.4）；本轮已按 operator 指令降为非阻塞。

### 3.4 DSH 凭据轮换：**文件侧轮换被证明不可行，删记录 + 重启可用**

- 事实：文档记录的泄漏指纹是 `sha256[0:16] = 5ac6559836d255b8`。**2026-10-26 本机复核：本机 `$DSH_HOME/.credentials.yaml` 的 fingerprint 原是 `ffabc0c5…`（32 字节，mtime 2026-10-17），不是 `5ac6…`；泄漏的那把不在本机。**
- **2026-10-27 本机已轮换**：`ffabc0c5…` → **`27f62973…`**（mtime 00:10），V1/V3/V4 pass；但 `5ac6…` 属于另一台机器，本机轮换不能让它作废。M1 该项仍等旧机轮换或退役确认，见 `secret-rotation.md` §9。
- 2026-10-25 试过一次文件侧轮换：旧密钥认证通过 → 写入新密钥 → 新密钥打 API 得 **401** → 原样回滚。原因：**DSH 服务在 Connection 激活时把密钥读进内存**，只改文件不会让旧值作废，只会把桥打断。
- 正确的做法（DSH 自己文档的撤销路径）：完全退出 DSH → 删除 `client-connection/browser-session` 记录 → 启动 DSH；下次 Connection 激活会生成新的 32 字节密钥并写回文件，所有旧浏览器 cookie 失效。步骤见 `dispatch/M1-CLOSE/secret-rotation.md` §8。

### 3.5 已挂账的技术债（owner=supervisor，到期 rev16）

| 编号 | 内容 |
|---|---|
| G-34 | `prd_revision scan` 的输入完整性（`scope.req_refs=[]`、缺 `prd.hash`、缺块内 `drawing_id` 仍 pass） |
| G-35 | plan 的 `id` 只查非空、`after` 允许重复 |
| G-37 | `drawing_checks._portable` 的盘符正则缺左边界：含 `scheme://` 的合法命令被判 `E_CMD_NOT_PORTABLE`（**因此 `docs/HANDOFF-SUPERVISOR.md:131` 那句"命令里不许出现 `http://`"仍然成立，别改它**） |
| G-38 | 代码里的 `token=`/`secret=` 关键字实参会被当明文凭据（做法：改调用点，别冻结整文件） |
| G-39 | 模块触达按 `path_prefix` 归并（REQ-43 要求逐模块） |
| G-40 | 干跑门禁不判"记录先于签署"（无可信时间源） |
| G-41 | 缺口清单缺稳定 id（缺口与记录一起遗漏时无对象可判） |
| G-42 | `ratchet_exceptions` 只有记录、没有消费方 |
| G-43 | 契约作者分类的"段检测"在真实历史上不可用（`revision_segment(23)` 会算进 151 条提交）；规则函数 `segment_errors` 已就绪 |
| G-45 | DRW-0002 的 DEC-01/DEC-13 对 rev24 的旧移交描述与本稿差异；0002 rev16 对齐 |
| G-46 | W-07 的"HEAD 与链不符时写一条"概括与 T02 D-01 的完整分支不一致 |
| G-47 | T03 的 transaction 总称"写盘只碰 replay"过宽（C-04 写 docs、C-12 物化产物） |
| G-48 | 正文新增文件规则未注明受 DRW-0002 基线与全局属主约束 |
| G-49 | PRD rev11 没有术语表，`check_glossary` 在真实 PRD 上是惰性的；补表属于 PRD rev12（operator 确认），不补就等于术语约束只对夹具生效 |
| G-50 | `tests/test_codes_have_fix.py` 把 `len(CODES)` 写死，且码表文档要手工同步；应改为从 `docs/PRD.draft.md` 表格派生计数 |
| G-51 | `sources_model.VERDICTS` 长期缺 `retired`，REQ-60 的“判定改 retired”从未可表达；T08 才补上（含 `E_SRC_RETIRED_INCOMPLETE` 形状校验） |

## 4. 两台机器的写规则

1. **同一时刻只让一台机器写账本**。`ledger/.lock` 是单机文件锁，不是跨机锁。
2. **写前 `git pull --ff-only`，写后立刻 push**；不 force push、不改写已推送的账本事件。每个任务正式 `task.accepted` 后的提交、push、PR、合并与同 SHA 核对，按 `docs/roles/SUPERVISOR.md` §5.1 执行；不得以本条的旧双机习惯替代逐任务同步。
3. **派生物不许手改**：`prd/*.rev*.json`、`drawings/*.rev*.json`、两份 `REGISTRY.json`、`OWNERS.json`、`docs/PROGRESS.md` 由校验器写。
4. **只有督导（或 operator）能写 `reqdiscuss/**`、`drawings/**`、`prd/**`**；worker 只施工、只提 `propose`。
5. **缓存不带走**：`ledger/HEAD.json`、`*.lock`、`__pycache__`、`.venv` 都不入库。
6. **凭据不进仓库、不进 remote URL、不进日志与 prompt**；`doctor` 只报 `set/unset`。
7. **施工轮期间督导不在同一工作区写 Git**：要么先提交再派工，要么等 worker 收工。

## 5. 换机后的第一批检查

```text
git status --short                 # 应为空
git log --oneline -5
git rev-parse HEAD                 # 与旧机器一致
{python} -m unittest discover -s tests -t .        # 1166 OK / 0 skip（2026-11-03 第 7 轮）
{python} -m codist.drawing check --require-checks drawings/DRW-0002.md   # pass（六项检查器齐）
{python} -m codist.drawing check drawings/DRW-0001.md                     # pass（rev24）
{python} -m codist.portability check --all         # 清理 0 处，冻结 69 处
{python} -m codist.doctor                          # credentials: set（不打印值）
```

任何一条对不上，先看 §8，不要先改代码或改图纸。

## 6. 目录与真值

| 路径 | 角色 |
|---|---|
| `reqdiscuss/**` | 需求讨论记录（PRD 的唯一输入源；追加式，只有督导/operator 写） |
| `prd/PRD-0001.md` | PRD 源（正文 + `codist-prd` 机器块） |
| `drawings/DRW-0002.md` | **现行施工合同**（rev24，`@5`）；`drawings/DRW-0001.md` 现 **rev27**（`@5`，已注册） |
| `drawings/REGISTRY.json`、`prd/REGISTRY.json` | 版本索引（派生物；**账本才是事实**） |
| `ledger/current.jsonl` | 追加事件流水（唯一真值） |
| `src/codist/` | 全部入口：`prd`/`drawing`/`ledger`/`plan`/`milestones`/`sources`/`scope_drift`/`doctor`/`portability`/`prd_revision`/`declarations`/`checklist`/`decision`/`ownership`/`drawing_relations` 等 |
| `dispatch/DRW-0002/T0*/` | 派工书、收据、修轮裁决、复核（**判据在这里**） |
| `dispatch/DRW-0001/rev24/` | rev24 候选、五遍干跑记录、签署裁决（`ruling.md` §6） |
| `dispatch/M1-CLOSE/` | `issue-inventory.md`（未关闭项）、`rev15-batch.md`、`manual-AC-draft.md`、`secret-rotation.md` |
| `docs/closure/M1.json` | M1 收口状态（现在 `incomplete`） |
| `docs/HANDOFF-SUPERVISOR.md` | 督导交接（路线、纪律、桌面上的坑） |

## 7. 常见动作的命令

| 目的 | 命令 |
|---|---|
| 跑全部测试 | `{python} -m unittest discover -s tests -t .` |
| 校验 PRD / 图纸 | `{python} -m codist.prd check prd/PRD-0001.md`、`{python} -m codist.drawing check drawings/DRW-0002.md` |
| 只看不注册 | 上面加 `--stage list` |
| 账本 | `{python} -m codist.ledger verify --full`、`recover --root <副本>`、`rotate --force` |
| 进度派生 | `{python} -m codist.plan --check`（不一致时 `--write` 重生成） |
| 环境判定 | `{python} -m codist.doctor [--json]` |
| 可移植性 | `{python} -m codist.portability check --all` |
| 越界审计 | `{python} -m codist.scope_drift check --diff <diff> --drawing drawings/DRW-0002.md --task T07 --root .` |
| 独立评审（只读） | `codex exec --sandbox read-only --skip-git-repo-check - < <prompt 文件> > <日志>` |

## 8. 故障排查

| 现象 | 先查 |
|---|---|
| `ModuleNotFoundError: codist` | 是否 `pip install -e .` 或设了 `PYTHONPATH` |
| `plan --check` 报"与派生结果不一致" | 有新注册事件后必须 `plan --write` 再 check |
| `drawing check` 报 `E_DRY_RUN_OPEN`"不是这一稿" | 新 revision 首签必须在 `dispatch/<图>/dry-run.md` 里写明该 revision 或 hash 前 8 位 |
| `drawing check` 报 `E_CHECK_MISSING` | 六项检查器不齐（本仓库现在齐；若报，说明源码不全） |
| `portability --all` 报冻结数与文档不符 | 冻结数随测试夹具变化（当前 69）；**不要靠改文档来降命中** |
| `scope_drift` 报 `E_OWNER_UNKNOWN`/`E_SCOPE_DRIFT` | `dispatch/**` 与续改收据会被点名，属已登记口径（DEC-28）；其余先看是否越权 |
| `git push` 连不上 | 本机到 github 的 443 会间歇性断；重试即可（本次交接靠重试推上去的），不要改 remote 地址 |
| 两台机器状态不一致 | 先 `git pull --ff-only`；只允许一台机器写 |

## 9. 交接清单

旧机器（本机，已完成）：

- [x] `git status --short` 为空
- [x] 1270 tests OK / 0 skip（历史快照 2026-11-04；当前 **1808**）；九道门禁全 0
- [x] DRW-0001 rev27 已签并注册（seq 146/147，hash `1e3a792d…`）
- [x] 已 push（含 rev24 注册收据与本文所在提交）；**网络断时靠重试**

新机器：

- [ ] Python ≥3.12，clone 后按 §0 跑通
- [ ] `git rev-parse HEAD` 与旧机器一致
- [ ] 读三份文档再开工：本文 → `docs/HANDOFF-SUPERVISOR.md` → `dispatch/M1-CLOSE/issue-inventory.md`
- [ ] 下一步：**T08（推荐，解 AC-57）**；rev24 已完成，不再需要 rev25
