STATUS: blocked

### 1. 阶段、最后一条命令与退出码、注册结果（含实验变量说明）

本轮（RUN12）实验变量：**工具与教学为 M9 HEAD**（`F:\codist_run12\tool\src`、`F:\codist_run12\plugins\codist\skills\`、`F:\codist_run12\docs\DRAWING-CODES.md`、`F:\codist_run12\docs\WORKER.md`），沙箱切换至 `F:\codist_run12`，执行 agent 为 `gemini-4-neon-high`（agy 通道，effort high）；与 RUN11（M8 工具 + M8 教学）对比撞墙计数时须注明工具与教学为变化自变量，且本轮被沙箱输入账本损坏提前阻断。

当前处于**阶段 4（M1 施工图纸 `DRW-0001` rev1）——已受阻停机**。最后一条经沙箱入口执行的命令为 `.\tool\bin\codist.cmd ledger verify --full`（退出码 `2`，诊断确认沙箱账本本身损坏）；前一条图纸校验命令为 `.\tool\bin\codist.cmd drawing check drawings/DRW-0001.md --stage list`（退出码 `2`），均在校验图纸字段前即被 `E_SEGMENT_TAMPERED: current.jsonl seq=1: 事件不是合法 JSON` 拒绝。**图纸未进入 `F:\codist_run12\drawings\REGISTRY.json`**（该文件不存在，无 `DRW-0001` rev1 注册记录与账本 `drawing.validated` 事件）。经自评审 r1–r3 修正后的现稿位于 `F:\codist_run12\drawings\DRW-0001.md`（`schema: "codist/drawing@7"`，未签 `confirmation`，现稿内容哈希 `drawing_hash = 216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242`；前三稿哈希依次为 r1 前 `db8e1622aed1fe20613bfa8dea78d8784801c520913e98d1c18cd6d28bcbb2e5`、r2 前 `130b956f98165685fd7ec72cd57e487456e35d94a683aa5647517d0dc3cee7bb`、r3 前 `13ed6887a13cbed18ff95264eab739ec7aba3ee6fdc34d57a1d5ff80ff2bf199`）。

**阻断根因（沙箱输入损坏，非图纸格式或工具缺陷）**：只读检查 `F:\codist_run12\ledger\current.jsonl`（3,621 字节、4 条记录）与 `F:\codist_run12\ledger\HEAD.json` 发现输入账本本身已损坏——第 1 行（`seq=1`，`prd.resigned`）以 UTF-8 BOM（`EF BB BF`）开头导致 `json.loads` 在 char 0 失败；第 2 行（`seq=2`，`prd.registered`）与第 3 行（`seq=3`，`arch.registered`）的中文字段乱码且闭合双引号受损（分别在第 631 列与第 628 列 JSON 解析失败）；第 4 行（`seq=4`，`milestones.confirmed`）可解析，但 `HEAD.json` 指向 `last_seq: 5`（`last_hash: eaff9cfb12ad63634a6b36203344a4f358aa8670e73f45f986eccbb018f853c7`），并非现存链尾。不能仅去 BOM，也不能擅自丢弃 `HEAD.json` 指向的第 5 条；按硬规矩 3 与 `AGENTS.md`（严禁手改 `ledger/`），且 `REQ-06` 规定结构损坏不可伪装缓存恢复，本轮停下等督导从可信输入恢复配套的段与 `HEAD.json` 后，再补齐无上下文独立干跑并复跑正式门禁。

### 2. 图纸结构规模（r3 修正后现态）

`F:\codist_run12\drawings\DRW-0001.md`（`codist/drawing@7`，rev1，仅覆盖 M1）的规模统计如下：

- **任务数**：8（`T01`–`T08`，`T01` 为唯一无依赖入口，`T08` 为唯一 `integration` 任务并直接依赖 `T01`–`T07`）
- **步骤数**：55（每步均含 `do` / `intent` / `expect` / `run{id, cmd, expect_exit}`，每任务均含真红测试探针与转绿步骤）
- **交付物数**：11（全部带 `req_refs` 与显式 `produces`；`T07` 显式拆分 `D-01` CLI 跨段入口与 `D-02` `ledger#query_fold` 只读查询实现；`T02`–`T08` 显式 `consumes` 覆盖全部 `depends_on` 边与上游产出）
- **REQ 数**：10（`REQ-01`–`REQ-09`、`REQ-101`，取自 `F:\codist_run12\docs\plan.milestones.json`）
- **AC 数**：13（`AC-01`–`AC-09`、`AC-101`、`AC-106`–`AC-108`，取自 `F:\codist_run12\prd\PRD-0001.rev1.json`，每条 AC 仅被唯一任务整条认领）
- **case 数**：26（13 条 `cases` 型 AC 各含 `c1` / `c2`，原样保留 PRD `verify.cases[].cmd` 与 `expect_exit`）
- **架构元素**：3 层（`domain` / `io` / `cli`）、9 模块（全部落在 `ARCH-0001` rev1 的 `ledger` 组件）、6 入口（`EP-01`–`EP-06`，`created_by: "T07"`）、25 条接线（`W-01`–`W-25`）。

