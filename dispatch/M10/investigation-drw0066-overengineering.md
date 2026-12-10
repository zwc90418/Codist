已核查 worker 角色规则、`channel_adapter.py` 通道约束、完整的 `defect-log.md`（A1–A11、B1–B71、C1–C3）与 `REMEDIATION-V3/status.md` 全文。接下来读取 DRW-0066 与 DRW-0064/T01 的正式评审报告、干跑基线清单与止损调查记录，并执行只读前置检查。
已核查 DRW-0064/T01 的 15 份正式失败报告、最终 `D-923b7e74` 止损报告与复发机制调查书，并定位到 `reviews/attempts/` 与 `run/drw0066-review-debug-files/` 中 DRW-0066 候选图的 28 次失败评审记录。接下来逐项提取这 28 次评审失败链路、审计 Git 脏工作区精确构成，并精读关键生产模块与迁移脚本。
已完成 Git 脏工作区与关键生产实现（`review_docs.py`、`supervisor_lineage.py`、`scripts/drw0066_preflight.py`、`ownership.py`、`dispatch.py`、`review.py`、`ledger_store.py` 等）及 `ledger/current.jsonl` 未提交事件的逐行核查。接下来核对 `.gitignore` 遮蔽项与候选哈希差异，并归并二十多轮根因族、修复方向审计清单与真实剩余缺陷。
已完成根因族归类、10 项修复方向审计与 10 条真实剩余缺陷的最小修复边界核定。现在生成 `/plan` 落盘与收敛执行计划制品，并在答复正文中直接交付完整九节独立调查报告（工作区保持 100% 只读零写入）。
> 说明：当前处于 `/plan` 只读规划态，工作区 `F:/codist` 保持 **零写入**；落盘执行方案见 [drw0066_investigation_and_convergence_plan.md](file:///C:/Users/Administrator/.gemini/antigravity-cli/brain/b2e2a9ef-3301-4d7a-8ea3-71cb5af0a6ae/drw0066_investigation_and_convergence_plan.md)。以下为 `dispatch/M10/investigation-drw0066-overengineering.md` 的完整调查报告正文。

---

# DRW-0066 与 V3 多轮修复独立只读调查报告

## 1. 结论

1. **脏工作区不全是 `DRW-0066` 图纸本身，但 `DRW-0066` 是当前最危险的结构性污染源**：按体积，95% diff 行数（55,992/58,878 行）在 `run/supervisor/ops.jsonl*`，19 个已跟踪修改项与 12 个未跟踪项实为本地分支落后 `origin/main` 11 个提交造成的“伪脏”，111 个未跟踪目录/文件是 M10B/`DRW-0065`/`T01` 历史派工留存；`DRW-0066` 图纸与候选仅 2 个文件（各 128 KB），但它额外带来了 **13 个未立项预写代码/测试文件（B 组）** 与 **账本未提交的 23 条 `operator.override`（`seq 2078–2100`）**。
2. **二十多轮并非“全是过度工程”，也绝非“每轮都是真缺陷”——三条链都在前段修真缺陷、中后段滑向过度工程与流程自锁**：
   - **`DRW-0065`（23 轮）**：R1–R5 修的是 Windows 沙箱/超时/锁重入/首钉 TOCTOU 真缺陷；**从第 6–9 轮起（尤其 R11–R23）** 主矛盾变成作者日志自引用哈希封存、77 份必读材料、540 段 8 KiB 分块阅读与 `@5` 九件套重放。
   - **`DRW-0064/T01`（r1–r21 + 方案 A r1–r4 + 最终 r2）**：r8–r14 与最终 r2 的 4 条代码 P1 是“双时间源 + 15 模块手写可见性过滤 + 行数封顶挤出早退 bug”的**真产品缺陷**；**从 r15 起（r15–r21）** 主矛盾变成 0 生产实例的 AST 语法污点追逐与违反两轮止损的 14 轮基线盲修。
   - **`DRW-0066`（28 次失败 attempt / 23 次 LLM 评审）**：前 4 次是 `doc_review` 分片/码表摩擦；**从第 2 次正文评审（总第 8 次 attempt）至第 29 次连续 22 轮** 全是为绕开 `DRW-0064` 未关图跨图归属锁而自造的“注册批 + 双层替换 override + 三方未启动证据”仪式膨胀。
3. **修复方向已明显跑偏**：`DRW-0064/T01` 相对 `origin/main` 的有效生产改动只有 **5 个文件、67 行**，最终 r2（`D-923b7e74`）剩余 4 个真代码漏点只需 **约 25–35 行局部修复**；当前却为它新开 128 KB 五批跨图大工程（注册批 + `T11–T14` + `DRW-0064 rev4` 退役），并在立项前预写了约 1,100 行未审代码，其中已引入 **`NameError` 崩溃**、**裸 `datetime.now()` / 物理全表读违规** 与 **破坏 `prompt_sha256` 验签的 monkey-patch 评审脚本**。
4. **明确推荐方案 A（首选 A1）**：立即止损停掉 128 KB `DRW-0066` 路线，归档并清退 B 组未立项预写代码与 A 组候选，工作区对齐 `origin/main`（`edf9dd08`）后直接回到已注册激活的 [DRW-0064.md](file:///F:/codist/drawings/DRW-0064.md) `rev3`（`codist.next` 当前唯一合法指向对象），用 1 轮局部修复收掉 `T01`、再做 `T02`（`REQ-211`），总成本仅 **2 轮任务评审 + 2 个 PR**（对比方案 B 至少 **6+ 轮评审/PR** 且当前连注册门都无法合法通过）。

---

## 2. 脏工作区归属表

### 2.1 基线校核事实

- 当前检出分支 `remediation-v3-drw0065-legalization`，`HEAD = 7b47672d2716c5dbdc1c7efa8d16d7e01ab04624`（PR #3 初次提交），相对 `origin/main`（`edf9dd088ea935b9ec1a4dcf5e2c479d08e4a1d0`）**落后 11 个已合入提交**（PR #3 后续提交 `2036d4e0`、PR #4 `016060c4`、PR #5 `edf9dd08` 均通过独立 worktree/API 合入 `main`，未快进本工作区分支指针）。
- `git status --porcelain=v1` 共 **58 个已跟踪修改项（`M`）+ 135 个未跟踪项（`??`，含本题面文件 `investigation-drw0066-overengineering-prompt.md`）**：
  - 58 个 `M` 中：**8 个文件与 `HEAD` 内容哈希 100% 相同**（仅 stat 元数据未刷新：[closure.py](file:///F:/codist/src/codist/closure.py)、[evidence_waiver.py](file:///F:/codist/src/codist/evidence_waiver.py)、[grant.py](file:///F:/codist/src/codist/grant.py)、[ledger_codes.py](file:///F:/codist/src/codist/ledger_codes.py)、[review_debt.py](file:///F:/codist/src/codist/review_debt.py)、[supervisor_authority.py](file:///F:/codist/src/codist/supervisor_authority.py)、[supervisor_loop.py](file:///F:/codist/src/codist/supervisor_loop.py)、[supervisor_recovery_projection.py](file:///F:/codist/src/codist/supervisor_recovery_projection.py)）。
  - 其余 **50 个相对 `HEAD` 有实际 diff 的 `M` 文件**（`+37,010 / -21,868` 行）：其中 **18 个与 `origin/main` 字节级完全一致**、1 个（[.gitignore](file:///F:/codist/.gitignore)）仅 CRLF 换行差异，真正相对 `origin/main` 有内容变化的已跟踪文件只有 **31 个**。

### 2.2 四组精确归属表

| 归属组 | 已跟踪 `M` | 未跟踪 `??` | 精确路径与体量明细 |
|---|---:|---:|---|
| **A：`DRW-0066` 直接产生的图纸/候选/调查/迁移脚本** | **0** | **6 项**<br>（展开 15 文件） | 1. [DRW-0066.md](file:///F:/codist/drawings/DRW-0066.md)（128,109 B，SHA 前缀 `027b3c52a2b6c980`）<br>2. `dispatch/DRW-0066/`（10 文件：[rev1-candidate.md](file:///F:/codist/dispatch/DRW-0066/rev1-candidate.md)、[dry-run.md](file:///F:/codist/dispatch/DRW-0066/dry-run.md)、[dry-run-prompt.md](file:///F:/codist/dispatch/DRW-0066/dry-run-prompt.md) [135 KB]、[formal-review-history.json](file:///F:/codist/dispatch/DRW-0066/formal-review-history.json)、[T11-baseline-manifest.json](file:///F:/codist/dispatch/DRW-0066/T11-baseline-manifest.json)、[T11-baseline-equivalence.json](file:///F:/codist/dispatch/DRW-0066/T11-baseline-equivalence.json)、`T11-full-ledger/{manifest.json,current.jsonl,HEAD.json}`）<br>3. [plan-b-design.md](file:///F:/codist/dispatch/DRW-0064/plan-b-design.md)、[rev4-candidate.md](file:///F:/codist/dispatch/DRW-0064/rev4-candidate.md)（108,811 B）<br>4. [drw0066_preflight.py](file:///F:/codist/scripts/drw0066_preflight.py)（268 行）<br>5. [investigation-drw0066-overengineering-prompt.md](file:///F:/codist/dispatch/M10/investigation-drw0066-overengineering-prompt.md)<br>*（另：被 `.gitignore` 遮蔽的 `run/tools/` 下有 6 个生成器/评审辅助脚本，其中 [build-drw0064-rev4-candidate.py](file:///F:/codist/run/tools/build-drw0064-rev4-candidate.py) 修改时间 `19:03:54` 晚于候选 `18:36:03`；以及本地 Git tag `codist-drw0066-pre-time-migration`、`codist-drw0066-t11-baseline`）* |
| **B：为 `DRW-0066` 过门禁/“注册批”提前改写的生产代码与测试** | **9** | **4 项** | **新增未跟踪（4 个，972 行）**：[review_docs.py](file:///F:/codist/src/codist/review_docs.py)（358 行）、[supervisor_lineage.py](file:///F:/codist/src/codist/supervisor_lineage.py)（295 行）、[test_drw0066_preflight.py](file:///F:/codist/tests/test_drw0066_preflight.py)（232 行）、[test_drw0066_time_gates.py](file:///F:/codist/tests/test_drw0066_time_gates.py)（87 行）。<br>**修改已跟踪（9 个，均偏离 `origin/main`）**：[ownership.py](file:///F:/codist/src/codist/ownership.py)（`+24` 行，硬编码 `DRW-0066` early-handover）、[codes.py](file:///F:/codist/src/codist/codes.py)（`+4` 行，`E_DRAWING_NOT_ACTIVE` `owner="T12"`）、[dispatch.py](file:///F:/codist/src/codist/dispatch.py)（`+15/-3` 行，接入 `review_docs` 准入钩子）、[review.py](file:///F:/codist/src/codist/review.py)（`+120` 行，新增 5 个 CLI 子命令）、[supervisor_bundle.py](file:///F:/codist/src/codist/supervisor_bundle.py)（`+6/-1` 行，接入 `land_formal_review`）、[flow_model.py](file:///F:/codist/src/codist/flow_model.py)（`+8/-2` 行，`@3` 与 `BLOCK_LINEAGE_NONCONVERGENT`）、[ledger_shapes.py](file:///F:/codist/src/codist/ledger_shapes.py)（`+7/-3` 行，`@3` 形状键）、[supervisor_judge.py](file:///F:/codist/src/codist/supervisor_judge.py)（`+1/-1` 行，`repair_round_key`）、[test_flow_model.py](file:///F:/codist/tests/test_flow_model.py)（`+6/-1` 行）。 |
| **C：`DRW-0065`、`DRW-0064/T01`、M10B/C 遗留及分支滞后改动** | **39**<br>（31 实改 + 8 空 stat） | **124 项** | **C1 分支落后 `origin/main` 伪脏（19 `M` + 12 `??`）**：18 个字节与 `main` 完全一致的文件（[.codist/agents.json](file:///F:/codist/.codist/agents.json)、[DRW-0065.md](file:///F:/codist/drawings/DRW-0065.md)、[activation.py](file:///F:/codist/src/codist/activation.py)、[channel_adapter.py](file:///F:/codist/src/codist/channel_adapter.py)、[claims.py](file:///F:/codist/src/codist/claims.py)、[claims_check.py](file:///F:/codist/src/codist/claims_check.py)、[supervisor_converge.py](file:///F:/codist/src/codist/supervisor_converge.py)、[supervisor_resume.py](file:///F:/codist/src/codist/supervisor_resume.py) 等）+ [.gitignore](file:///F:/codist/.gitignore) + `main` 已有的 12 项（`tools/`、[test_remediation_claims.py](file:///F:/codist/tests/test_remediation_claims.py)、`dispatch/DRW-0065/T01/`、`reviews/D-44fc...`、`D-50d9...` 等）。<br>**C2 `DRW-0064/T01` 继承代码与测试（7 实改 `M` + 8 空 stat `M`）**：5 个生产模块相对 `origin/main` 合计仅 **67 行改动**（[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py)、[drawing.py](file:///F:/codist/src/codist/drawing.py)、[supervisor.py](file:///F:/codist/src/codist/supervisor.py)、[supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py)、[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py)）+ [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py)（1,246 行）+ [test_worker_contract.py](file:///F:/codist/tests/test_worker_contract.py)（B70 5 行 chmod 修复）。<br>**C3 M10B/`DRW-0065`/`T01` 交接与派工材料（5 `M` + 112 `??`）**：5 份跟踪文档（[defect-log.md](file:///F:/codist/dispatch/M10/defect-log.md)、[operator-authorizations.md](file:///F:/codist/dispatch/M10/operator-authorizations.md)、[status.md](file:///F:/codist/dispatch/M10/status.md)、[REMEDIATION-V3/status.md](file:///F:/codist/dispatch/M10/REMEDIATION-V3/status.md)、[TODO.md](file:///F:/codist/docs/TODO.md)，含 T01 止损与 0066 推进记录）+ 112 项历史未跟踪产物（M10B `DRW-0059/0061/0062/0063` 45 项、`DRW-0065` 23 轮干跑/Carbon/合法化 58 项、`DRW-0064/T01` 含 676 个子文件的派工包及 [D-923b7e747efe4a8f9fcc3b029af0717d.json](file:///F:/codist/reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json) 8 项、根目录 `download.txt` 1 项）。 |
| **D：账本、`run/`、运行日志、失败评审回执等运行/生成物** | **10** | **1 项**<br>（展开 29 文件） | **已跟踪运行态（10 个）**：[current.jsonl](file:///F:/codist/ledger/current.jsonl)（相对 `origin/main` 新增 35 行：`seq 2066–2077` 为 `DRW-0064/T01` r1/r2 事件；**`seq 2078–2100` 共 23 条全为 `DRW-0066` 评审前追加的 `operator.override` host-binding 污染**）、`run/channel-probes.jsonl`、`run/supervisor/{ops.jsonl,ops.jsonl.1,budget.json,heartbeat.json,last-run.err,last-run.out,stall.json,supervisor.lock}`（仅 `ops.jsonl*` 即占 **55,992 行 diff**）。<br>**未跟踪失败回执（1 目录）**：`reviews/attempts/`（29 个 `.fail.json`，其中 **28 个为 12-07 `DRW-0066` 评审失败记录**；另 `run/drw0066-review-debug-files/` 下有 `.gitignore` 遮蔽的 23 套 shard 证据与 attempt）。 |

**直接回答操作员问题**：
- **图纸文件本身（`drawings/DRW-0066.md` 及其候选副本）不是脏工作区的主要面积**（仅占 193 个状态项中的 2 个文件）。
- **按体积与数量，主要面积在三处**：① `D 组` 督导运行日志 `run/supervisor/ops.jsonl*`（占 diff 行数 95%）；② `C3 组` M10B/`DRW-0065` 23 轮/`DRW-0064/T01` 留下的 112 个未跟踪派工目录与脚本；③ `C1 组` 本地分支未快进到 `origin/main` 产生的 31 项伪差异。
- **但按工程风险，最棘手的脏改动恰恰由 `DRW-0066` 引起**：即 **`B 组` 13 个未立项、未过评审就写进 `src/codist/` 与 `tests/` 的“注册批”代码**，以及 **`D 组` 写进 `ledger/current.jsonl` 的 23 条未提交 `operator.override` 事件（`seq 2078–2100`）**。

---

## 3. 二十多轮根因族分类表

> 分类严格限定为：`REAL_PRODUCT_DEFECT`、`REAL_TOOLING_DEFECT`、`FIXTURE_OR_BASELINE_DEBT`、`REVIEW_OVERREACH`、`OVERENGINEERING`、`PROCESS_FAILURE`。

| 轮次/报告 | 原始 finding | 分类 | 证据 file:line/seq | 是真缺陷还是过度工程 | 最小修法 | 当前处置是否过头 |
|---|---|---|---|---|---|---|
| **`DRW-0065` 干跑 R1–R5**<br>（`B48–B52`） | R1 Windows Codex 只读沙箱拒绝系统 `%TEMP%` cwd；R2 `worker_runtime.py` 硬编码 120s 超时；R3 bootstrap wrapper 重复持锁撞 `E_LEDGER_BUSY`；R4 沙箱 DACL 与宿主 token 不一致；R5 首钉基线增量/TOCTOU | `REAL_TOOLING_DEFECT` + `REAL_PRODUCT_DEFECT` | [REMEDIATION-V3/status.md#L20](file:///F:/codist/dispatch/M10/REMEDIATION-V3/status.md#L20)、[defect-log.md#L83-L87](file:///F:/codist/dispatch/M10/defect-log.md#L83-L87) | **真缺陷**（4 项真实沙箱/运行时缺陷 + 1 项首钉校验缺陷） | 工作区内 `.tmp/` cwd、可配置超时、锁外预检、常规 SHA256 内容比对 | **前 4 项合理，B52 严重过头**：为防假想同盘硬链接篡改，升级为 Win32 file-ID 句柄封存与 `sys.setprofile` Python 帧钩子 |
| **`DRW-0065` 干跑/作者链 R6–R16** | 每轮修图产生的新作者会话 `.log` 未列入图纸自身 `forbidden[]` 与必读材料清单；`agy neon` 干跑输出截断；授权文档 1 处 `\x1bffort` 控制字符报错 | `OVERENGINEERING` + `PROCESS_FAILURE` | [REMEDIATION-V3/status.md#L20](file:///F:/codist/dispatch/M10/REMEDIATION-V3/status.md#L20)、[REMEDIATION-V3/status.md#L47-L120](file:///F:/codist/dispatch/M10/REMEDIATION-V3/status.md#L47-L120)、[DRW-0065.md#L26-L28](file:///F:/codist/drawings/DRW-0065.md#L26-L28) | **过度工程**（自引用哈希死循环） | 作者运行日志放 `run/` 不入图纸 `forbidden[]`；直接修掉源文件 1 个控制字符；一次性读文件 | **极度过头**：叠出 120 项 `forbidden`、77 份必读材料（4.12 MB），逼 `agy neon` 跑 **540 次 8 KiB 分块命令** 并专写 ANSI 剥离器 |
| **`DRW-0065` PRD 合法化与 Carbon 传输 R17–R23** | `PRD-0001 rev54` + 77 份材料超单轮输出上限（65k output tokens）；围绕首钉注册回放设计 `@5` 九件套封存协议 | `REAL_TOOLING_DEFECT` + `OVERENGINEERING` | [REMEDIATION-V3/status.md#L121-L173](file:///F:/codist/dispatch/M10/REMEDIATION-V3/status.md#L121-L173)、[operator-authorizations.md#L475-L500](file:///F:/codist/dispatch/M10/operator-authorizations.md#L475-L500) | **传输限制是真工具问题，但 `@5` 九件套与五段流式宿主是重度过度工程** | 按操作员 `19:36` 已给的流程豁免，仅聚焦 30 行 `claims_check` 方案本身评审 | **严重过头**：无视操作员“流程合规豁免”授权，造出 5400s 五段双向流式宿主、1-based 行号映射器与 9 工件注册回放仪式 |
| **`DRW-0065/T01` 与 PR #3/#4/#5 生产/通道修复**<br>（`B54/B56–B59/B62/B66`） | `claims_check.py` 列表 `target` 崩溃；`activation.py` 账本轮转竞态与吞 `LedgerBusy`；`failed` 终态无法重派；`agy` Windows 30,000 字符命令行上限；`custom-cli` 评审 argv 注入风险 | `REAL_PRODUCT_DEFECT` + `REAL_TOOLING_DEFECT` | [defect-log.md#L89-L101](file:///F:/codist/dispatch/M10/defect-log.md#L89-L101)、[activation.py#L46-L70](file:///F:/codist/src/codist/activation.py#L46-L70)、[channel_adapter.py#L315-L348](file:///F:/codist/src/codist/channel_adapter.py#L315-L348) | **真缺陷**（生产正确性、通道 stdin 传输、安全参数传递） | `claims_check` 列表展开、`activation` 重试、`supervisor_resume` 终态裁决、`agy` 走 stdin NDJSON | **基本合理（均已合入 `origin/main`）**；唯独 `B61` 为卡 475 行上限做单行压缩过头 |
| **PR #3/#4/#5 云端评审噪音与分支卫生**<br>（`B53/B55/B60/B64/B67/B68`） | 云端 PR #3 r1 把已确认 V3 基线与历史已知红测 `B14/B18` 当新 P0；未隔离 worktree 把 29 个 `.tmp/` 脚本打进提交；Drive 通知误停督导 | `REVIEW_OVERREACH` + `FIXTURE_OR_BASELINE_DEBT` + `PROCESS_FAILURE` | [REMEDIATION-V3/status.md#L211-L268](file:///F:/codist/dispatch/M10/REMEDIATION-V3/status.md#L211-L268)、[defect-log.md#L88-L103](file:///F:/codist/dispatch/M10/defect-log.md#L88-L103) | **非新产品缺陷**（云端上下文缺失 + 提交卫生失控） | 给云端 reviewer 喂基线说明、按精确路径暂存、Drive 通知改异步非阻塞 | **后期纠偏合理**（PR #5 已落地非阻塞评审规则），但 `.tmp/` 29 个脚本仍遗留待清 |
| **`DRW-0064/T01` r8–r21 及最终 r2 核心时间/可见性分裂**<br>（T1/B/C/E/G/H/J 族 + `D-923b7e74` `F-01/02/03/06`） | 写入时间戳进了 `Ledger.append`，但门禁时钟、可见前缀、幂等后缀仍在 15 个模块 64 处手写；最终 r2 仍抓出 `supervisor_wake` 早退漏槽、`drawing` 关图读物理全表、`evidence.waived` 时钟回拨、`dispatch/activation` 未过可见门 | `REAL_PRODUCT_DEFECT` + `PROCESS_FAILURE` | [investigation-t01-repair-recurrence.md#L53-L139](file:///F:/codist/dispatch/M10/investigation-t01-repair-recurrence.md#L53-L139)、[D-923b7e747efe4a8f9fcc3b029af0717d.json](file:///F:/codist/reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json) | **真产品缺陷**（跨模块契约未收口），叠加 **14 轮不触发两轮止损的流程失败** | 方案 A 已建立 `Ledger.gate_view()` 与 `classify_suffix()`；剩余 4 处漏点仅需 ~25–35 行收口 | **前期盲修 14 轮不足，后期反手拆 128 KB `DRW-0066` 又极端过头** |
| **`DRW-0064/T01` r10–r21 行数封顶挤压回归与夹具债**<br>（F/K/L/N 族 + `B69/B70`） | 8 个 `supervisor_*.py` 卡死 `400/400` 行，为塞新逻辑把代码压成单行分号/三元表达式并挪去 `activation.py`，诱发循环导入、崩溃恢复错乱及 `F-01` 早退 bug；`B70` Windows 只读位导致 `rmtree` 失败 | `OVERENGINEERING` + `REAL_PRODUCT_DEFECT` + `FIXTURE_OR_BASELINE_DEBT` | [investigation-t01-repair-recurrence.md#L140-L157](file:///F:/codist/dispatch/M10/investigation-t01-repair-recurrence.md#L140-L157)、[supervisor_wake.py#L236-L240](file:///F:/codist/src/codist/supervisor_wake.py#L236-L240)、[defect-log.md#L104-L105](file:///F:/codist/dispatch/M10/defect-log.md#L104-L105) | **行数棘轮教条化（过度工程）直接制造出的真回归** + 旧测试夹具债 | 用已授权 `+50%` 棘轮配额或正常拆函数，展开正常多行控制流；测试 teardown 清只读位 | **过头**：为保 `400` 行数字好看而牺牲可读性与状态机正确性 |
| **`DRW-0064/T01` r15–r21 AST 污点扫描军备竞赛与自证 golden**<br>（I 族 12 条 + `F-04/F-05`） | Reviewer 连续 7 轮构造生产代码 0 实例的 Python 解包/下标 AST 反例；`F-05` 测试拿当前投影和自己比对充当“改造前等价” | `REVIEW_OVERREACH` + `OVERENGINEERING` + `FIXTURE_OR_BASELINE_DEBT` | [investigation-t01-repair-recurrence.md#L158-L175](file:///F:/codist/dispatch/M10/investigation-t01-repair-recurrence.md#L158-L175)、[D-923b7e747efe4a8f9fcc3b029af0717d.json](file:///F:/codist/reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json) | **AST 追逐是评审越界 + 自证过度工程**；`F-05` 自比对是真实测试夹具缺陷 | 改为锁门禁源头 `gate_view()` 解包 + 冻结改造前紧凑摘要 fixture；删 AST 语法变体追逐 | **严重过头**：把静态测试写成脆弱的 Python 编译器插件，又在 `DRW-0066` 膨胀为 2090 事件整库拷贝 + 双 Git tag |
| **`DRW-0066` 评审 Attempts #1–#6 工具/分片摩擦** | 漏传 `--at`；>48 KiB 触发 `doc_review.py` 双分片 rubric 合并冲突；`closure` 层级写错 `cli`；校验器拒 `AC-236/c1` 斜杠写法与 N4 `"ast"` 子串 | `REAL_TOOLING_DEFECT` + `PROCESS_FAILURE` | [doc_review.py#L21](file:///F:/codist/src/codist/doc_review.py#L21)、[doc_review.py#L44](file:///F:/codist/src/codist/doc_review.py#L44)、[run-drw0066-review-wide.py#L30-L39](file:///F:/codist/run/tools/run-drw0066-review-wide.py#L30-L39)、`reviews/attempts/*.001.fail.json` | `doc_review` >48 KiB 多分片 rubric 冲突是**真工具缺陷**；其余为用法/书写失误 | 图纸控制在 `<48 KiB` 单分片天然过门；后续走独立小工具单修 `doc_review.py` | **极端过头且有害**：写 `run-drw0066-review-wide.py` 运行时 monkey-patch `MAX_SHARD_BYTES=192KiB` 和 `build_doc_prompt`，**直接导致正式注册时 `verify_document_receipt` 的 `prompt_sha256` 验签必败** |
| **`DRW-0066` 正文评审 Shards #1–#23（Attempts #5–#29）跨图迁移死锁与预写代码膨胀** | 在 `DRW-0064` 未关图下拆 `DRW-0066`，撞上 `REQ-73` 跨图归属锁、`AC-78` 禁写测试目录、`AC-212` `superseded_chain` 关图顺序；为堵 LLM 追问的假想竞态不断加造“注册批 PR + 首派/修复轮双 override + 三方未启动证据 + 5 个新 CLI 子命令” | `OVERENGINEERING` + `PROCESS_FAILURE` + `REVIEW_OVERREACH` | [drw0066-review-debug.json](file:///F:/codist/run/drw0066-review-debug.json)、[ownership.py#L1103-L1150](file:///F:/codist/src/codist/ownership.py#L1103-L1150)、[supervisor_lineage.py#L191](file:///F:/codist/src/codist/supervisor_lineage.py#L191)、[review_docs.py#L25](file:///F:/codist/src/codist/review_docs.py#L25)、`ledger seq 2078–2100` | **纯自造流程死锁与重度过度工程**，并在未立项预写代码中制造出新的**真产品缺陷** | **不拆跨图五批工程**：留在 `DRW-0064 rev3` 修完 `T01` ~25 行尾差，清退全部未立项预写代码 | **失控级过头**：连续 22 轮未止损，图纸涨到 128 KB 仍未过审，`build_t11()` 至今仍违反 `WRITES_FORBIDDEN`，账本被塞入 23 条 `operator.override` |

### 3.1 拐点明确判定：有没有“每轮都是真缺陷”？从第几轮变成过度工程/流程失败？

1. **确有“连续多轮都是真缺陷”的早期区间**：
   - `DRW-0065` **第 1–5 轮干跑**（`B48–B52`）及 **PR #3 首轮生产/通道修复**（`claims_check`、`activation`、`supervisor_resume`、`channel_adapter` stdin）全部对应真实产品或沙箱/通道缺陷。
   - `DRW-0064/T01` **r8–r14**（及方案 A 后的 **最终 r2 `D-923b7e74` 的 4 条代码 P1**）确属“只改了 `append` 时间戳、漏收口 15 个模块门禁时钟与可见前缀”导致的真产品漏点——但 r8–r14 之所以要拖 7 轮，本身已是“未集中收口 API 就逐点打补丁”的流程失败。
2. **三条链滑向过度工程与流程失败的精确拐点**：
   - **`DRW-0065`：第 6–9 轮为拐点，第 11–23 轮完全变为过度工程/仪式自锁**（作者日志自引用进 `forbidden[]`、540 段 8 KiB 分块干跑、`@5` 九件套封存重放）。
   - **`DRW-0064/T01`：第 15 轮（r15）为拐点，r15–r21 主要矛盾变为评审越界与过度工程**（连续 7 轮追逐 0 生产实例的 AST 语法变体 + 为保 400 行红线压出新 bug + 违反两轮止损）。
   - **`DRW-0066`：第 2 次正文评审（总第 8 次 attempt，`14:50`）起至第 29 次（`18:44`）连续 22 轮**，100% 属于跨图拆分路线选错后引发的过度工程与流程失败。

---

## 4. 非收敛的 5 个主根因

1. **自引用哈希封存与移动靶（修一次就作废上一轮全部证据）**
   - `DRW-0065` 把每轮作者修复会话 `.log` 写进图纸自身 `forbidden[]`、77 份必读清单与评审绑定中：任何一处散文微调都会改变候选 SHA256 并新增一份作者 `.log`，反过来令刚跑完的干跑与评审绑定失效。
   - `DRW-0066` 每改一次候选就跑 [record-drw0066-host-binding.py](file:///F:/codist/run/tools/record-drw0066-host-binding.py) 往主账本追加一条 `operator.override`（连追 **23 条，`seq 2078–2100`**），同时 `doc_review` 因候选 `target_sha256` 改变一律退回 `mode="baseline"` 全量重审（[doc_review.py#L221-L240](file:///F:/codist/src/codist/doc_review.py#L221-L240)），连刚冻结在 `seq 2090` 的 `T11-full-ledger` 快照也当场过期。

2. **把 Reviewer 对假想竞态与证据仪式的追问，当成无限扩张的产品需求**
   - 当 LLM reviewer 指出跨图迁移说明有缝隙时，正确动作是**砍掉跨图迁移机制**；实际动作却是顺着 reviewer 胃口不断往 [DRW-0066.md](file:///F:/codist/drawings/DRW-0066.md) L5/L20 塞新机制：“注册批前置代码 PR” → “`early-handover` 一次性 override” → “首派替换 override + 修复轮替换 override” → “三方未启动证据（账本扫描 + worktree/branch 扫描 + 锁快照）+ 迟到启动凭据” → “5 个新 `codist.review` CLI 写入口”。
   - 图纸从 **87,968 B 膨胀到 128,109 B**，每多写 5,000 字新机制就暴露出 6 个新的边界漏洞，导致 23 轮 shard 评审每轮稳定产出 5–8 个 P1，零收敛趋势。

3. **用“拆新图 + 未立项预写模块 + 源码硬编码特判”绕 25 行局部修复，自造跨图门禁死锁**
   - 对照 `origin/main`，`DRW-0064/T01` 全部已做生产改动仅 **5 文件 67 行**，`D-923b7e74` 剩余 4 个代码漏点仅需约 **25–35 行**。
   - 但在 `DRW-0064` 仍处于 `open` 状态时强行拆出 `DRW-0066` 接管同一批模块，直接撞上 `REQ-73 / AC-92`（[ownership.py#L1217-L1249](file:///F:/codist/src/codist/ownership.py#L1217-L1249) 禁止未关图移交模块）与 `AC-212`（`superseded_chain` 要求后继图全部任务先 `accepted` 才能关旧图）。
   - 为绕开这条本该保护架构边界的门禁，在 `DRW-0066` **尚未通过评审、尚未注册、尚未派工** 时，就提前在工作区手写了 13 个代码/测试文件（约 1,100 行），在 `io` 层 [ownership.py#L1103-L1150](file:///F:/codist/src/codist/ownership.py#L1103-L1150) 硬编码 `"DRW-0066"` 特判，并埋下 `NameError` 与违反 `REQ-210` 的新真缺陷。

4. **行数棘轮（Ratchet）被游戏化，直接诱发并掩盖真实生产控制流缺陷**
   - `supervisor_wake.py`、`supervisor.py`、`supervisor_adhoc.py` 等 8 个模块被钉死在 `400/400` 行（`channel_adapter.py` `475/475` 行）。
   - 为不触发棘轮报警，代码被压成 `if ended is not None: return {"action": "in_flight"}`、`budget = (_load_budget(self.root) if ...)` 这类单行复合语句或塞进异层模块 `activation.py`，直接造成 `D-923b7e74` 头号真缺陷 `F-01`（[supervisor_wake.py#L236-L238](file:///F:/codist/src/codist/supervisor_wake.py#L236-L238) 看见 `ENDED` 早退泄漏 `self.active` 与预算槽）以及 r20 的循环导入。

5. **两轮止损纪律“该停不停、该修反拆”的双向失灵**
   - 图纸干跑与 `doc_review` 没有接入硬性的两轮止损门，导致 `DRW-0065` 连跑 23 轮、`DRW-0066` 连跑 28 次失败 attempt 无人叫停。
   - 反过来，在 `DRW-0064/T01` 已经完成方案 A 架构收口（`Ledger.gate_view()` + `classify_suffix()` 已落地，23×4 矩阵测试已建好）、仅剩 4 处几行级调用点漏网时，却机械套用 [investigation-t01-repair-recurrence.md#L331](file:///F:/codist/dispatch/M10/investigation-t01-repair-recurrence.md#L331) 的“若再失守就拆图”，把一个 **已完成 90% 的单任务** 推翻重做成 **5 批次跨图迁移工程**，真实尾差反而一直没修。

---

## 5. 修复方向审计（保留 / 简化 / 回退 / 延期）

### 5.1 十项对象逐一定性表

| 审计对象 | 定性结论 | 核查依据与判断理由 |
|---|---|---|
| 1. `DRW-0066` 四任务拆分（含前置“注册批”共五批） | **不必要/应删或降级** | [DRW-0064.md](file:///F:/codist/drawings/DRW-0064.md) `rev3` 原本就是清晰的 `T01`（`REQ-210` 时间收口）+ `T02`（`REQ-211` 谱系收敛）两任务。把仅剩 ~25 行尾差的 `T01` 拆成“注册批 + `T11` + `T12` + `T14`”跨图五批，是所有归属锁冲突、预写代码和 28 次评审失败的总源头；且生成器 [build-drw0064-rev4-candidate.py#L108](file:///F:/codist/run/tools/build-drw0064-rev4-candidate.py#L108) 至今仍把 `tests/test_*.py` 放进 `T11.writes`，违反 `AC-78` `WRITES_FORBIDDEN`。 |
| 2. `review_docs.py` 与 `supervisor_lineage.py` 两个新生产模块 | **必要但实现过度** | 在 [ARCH-0001.md#L3871](file:///F:/codist/arch/ARCH-0001.md#L3871)、[ARCH-0001.md#L3975](file:///F:/codist/arch/ARCH-0001.md#L3975) 中，两模块均为 `REQ-211` 已登记的 `planned` 模块（`supervisor_lineage` 放纯领域计算，`review_docs` 作 `service` 薄层可避免 `supervisor_bundle [service] -> review [cli]` 反向依赖）。**但当前工作区预写的 653 行草稿严重失格**：硬编码 `"DRW-0066/T11"`、自造 5 个未授权 CLI 子命令与替换 override、[supervisor_lineage.py#L191](file:///F:/codist/src/codist/supervisor_lineage.py#L191) 存在必崩 `NameError`，且 [review_docs.py#L25](file:///F:/codist/src/codist/review_docs.py#L25) 等多处裸调 `datetime.now()` 与物理 `verified_events()` 直接违反 `REQ-210`。 |
| 3. `scripts/drw0066_preflight.py` 及 A→C 迁移 | **不必要/应删或降级** | 纯粹为服务“不关 `DRW-0064` 先切 `DRW-0066`”的跨图迁移脚本；若留在 `DRW-0064 rev3` 收口，A→C 状态迁移根本不存在。且脚本 [drw0066_preflight.py#L161](file:///F:/codist/scripts/drw0066_preflight.py#L161) 直接读物理 `verified_events()`，自身就不符合 `REQ-210`。 |
| 4. `early-handover` 一次性 override | **不必要/应删或降级** | 在 `io` 层 [ownership.py#L1103-L1150](file:///F:/codist/src/codist/ownership.py#L1103-L1150) 反向读取 `Ledger` 并硬编码 `"DRW-0066"` / `"DRW-0064"`，为绕过 `REQ-73 / AC-92` 在核心归属校验器上凿洞。好在官方账本尚未追加该 override，应直接回退。 |
| 5. `T11` 全账本 2090 事件快照、四投影 golden、56 次历史倒序证明 | **必要但实现过度** | `AC-236/c4` 与 `D-923b7e74` `F-05` 确实要求补齐**改造前四投影字节等价证明**与**56 处历史物理倒序零新增阻断证明**；但把已被 `seq 2078–2090` 污染的整份 `ledger/` 拷进 `dispatch/DRW-0066/T11-full-ledger/`、打两个本地 Git tag、再从 tag 提取 7 个源码文件重建基线严重过度。只需在测试夹具中固定 `origin/main`（`seq 2065`）改造前四投影规范化 JSON/SHA256 golden 即可。 |
| 6. 23 轮 `DRW-0065` 的作者链、材料封存、host binding、Carbon 分块宿主 | **不必要/应删或降级** | 15 条作者 `.log` 自引用进 `forbidden[]`、77 份文件全读仪式、540 段 8 KiB 分块读取脚本、Win32 file-ID 句柄封存与 `@5` 九件套重放应**彻底退役、禁止复刻**；23 轮中唯一有持久工程价值的产物只有已合入 `main` 的 `channel_adapter.py` `agy` stdin NDJSON 传输修复。 |
| 7. 192 KiB 单内容分片与 wrapper 错误码映射（`run-drw0066-review-wide.py`） | **必要但实现过度** | 它暴露了 [doc_review.py#L21](file:///F:/codist/src/codist/doc_review.py#L21)、[doc_review.py#L350](file:///F:/codist/src/codist/doc_review.py#L350) 两个真工具缺陷（>48 KiB 多分片 rubric 抢项 + `E_MILESTONE_NOT_READY` 未映射）；**但用外部脚本 monkey-patch `build_doc_prompt` 是致命错误**：正式注册时 [review_checks.py#L1543](file:///F:/codist/src/codist/review_checks.py#L1543) 调原生 [doc_review.py#L372](file:///F:/codist/src/codist/doc_review.py#L372) 重算 `prompt_sha256` 必报 `PROMPT_HASH_MISMATCH`。必须停用 wrapper，图纸瘦身到 `<48 KiB` 走原生单分片，工具缺陷另立小单正修 `doc_review.py`。 |
| 8. `line-limit/ratchet` 为迁就实现而压缩代码 | **不必要/应删或降级** | 反模式。单行分号/条件表达式挤压直接制造了 `supervisor_wake.py:236` `F-01` 早退漏槽 bug 并恶化审计难度；应使用已授权的 `+50%` 棘轮配额或按职责正拆函数/模块。 |
| 9. 新图（`DRW-0066`）是否比继续修 `DRW-0064` 更简单 | **不必要/应删或降级**（明确更复杂） | 继续修 `DRW-0064 rev3`：`T01` 仅差 ~25–35 行生产修复 + ~30 行测试补强，无需跨图移交、无需 override、无需“注册批”、无需修 `DRW-0064 rev4`；新开 `DRW-0066` 则把 2 步闭环膨胀成 6+ 个评审/PR 周期且卡死在自造门禁中。 |

### 5.2 四清单（只读审计建议，不在此刻执行回退）

- **应保留**
  1. `origin/main`（`edf9dd08`）已合入的全部 V3 修复成果（`claims`/`claims_check`、`channel_adapter` `agy` stdin NDJSON、`activation` 轮转竞态修复、`supervisor_resume` `failed` 终态裁决、PR #5 `drive-review` 非阻塞规则）。
  2. `C2 组` `DRW-0064/T01` 的核心有效收口设计：[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py) 的 `Ledger.gate_view()` / `classify_suffix()`、[test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py) 的 23×4 时间矩阵框架，以及 [test_worker_contract.py](file:///F:/codist/tests/test_worker_contract.py) 的 `B70` Windows 只读位修复。
  3. [formal-review-history.json](file:///F:/codist/dispatch/DRW-0066/formal-review-history.json) 中对 `T01` 15 份失败评审报告的盘点数据（仅作 `T02` `REQ-211` 历史台账参考输入，不保留其迁移脚本）。

- **应简化**
  1. **`F-05` 四投影改造前等价测试**：用 `origin/main`（`seq 2065`）预生成的紧凑规范化摘要 fixture 替代 `dispatch/DRW-0066/T11-full-ledger/` 整库拷贝与双本地 Git tag。
  2. **`F-04` 时间门禁静态校验**：在 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py) 中仅校验已登记门禁模块必须通过 `gate_view()` 绑定 `(gate_dt, visible)` 且禁止裸 `datetime.now` / 裸 `verified_events()`，不再追逐任意 Python 解包/下标 AST 变体。
  3. **`REQ-211`（归入 `T02` 实现）**：`supervisor_lineage.py` 只做纯领域谱系计数（`6 fails / 3 repairs` → `BLOCK_LINEAGE_NONCONVERGENT`），`review_docs.py` 只做 `≤100` 行的 `land_formal_review` 落盘对账服务（且一律经 `Ledger.gate_view()` 读账本），砍掉 5 个额外 CLI 子命令与双层替换 override 状态机。

- **应回退**（先落补丁备份到仓外/归档区，确认后再清退）
  1. `A 组` 全部候选与迁移产物：[DRW-0066.md](file:///F:/codist/drawings/DRW-0066.md)、`dispatch/DRW-0066/`、[plan-b-design.md](file:///F:/codist/dispatch/DRW-0064/plan-b-design.md)、[rev4-candidate.md](file:///F:/codist/dispatch/DRW-0064/rev4-candidate.md)、[drw0066_preflight.py](file:///F:/codist/scripts/drw0066_preflight.py)。
  2. `B 组` 未立项预写文件与侵入钩子：[review_docs.py](file:///F:/codist/src/codist/review_docs.py)、[supervisor_lineage.py](file:///F:/codist/src/codist/supervisor_lineage.py)、[test_drw0066_preflight.py](file:///F:/codist/tests/test_drw0066_preflight.py)、[test_drw0066_time_gates.py](file:///F:/codist/tests/test_drw0066_time_gates.py)，以及 [ownership.py](file:///F:/codist/src/codist/ownership.py) 的 `_early_handover_override`、[review.py](file:///F:/codist/src/codist/review.py) 的 +120 行子命令、[dispatch.py](file:///F:/codist/src/codist/dispatch.py) / [supervisor_bundle.py](file:///F:/codist/src/codist/supervisor_bundle.py) 的 `review_docs` 钩子、[codes.py](file:///F:/codist/src/codist/codes.py) 的 `owner="T12"`（`flow_model.py` / `ledger_shapes.py` 的 `@3` 改动留到 `T02` 正式施工再入）。
  3. `run/tools/` 下的 `run-drw0066-review-wide.py`、`record-drw0066-host-binding.py`、`record-drw0066-early-handover.py`、`build-drw0064-rev4-candidate.py`。
  4. [supervisor_wake.py#L236-L240](file:///F:/codist/src/codist/supervisor_wake.py#L236-L240) 与 [supervisor.py#L267](file:///F:/codist/src/codist/supervisor.py#L267) 为凑 400 行硬压的单行复合语句。

- **应延期**（放入后续独立小图或 M10 收尾单，绝不塞进当前时间/谱系收口任务）
  1. [doc_review.py](file:///F:/codist/src/codist/doc_review.py) >48 KiB 多分片 rubric 归属与 `E_MILESTONE_NOT_READY` 错误码映射修复。
  2. `B17`（[next.py#L516](file:///F:/codist/src/codist/next.py#L516)、[supervisor_adhoc.py#L122](file:///F:/codist/src/codist/supervisor_adhoc.py#L122) 声明写集误作阻断式允许列表）与 `B6/B16`（[drawing_rituals.py#L185-L191](file:///F:/codist/src/codist/drawing_rituals.py#L185-L191) `amend --apply` 事件顺序与半写泄漏）。
  3. `B1/B9`（`agents.json` worker `sandbox` 配置化）、`B49`（`worker_runtime` 轮次上限配置化）、`B56`（`supervisor_watch` 注入 lease 环境变量）、`B63`（`review_channel` 快照口径统一）。
  4. 存量历史红测 `B14`（`test_m10_dispatch_wiring` 49 项）、`B18/B25`、`B67`（`review_debt` 覆盖率门禁）及 `.tmp/` 29 个历史脚本清理（[TODO.md#L35](file:///F:/codist/docs/TODO.md#L35)）。
  5. `REQ-213`（`repair_admission`）、`REQ-214`（`arch_compass`）及 M10C 剩余功能卡。

---

## 6. 真实剩余缺陷（10 条，按严重度排序）

| # | 严重度 | 缺陷摘要 | 复现或确证证据 | 实际影响 | 最小修复边界（文件级） | 是否值得继续 `DRW-0066` |
|---:|:---:|---|---|---|---|---|
| 1 | **P1** | `supervisor_wake.tick()` 见可见 `dispatch.ENDED` 立即早退，永久泄漏 `self.active` 与预算槽 | [supervisor_wake.py#L236-L238](file:///F:/codist/src/codist/supervisor_wake.py#L236-L238) + [D-923b7e747efe4a8f9fcc3b029af0717d.json](file:///F:/codist/reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json) `F-01`：当 worker 已写 `dispatch.completed` 而 `self.active` 仍在内存时，第 236 行直接 `return {"action": "in_flight"}`，跳过后续 `poll()` 清理与收据落盘 | 督导守护进程在同一进程内卡死在假 `in_flight`，后续 tick 无法推进或释放并发槽 | [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py)（约 4–6 行：仅在 `self.active is None` 时早退；若 `self.active` 存在则走正常清理回收分支） | **否**（`DRW-0064/T01` 原声明写集内即可直修） |
| 2 | **P1** | `dispatch.once` 先写 `dispatch.requested` 后做激活校验，且 `activation.require_active` 读物理全表而非可见前缀 | [dispatch.py#L720-L726](file:///F:/codist/src/codist/dispatch.py#L720-L726)、[activation.py#L52](file:///F:/codist/src/codist/activation.py#L52)、[activation.py#L62-L70](file:///F:/codist/src/codist/activation.py#L62-L70) + `D-923b7e74` `F-06`：屏障后被隐藏的 `drawing.activated` 仍能放行 `dispatch.once` 启动真实 worker，且拒绝路径已先污染账本 | 违反 `REQ-210 / AC-236` 单一可见前缀不变量；未激活图纸可在屏障后偷跑派工或留下脏 `dispatch.requested` | [dispatch.py](file:///F:/codist/src/codist/dispatch.py)、[activation.py](file:///F:/codist/src/codist/activation.py)（约 10 行：`require_active` 移到 `append("dispatch.requested")` 之前，并支持传入 `visible` 事件切片） | **否**（`DRW-0064/T01` 已覆盖两文件） |
| 3 | **P1** | `drawing.close_drawing` 的 `_accepted_task` 仍读物理全表 `verified_events()` | [drawing.py#L1208-L1209](file:///F:/codist/src/codist/drawing.py#L1208-L1209)、[drawing.py#L1232](file:///F:/codist/src/codist/drawing.py#L1232)、[drawing.py#L1263](file:///F:/codist/src/codist/drawing.py#L1263) + `D-923b7e74` `F-02`：前文已调 `gate_view()`，但第 1209 行又重新调 `ledger.verified_events()` | 屏障后隐藏的 `task.accepted` 可被用来提前把图纸关进 `drawing.closed` | [drawing.py](file:///F:/codist/src/codist/drawing.py)（约 5 行：直接复用第 1205 行 `gate_view()` 返回的 `visible` 序列） | **否**（5 行局部改动） |
| 4 | **P1** | 奠基前 `evidence.waived` 授权过期校验使用调用方传入的历史 `at` 而非真实提交时钟 | [ledger_store.py#L91](file:///F:/codist/src/codist/ledger_store.py#L91)、[ledger_store.py#L97](file:///F:/codist/src/codist/ledger_store.py#L97)、[drawing.py#L1153-L1157](file:///F:/codist/src/codist/drawing.py#L1153-L1157) + `D-923b7e74` `F-03`：奠基事件前 `floor` 为 `None`，`gate_view(clock=...)` 直接回传了历史 `at` | 调用方在奠基前传入过期前旧时间戳即可绕过 `grant` 的 `expires_at` 检查 | [ledger_store.py](file:///F:/codist/src/codist/ledger_store.py)、[drawing.py](file:///F:/codist/src/codist/drawing.py)（约 5 行：门禁判定时钟始终取注入墙钟与 `floor` 的单调上界，不吃调用方传入的旧事件 `at`） | **否**（`DRW-0064/T01` 原声明写集内） |
| 5 | **P1** | **当前脏工作区 B 组预写代码引入的新缺陷**：`supervisor_lineage.py` 必崩 `NameError`、`review_docs.py` 违反 `REQ-210`、`ownership.py` 越层读账本、假时间测试 | ① [supervisor_lineage.py#L191](file:///F:/codist/src/codist/supervisor_lineage.py#L191) 引用未定义变量 `expected_scope`（调 `verify_replacement_override` 必抛 `NameError`）；② [review_docs.py#L25](file:///F:/codist/src/codist/review_docs.py#L25)、[review_docs.py#L56](file:///F:/codist/src/codist/review_docs.py#L56)、[review_docs.py#L112](file:///F:/codist/src/codist/review_docs.py#L112)、[review_docs.py#L303](file:///F:/codist/src/codist/review_docs.py#L303) 裸调 `datetime.now()` 与 `verified_events()`；③ [ownership.py#L1108](file:///F:/codist/src/codist/ownership.py#L1108) 在 `io` 层读 `Ledger` 并硬编码 `"DRW-0066"`；④ [test_drw0066_time_gates.py#L15-L84](file:///F:/codist/tests/test_drw0066_time_gates.py#L15-L84) 名为 `time_gates` 实则零时钟注入 | 若按 `DRW-0066` “注册批”直接提交，会把确定性运行时崩溃、分层违规与反 `REQ-210` 暗门带进主干 | 回退 B 组全部预写草稿与钩子（见 §5.2“应回退”清单） | **否**（正是继续 `DRW-0066` 才会引爆的自造缺陷） |
| 6 | **P1** | `doc_review.py` >48 KiB 多分片 rubric 抢项缺陷，以及 `run-drw0066-review-wide.py` monkey-patch 破坏正式注册验签 | [doc_review.py#L21](file:///F:/codist/src/codist/doc_review.py#L21)、[doc_review.py#L44](file:///F:/codist/src/codist/doc_review.py#L44) 按 48 KiB 切分片但每片均要求完整 rubric 集合，合并时触发重复 rubric 冲突；而 [run-drw0066-review-wide.py#L30-L39](file:///F:/codist/run/tools/run-drw0066-review-wide.py#L30-L39) 篡改 `build_doc_prompt` 后，正式注册时 [review_checks.py#L1543](file:///F:/codist/src/codist/review_checks.py#L1543) 重算原生 `prompt_sha256` 必不匹配 | >48 KiB 文档无法原生过审；用当前 wrapper 就算审出 `pass` 也**无法通过 `drawing register` 验签** | 当下停用 wrapper 并保持图纸 `<48 KiB`；后续独立工具单修改 [doc_review.py](file:///F:/codist/src/codist/doc_review.py) | **否**（128 KB 的 `DRW-0066` 正好踩死此雷） |
| 7 | **P1** | `REQ-211 / AC-237` 施工谱系非收敛熔断（6 次失败评审 / 3 轮修复升 `@3 BLOCK_LINEAGE_NONCONVERGENT`）尚未在主干交付 | [ARCH-0001.md#L3975](file:///F:/codist/arch/ARCH-0001.md#L3975) 仍标 `planned`；`origin/main` 的 [flow_model.py](file:///F:/codist/src/codist/flow_model.py) 仍为 `@2`，失败评审仍散落在 `reviews/attempts/` 与未落盘目录 | 任务级修复循环仍缺账本投影层的硬熔断（只能靠人工盯着停） | 在 `DRW-0064/T02` 中交付精简版 [supervisor_lineage.py](file:///F:/codist/src/codist/supervisor_lineage.py)、薄层 [review_docs.py](file:///F:/codist/src/codist/review_docs.py)、[flow_model.py](file:///F:/codist/src/codist/flow_model.py)、[ledger_shapes.py](file:///F:/codist/src/codist/ledger_shapes.py)、[supervisor_converge.py](file:///F:/codist/src/codist/supervisor_converge.py) | **否**（本就是 `DRW-0064/T02` 的既定职责） |
| 8 | **P1** | 声明写集在 `next.py` / `supervisor_adhoc.py` 中仍被当成阻断允许列表（`B17`），且 `drawing_rituals.py` `amend --apply` 事件顺序颠倒（`B6/B16`） | [next.py#L516](file:///F:/codist/src/codist/next.py#L516)、[next.py#L574](file:///F:/codist/src/codist/next.py#L574)、[supervisor_adhoc.py#L122](file:///F:/codist/src/codist/supervisor_adhoc.py#L122) 报 `OUTSIDE_WRITE_SET` 阻断；[drawing_rituals.py#L185-L191](file:///F:/codist/src/codist/drawing_rituals.py#L185-L191) 先写 `task.activated` 后写 `drawing.activated` | 违反 `REQ-161 / AC-187`（只有 `forbidden` 是硬阻断）；图纸修编遇权限拒绝时会留下半套 `task.activated` 事件 | [next.py](file:///F:/codist/src/codist/next.py)、[supervisor_adhoc.py](file:///F:/codist/src/codist/supervisor_adhoc.py)、[drawing_rituals.py](file:///F:/codist/src/codist/drawing_rituals.py)（后续独立工具修复图） | **否**（与 `DRW-0066` 无关） |
| 9 | **P2** | 通道与运行时配置硬编码（`B1/B9` Codex `workspace-write`、`B49` 3600s 临时实验值、`B56` watch 缺 lease env、`B63` `git archive HEAD` 快照回退） | [channel_adapter.py#L119](file:///F:/codist/src/codist/channel_adapter.py#L119)、[defect-log.md#L33](file:///F:/codist/dispatch/M10/defect-log.md#L33)、[defect-log.md#L84-L98](file:///F:/codist/dispatch/M10/defect-log.md#L84-L98) | 跨宿主配置灵活性与 `R13 配置运行时化` 合规不足，但不阻断当前 `T01/T02` 收口 | [channel_adapter.py](file:///F:/codist/src/codist/channel_adapter.py)、`worker_runtime.py`、`supervisor_watch.py`、`review_channel.py`（延期至通道专项小图） | **否** |
| 10 | **P2** | `D-923b7e74` `F-04/F-05` 测试证据缺口（`gate_view` 解包绑定检查与改造前四投影 golden）及历史存量红测（`B14/B18/B25/B67`） | [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py) + `D-923b7e74` `F-04/F-05`；[defect-log.md#L46-L50](file:///F:/codist/dispatch/M10/defect-log.md#L46-L50) | `F-04/F-05` 不补齐会卡 `T01` 验收；`B14/B18` 属 V2 已登记存量基线债 | `F-04/F-05` 直接在 [test_ledger_time_view.py](file:///F:/codist/tests/test_ledger_time_view.py) 内约 30 行补齐；`B14/B18/B67` 按 `REMEDIATION-PLAN-V2.md` 专项治理 | **否** |

---

## 7. A/B 方案与推荐

### 7.1 两案对比表

| 维度 | **方案 A（强烈推荐）：立即停掉 128 KB `DRW-0066`，清退预写代码，回原链路最小收口** | **方案 B（不推荐）：继续当前 128 KB `DRW-0066`（注册批 + `T11–T14` + `0064 rev4`）** |
|---|---|---|
| **核心路径** | **A1（首选，零新图）**：备份后清退 A/B 组未立项改动，工作区对齐 `origin/main` + `C2` 7 文件基线；直接在已注册激活的 [DRW-0064.md](file:///F:/codist/drawings/DRW-0064.md) `rev3` 上修完 `T01` 的 `F-01..F-06`（~30 行生产 + ~30 行测试）过审合入，再做 `T02`（`REQ-211`；`T01 accepted` 后如有 `review_docs` 模块归属补充，用 1 次标准 `rev4` 局部修编即可）并正常关图。<br>**A2（备选，仅当操作员坚持退役 `0064` 另起新图）**：废除“注册批”与四拆，重写一份 **`<30 KB`、零前置代码、仅 `T11(REQ-210)+T12(REQ-211)` 两任务** 的极简新图，原生单分片过 `codist.review run`。 | 先修 `build_t11()` 的 `WRITES_FORBIDDEN` 违规；解决 128 KB 图纸离开 monkey-patch 无法过 `doc_review` 与 `verify_document_receipt` 验签的死结；向账本正式追加 `early_handover@1` override；修完 B 组预写代码的 `NameError` 与 `REQ-210` 违规并先过一轮 ~1,100 行“注册批 PR”；再串行跑 `T11 → T12 → T13 → T14` 四轮派工/评审/PR；最后再做 `DRW-0064 rev4` 修编评审与 `superseded_chain` 关图。 |
| **需写生产代码量** | `T01` 增量 **~25–35 行** + `T02` 净新增 **~250 行**（合计 **~285 行**） | 注册批 + 四任务 + 迁移脚本合计 **>1,300 行**（其中 ~60% 是迁移脚手架与一次性特判） |
| **评审与 PR 轮数** | **A1：2 轮任务评审 + 2 个 PR**（若 `T02` 补声明模块则 +1 次 `<48 KB` 图纸修编审）；**A2：1 轮图纸审 + 2 轮任务审** | **至少 6–7 轮正式评审 + 5–6 个 PR**（尚未计入 128 KB 图纸继续卡 `doc_review` 的重审轮次） |
| **门禁与架构破窗** | **A1：0 个 `ownership.py` 特判、0 个 `early-handover` override、0 个 monkey-patch、0 行未立项预写代码**；与当前 `codist.next` 输出 100% 一致（若 `PRD rev54__ARCH rev76` cone 需登记 `DRW-0064 rev3`，走标准 `impact@2` 补登即可【待验证】） | 必须在 `ownership.py` 留跨图破窗特判、向账本写多个一次性 override，且当前 `run-drw0066-review-wide.py` 产出的回执在 `drawing register` 时必因 `prompt_sha256` 失配被拒 |
| **收敛确定性** | **极高**：`T01` 仅剩 `D-923b7e74` 已精确定位到行号的 4 个真漏点 + 2 个测试夹具点，问题空间完全封闭 | **极低**：28 次失败 attempt 已实证 128 KB 跨图方案处于发散态 |

### 7.2 明确推荐与依据

- **明确推荐：方案 A（首选 A1：留在 `DRW-0064 rev3` 完成 `T01 → T02`；不继续当前 128 KB `DRW-0066/T11–T14` 路线）。**
- **推荐依据（非迎合式判断）**：
  1. 并不是“没有真缺陷”——§6 第 1–4、7 条（`supervisor_wake` 早退漏槽、`dispatch/activation` 可见门绕过、`drawing.close_drawing` 物理全表读、`evidence.waived` 奠基前时钟回拨、`REQ-211` 谱系熔断未交付）都是**必须真修、绝不能靠放宽门禁糊弄**的生产缺陷。
  2. 但这几处真缺陷的真实修复半径只有 **5 个已声明模块、约 25–35 行代码**。`DRW-0066` 之所以连卡 28 次 attempt，不是因为时间语义本身难到要拆 5 批，而是因为“在旧图未关时跨图接管同一批模块 + 预写 1,100 行未审注册批代码 + 用 128 KB 散文向 LLM 自证三方未启动竞态”把简单收尾变成了自锁迷宫。砍掉这套冗余迁移层，不仅**不削弱任何安全/并发/账本不变量**，反而保住了 `REQ-73` 模块单一归属与 `verify_document_receipt` 原生验签的完整性。

---

## 8. 未决与需要操作员决定的事项

1. **路线拍板（A1 / A2 / B 三选一）**：
   - 是否批准采用 **方案 A1**（停止 `DRW-0066`，备份并清退 A/B 组未立项改动，工作区快进对齐 `origin/main` `edf9dd08`，直接在 `DRW-0064 rev3` 上派工修完 `T01` 的 `F-01..F-06`，再推进 `T02`）？
2. **未提交账本尾部 `seq 2078–2100`（23 条 `DRW-0066` `operator.override`）的处置口径**：
   - [current.jsonl](file:///F:/codist/ledger/current.jsonl) 相对 `origin/main`（`seq 2065`）多出的 35 行均**尚未入 Git 提交**：其中 `seq 2066–2077`（12 条）是 `DRW-0064/T01` r1/r2 真实派工评审历史，而 **`seq 2078–2100`（23 条）全是未注册候选 `DRW-0066` 跑失败评审脚本留下的本地 `operator.override` 垃圾事件**。
   - 请操作员裁决：① 保留全部追加记录不动（严格遵守账本只追加不回滚习惯，但这 23 条无效 override 将永久留在账本中）；或 ② 由操作员显式授权，仅截回到 `seq 2077`（`DRW-0064/T01` r2 真实终态点）并同步重算 `ledger/HEAD.json`。**在操作员明确裁决前，严禁任何角色碰 `ledger/current.jsonl`。**
3. **正式废止尚未写账本的 `early-handover` 一次性授权**：
   - 确认作废 [operator-authorizations.md#L604-L629](file:///F:/codist/dispatch/M10/operator-authorizations.md#L604-L629) 中为 `DRW-0066` 准备的 `early_handover@1` 草案，禁止向账本追加该 override，并回退 [ownership.py#L1103-L1150](file:///F:/codist/src/codist/ownership.py#L1103-L1150) 特判代码。
4. **工具红线确认**：
   - 确认禁止使用 [run-drw0066-review-wide.py](file:///F:/codist/run/tools/run-drw0066-review-wide.py) 这类 monkey-patch `codist.doc_review` 内部常量与提示词构造器的外挂脚本；后续所有新图纸正文严格控制在 `<48 KiB`，`doc_review.py` 多分片缺陷另立独立工具修复单处理。

---

## 9. 证据索引

### 9.1 调查记录、状态账与设计文档
- 缺陷总账（A1–A11 / B1–B71 / C1–C3）：[defect-log.md](file:///F:/codist/dispatch/M10/defect-log.md)（重点 `#L33-L60`、`#L83-L106`）
- V3 执行状态账（`DRW-0065` 1–23 轮、PR #3/4/5、`DRW-0064/T01`、`DRW-0066` 止损）：[REMEDIATION-V3/status.md](file:///F:/codist/dispatch/M10/REMEDIATION-V3/status.md)（`#L18-L295`）
- 操作员授权与豁免原话（`19:36` 流程豁免、`early-handover` 草案）：[operator-authorizations.md](file:///F:/codist/dispatch/M10/operator-authorizations.md)（`#L475-L500`、`#L604-L629`）
- `DRW-0064/T01` r1–r21 复发根因调查：[investigation-t01-repair-recurrence.md](file:///F:/codist/dispatch/M10/investigation-t01-repair-recurrence.md)（`#L53-L185`、`#L213-L345`）
- `DRW-0066` 拆分方案（Plan B）与干跑/基线证据：[plan-b-design.md](file:///F:/codist/dispatch/DRW-0064/plan-b-design.md)、[dry-run.md](file:///F:/codist/dispatch/DRW-0066/dry-run.md)、[formal-review-history.json](file:///F:/codist/dispatch/DRW-0066/formal-review-history.json)、[T11-baseline-manifest.json](file:///F:/codist/dispatch/DRW-0066/T11-baseline-manifest.json)、[T11-baseline-equivalence.json](file:///F:/codist/dispatch/DRW-0066/T11-baseline-equivalence.json)、[T11-full-ledger/manifest.json](file:///F:/codist/dispatch/DRW-0066/T11-full-ledger/manifest.json)
- 需求、架构与图纸契约：[PRD-0001.md](file:///F:/codist/prd/PRD-0001.md)（`REQ-210/211`、`AC-78/92/212/236/237`）、[ARCH-0001.md](file:///F:/codist/arch/ARCH-0001.md)（`#L3871`、`#L3975`）、[DRW-0064.md](file:///F:/codist/drawings/DRW-0064.md)、[DRW-0065.md](file:///F:/codist/drawings/DRW-0065.md)、[DRW-0066.md](file:///F:/codist/drawings/DRW-0066.md)

### 9.2 评审报告与失败回执
- `DRW-0064/T01` 最终 r2 正式失败报告（6 条 P1 `F-01..F-06`）：[D-923b7e747efe4a8f9fcc3b029af0717d.json](file:///F:/codist/reviews/D-923b7e747efe4a8f9fcc3b029af0717d.json)
- `DRW-0065` 已注册通过报告（`main`）：[D-44fc6f054ab24ba8a82d3a4f7b5d6b3c.json](file:///F:/codist/reviews/D-44fc6f054ab24ba8a82d3a4f7b5d6b3c.json)、[D-50d9b5853ede4264bb8c66ea157a0671.json](file:///F:/codist/reviews/D-50d9b5853ede4264bb8c66ea157a0671.json)
- `DRW-0066` 最后一次失败评审摘要与 28 份外层回执 / 23 份内层 shard 答案：[drw0066-review-debug.json](file:///F:/codist/run/drw0066-review-debug.json)、`reviews/attempts/DRW-0066.rev1.*.001.fail.json`、`run/drw0066-review-debug-files/reviews/evidence/DRW-0066.rev1.*/answers/shard-001.*.json`

### 9.3 关键代码行与账本序号
- `DRW-0064/T01` 4 个真实代码漏点：[supervisor_wake.py#L236-L240](file:///F:/codist/src/codist/supervisor_wake.py#L236-L240)（`F-01`）、[drawing.py#L1208-L1209](file:///F:/codist/src/codist/drawing.py#L1208-L1209)（`F-02`）、[ledger_store.py#L91-L97](file:///F:/codist/src/codist/ledger_store.py#L91-L97) 与 [drawing.py#L1153-L1157](file:///F:/codist/src/codist/drawing.py#L1153-L1157)（`F-03`）、[dispatch.py#L720-L726](file:///F:/codist/src/codist/dispatch.py#L720-L726) 与 [activation.py#L52-L70](file:///F:/codist/src/codist/activation.py#L52-L70)（`F-06`）
- `B 组` 预写代码缺陷与越层特判：[supervisor_lineage.py#L191](file:///F:/codist/src/codist/supervisor_lineage.py#L191)（`NameError`）、[review_docs.py#L25](file:///F:/codist/src/codist/review_docs.py#L25) / `#L56` / `#L112` / `#L161` / `#L225` / `#L303`（裸 `datetime.now` 与物理 `verified_events`）、[ownership.py#L1103-L1150](file:///F:/codist/src/codist/ownership.py#L1103-L1150)（硬编码 `DRW-0066` 读 `Ledger`）、[review.py#L317-L437](file:///F:/codist/src/codist/review.py#L317-L437)（5 个未立项 CLI 子命令）、[test_drw0066_time_gates.py#L15-L84](file:///F:/codist/tests/test_drw0066_time_gates.py#L15-L84)（零时钟注入假测试）
- 生成器与评审外挂缺陷：[build-drw0064-rev4-candidate.py#L108](file:///F:/codist/run/tools/build-drw0064-rev4-candidate.py#L108)（`T11.writes` 含 `tests/test_*.py` 撞 `WRITES_FORBIDDEN`）、[run-drw0066-review-wide.py#L30-L39](file:///F:/codist/run/tools/run-drw0066-review-wide.py#L30-L39) 与 [doc_review.py#L21](file:///F:/codist/src/codist/doc_review.py#L21) / [doc_review.py#L372](file:///F:/codist/src/codist/doc_review.py#L372) / [review_checks.py#L1543](file:///F:/codist/src/codist/review_checks.py#L1543)（`prompt_sha256` 验签冲突）
- 账本关键序号（[current.jsonl](file:///F:/codist/ledger/current.jsonl)）：`seq 2063`（`DRW-0065` `drawing.closed`）、`seq 2065`（`origin/main` HEAD 账本终点）、`seq 2066–2077`（`DRW-0064/T01` r1/r2 派工与 `D-923b7e74` fail）、`seq 2078–2100`（23 条未提交 `DRW-0066` `operator.override` host-binding 污染）。