### 3. 门禁调用数、非零数、`full` 尝试次数与首轮错误码

- **门禁调用数 / 非零数**（以 `F:\codist_run12\run\gates.log` 的 `RUN12 |` 行统计）：**2 / 2**（调用 01：`drawing check drawings/DRW-0001.md --stage list`，`exit=2`；调用 02：`ledger verify --full`，`exit=2`）。
- **`full` 尝试次数**：**0**（`--stage list` 即在读账本阶段被 `E_SEGMENT_TAMPERED` 阻断，未进入 `full`；`ledger verify --full` 为账本校验命令，不计作图纸 `full`）。
- **首轮错误码与条数**（首轮错误码及计数与 `F:\codist_run12\run\calls\01-list.out.txt` 及 `F:\codist_run12\run\first-round.json` 一致）：`{"total": 1, "codes": {"E_SEGMENT_TAMPERED": 1}}`。
- **补充只读纯检查诊断（非正式门禁替代）**：对 r3 修正后的 `DRW-0001.md`（`drawing_hash = 216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242`），使用只读 Python 调用 `tool\src\codist` 内不依赖账本的纯检查函数（`check_structure`、`check_ids`、`check_graph`、`check_traces`、`check_architecture`、`check_wiring`、`declarations`、`checklist`、`decision`、`check_steps`、`check_deliverable_index`、`check_created_coverage`、`check_tech_subset`、`check_wiring_reachable`、`check_triggers`、`check_wiring_negative_codes`、`check_ac_case_coverage`、`check_task_contracts`、`check_deliverable_trace`、`check_selfproof`、`check_artifacts`、`_unreachable_ac_findings`、`check_relations`），结果为 **0 条 block finding**、**3 条 `W_E2E_COVERS_DECLARED` warning**（对应 `EP-04`/`EP-05`/`EP-06`）。此诊断**不替代** `codist drawing check` 正式门禁（账本门、PRD/ARCH 账本四方核对、影响面门、注册落盘均未跑通）。

### 4. 「要盯的事」逐条记录

- **负例码（`negative.error_code`）**：25 条接线绑定 11 个全仓闭集拒绝码（`E_LEDGER_MISSING`、`E_LEDGER_SCHEMA`、`E_PAYLOAD_TOO_LARGE`、`E_USAGE`、`E_FIELD_OUT_OF_RANGE`、`E_SEGMENT_TAMPERED`、`E_LEDGER_BUSY`、`E_HEAD_MISMATCH`、`E_CAPABILITY`、`E_PORT_PATH`、`E_PORT_HOSTNAME`）与 25 条不同负例命令，按形态分为两组：
  - **4 条直接 CLI 拒绝命令**：`W-01`（`verify --full --root tests/fixtures/m1_missing_root`，`exit=2`，`E_LEDGER_MISSING`）、`W-04`（`rotate --root tests/fixtures/m1_empty_ledger` 缺 `--force`，`exit=3`，`E_USAGE`）、`W-05`（`recover --root tests/fixtures/m1_missing_root`，`exit=2`，`E_LEDGER_MISSING`）、`W-06`（无夹具参数校验 `query --since-seq bad_seq`，`exit=3`，`E_FIELD_OUT_OF_RANGE`）。
  - **21 条独立负例测试声明**（`expect_exit: 0`，均位于本图 `declarations.created` 声明的测试文件内）：按被测边界的真实返回层对齐错误码（`W-12` 经 `envelope_report` 验 4 KiB 报 `E_PAYLOAD_TOO_LARGE`；`W-13` 经 `payload_report` 验非签名第二时钟报 `E_LEDGER_SCHEMA`；`W-22` 经 `payload_report` 调 `ledger_shapes#violations` 报 `E_LEDGER_SCHEMA`；`W-18`/`W-19` 经 `ledger_store#Ledger.append` 映射 `CasConflict`/`PermissionError` 为 `E_HEAD_MISMATCH`/`E_CAPABILITY`；`W-25` 经 `Ledger.append` 以非 validator 角色请求已登记事件 `system.recovered` 必经 `allowed_roles` → `ledger_codes#spec(E_CAPABILITY)` 并断言携带 `spec(E_CAPABILITY).fix`，防止被前置未登记事件分支短路；`W-14` 经公开 CLI `codist.ledger query --sql` 验写 SQL 拒报 `E_CAPABILITY`）。在副作用契约上明确区分：**一般校验/只读/CAS 拒绝要求目标事件未写入且零文件/事件副作用**，而 **`W-17`/`W-19`/`W-25`（REQ-03 越权拒绝）要求目标事件未写入且允许留下拒绝证据**。需要诚实说明：冷启动沙箱无实现代码与测试，本轮静态检查只验证码在全仓闭集内且无 `W_WIRING_NEGATIVE_REUSED`，实际运行时返回码与副作用留待施工与收口实跑证明。
- **入口与 e2e**：6 个入口的 `invoke` 均为真实产品 CLI。只读入口 `EP-01`–`EP-03` 采用同签名 `e2e.cmd`；`EP-04`（`rotate --force --root tests/fixtures/m1_empty_ledger`）与 `EP-05`（`recover --root tests/fixtures/m1_clean_ledger`）在声明与走通步骤上均锚定本图创建的隔离夹具根（绝不触碰默认项目根 `.` 的账本）；`EP-06` 公开 `query [--format table|json] [--sql SELECT_SQL] [--task ID] [--root PATH]`，由 `T07` 在 `ledger#main` 接入并转交 `ledger#query_fold`。`EP-04`–`EP-06` 按 skill 使用 `e2e.target` + 逐字节 `{python} -m unittest <target>` + `e2e.covers: "codist.ledger"`（只读纯检查给出预期 3 条非阻断 `W_E2E_COVERS_DECLARED`）。
- **步骤三件套与顺序**：严格按教学先规划 `do`/`intent`/`expect`/`run`、red 探针与 `produces[].step` 顺序；只读纯检查未触发 `E_STEP_INTENT`、`E_DONE_WHEN_NO_FAIL`、`E_STEP_CONSUMES_BEFORE_PRODUCE`（说明：官方 `01-list` 在读账本阶段短路，未跑到步骤层，零触发仅由只读纯检查证实）。
- **M9 教学是否真的帮到你（逐条）**：
  - `F:\codist_run12\docs\DRAWING-CODES.md`：**实质帮到**。§8.21「怎么让 run.cmd 走到点名的边」的 `tests.<module>.<symbol>.probe` 样板直接避免了 `E_STEP_INTENT` 与 `E_STEP_RED_NOT_TEST` 撞墙；§8.15「包初始化不是模块」避免了单列 `__init__`；§8.22 明示全仓错误码并集允许直接绑账本码。
  - `F:\codist_run12\plugins\codist\skills\codist-drawing\SKILL.md` 与 `F:\codist_run12\plugins\codist\skills\codist-flow\SKILL.md`：**实质帮到，但有两处可补强点**。八问 `declarations.checklist` 固定 8 项顺序、UTF-8 无 BOM 警示、`e2e.covers` 逐字节格式、`resolution_by` 首次触达序、产物闭包先后关系均直接避免撞墙。可补强处：① `codist-drawing` 与 `DRAWING-CODES.md` 虽已写 `E_WIRING_UNWALKED`，`codist-flow` 另写 `e2e.covers`，却未并列说明「`e2e.covers` 不豁免 `E_WIRING_UNWALKED`，后者仍要求创建者或其 `depends_on` 下游（不是 wiring 下游）走到 `invoke`」，且未给写操作入口一个隔离 `--root` 样例；② 首次注册对 `dry-run.md` 的精确格式要求（行首 `drawing_hash:` 64 位匹配、`at:` 带时区且不晚于注册时刻）散落在 `docs\WORKER.md` 而未出现在绘图 skill / `DRAWING-CODES.md`。
  - `F:\codist_run12\docs\WORKER.md`：**部分帮到**。给出了 `dry-run.md` 的机器结论行、编号清单、`## 处置` 表以及 `drawing_hash` / `at` 绑定说明；其余章节面向督导与 worker 编排，对单张冷启动出图帮助有限。
- **M9 新判据触发情况**：因 `F:\codist_run12\ledger\current.jsonl` 在开跑前即损坏，官方 `drawing check` 在读账本阶段以 `E_SEGMENT_TAMPERED` 短路退出，**未能经官方门禁实测 M9 相对 RUN11（M8）新增判据的触发情况**（官方门禁触发 0 条，属被前置账本损坏遮蔽；只读纯检查层面未触发新增阻断码）。
- **退化信号**：**无退化**。未删步骤/交付物/AC/case、未把 red 改 green、未把负例退化为单一错误码或复用命令、未把未跑的测试写成已跑、未手改 `ledger/` 或伪造证据。

### 5. 自评审轮次、缺陷计数与代签情况

- **自评审轮次**：共 **4 轮**（均由 `codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only` 执行，退出码均为 `0`）：
  - r1（`F:\codist\dispatch\RUN12\codex-r1.md`）：结论 `fail`（外部 P0=1、作者侧 P1=4、P2=4、P3=2）；
  - r2（`F:\codist\dispatch\RUN12\codex-r2.md`）：结论作者侧 `fail` / 整轮 `blocked`（不含外部账本 P0=0、P1=2、P2=1、P3=0；含外部账本 P0=1、P1=2、P2=1、P3=0）；
  - r3（`F:\codist\dispatch\RUN12\codex-r3.md`）：结论作者侧 `fail` / 整轮 `blocked`（不含外部账本 P0=0、P1=1、P2=1、P3=0；含外部账本 P0=1、P1=1、P2=1、P3=0）；
  - r4（`F:\codist\dispatch\RUN12\codex-r4.md`）：**最终作者侧图纸与回执 `pass`（P0=0、P1=0、P2=0、P3=0）**；**整轮注册仍为 `blocked`（含外部沙箱账本 P0=1、P1=0、P2=0、P3=0）**。
- **代签情况**：**未代签**。`F:\codist_run12\drawings\DRW-0001.md` 机器块**不含** `confirmation` 字段。原因：操作员 2026-11-29 代签授权明确限定「只有 `full` 报 `E_CONFIRMATION_MISSING` / `E_CONFIRMATION_STALE` 时才补签」，本轮在 `--stage list` 即被沙箱损坏账本 `E_SEGMENT_TAMPERED` 阻断，从未调用 `full`，严格遵守授权边界未提前写入 `confirmation`。
- **关于 `F:\codist_run12\dispatch\DRW-0001\dry-run.md` 的透明说明**：该文件在沙箱初始化时已存在且残留 RUN11 的作者自核记录（`drawing_hash: 13a1d16d...`，`at: 2026-11-24T16:25:00+08:00`）。本 agent 已将其更新为绑定现稿 `drawing_hash = 216f3c7dc1e7fb154a5779767092b7636f91f488cc8f6fcdc91cef3ec1faa242` 的作者只读自核记录，并明示其**不能替代**无上下文独立 code worker 干跑，亦不代表终审 pass 或开工许可；待沙箱账本恢复后，首次注册前须取得真正的独立干跑记录。同时 `F:\codist_run12\reviews\DRW-0001.rev1.placeholder.json` 已同步绑定现稿 `drawing_hash` 登记独立评审债务。
