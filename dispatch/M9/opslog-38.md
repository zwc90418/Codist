
## 38. ARCH rev34 钉版链：rev40 定稿 → 计划 rev30 → 债务 33（2026-11-25T05:30+08:00）

**触发**：§37 定了 PRD rev40，但 ARCH rev33 还钉着 rev39，`codist.milestones check` 报
`E_MS_PRD_MISMATCH /prd`；由此引出一整条"钉版链"，顺序不能乱。

### 38.1 评审收敛（四轮到 pass，中间换过一次编号）

| 轮 | 靶子 | 结论 | 关键发现 |
|---|---|---|---|
| r1 | rev39 | **fail P0=5 / P1=16 / P2=1** | 五条 P0 见 §37；根因是 AC 照抄源文档判据草稿 |
| r2 | rev40 | fail P0=2 / P1=4 / P2=1 | 中断结清借 `dispatch.ended` 不成立；`review.requested` 是进 `reviewing` 的必要事件 |
| r3 | rev41 | fail P0=0 / P1=1 / P2=1 | 修轮去重键用错（`run_id` 是 uuid4，须用 `dispatch_id`） |
| r4 | rev42 | **pass P0=P1=P2=0** | 定稿 |

**编号事故**：r4 的正文是 rev42（工作稿一路往上写），但 `revision` 必须 = 已注册最大 + 1 = 40，
`prd register` 报 `E_REVISION_NOT_MONOTONIC`（文件 rev42 / 注册表 rev39）。处置：**把定稿正文与记录重编号为 rev40**，
不回改已注册事件；`codist/review@2` 记录绑文件字节，所以改字节即失效——**重跑一轮 r5 评审新字节并重新绑定**
（`input.artifact.sha256 = 730dea6e12dc…` 与当前 `prd/PRD-0001.md` 逐字节相等）。rev39 的 fail 记录原样保留。

### 38.2 钉版链（每一步的门禁与实测）

1. `prd confirm --by operator --authorized-by "operator@2026-11-25:supervisor-handover#PRD40" --resign` → 基线重冻到 rev40；
2. `prd register` → **seq 422**，`prd_hash = 54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`；
3. **ARCH rev34（纯钉版）**：只动 `revision` / `title` / `prd` pin / `confirmation` 四处，架构内容与 rev33 **逐字节相同**
   （components、layers、层间边、29 条 ADR、51 点 technology、build_buy、current_state、gaps、migrations、target_state、
   150 个模块一行未改，零删除）→ `content_digest = 4e52872e…`，`arch register` **seq 423**，
   快照 `arch/ARCH-0001.rev34.md` sha256 `9b5246cf…`；
4. **impact 记录**：先试 `codist.impact record`（impact@1），`write_record` 抛 ValueError ——
   **rev39→rev40 改了 REQ/AC 正文，@1 禁止此类变更**，必须走 `codist.impact_cone record`（impact@2）。
   impact@2 要求逐条回答 `second_order`：12 个 `supervisor_*` 模块全部 `verdict=no_break`
   （它们在 ARCH 里都是 planned、文件未落盘，没有可破坏的实现；rev40 的方向是收紧），
   `scope_drift` / `silent_degrade` 各自写明"不适用 + 理由"。
   落盘 `arch/impacts/PRD-0001.rev40__ARCH-0001.rev34.json`，等级 **minor**，`impact check` 通过；
5. `milestones confirm docs/MILESTONES.draft.md` → **plan rev30，seq 424**，门禁走**通道①**（相对上一对：新 PRD + 新 ARCH
   均已注册且判定非 major），重写 `docs/plan.milestones.json`（12 个里程碑 / 181 条 REQ）；
6. `codist.plan --write` 重生成 `docs/PROGRESS.md`；`arch rebuild` 把 `arch/REGISTRY.json` 从 31 条补到 **32 条 revision**。

### 38.3 门禁实测（12 门逐条）

`prd check`（0 阻断，109 条 `E_PRD_CONTRACT_DEBT` + 51 条 `E_AC_UNREACHABLE` 全为 warning）、
`sources check` 0、`claims check` 0、`milestones check` 0、`impact check` 0、`impact_cone check` 0、
`closure check --milestone M8` 0、`plan --check` 0、`portability check --all` 0（清理 0 / 冻结 74）、
`review_debt check` 0（33 条、未清 7 条）、`ledger verify` 0、`doctor` 达标。

### 38.4 债务 33 条与一个必须记下的坑

`REVIEW-DEBT.json` 32 → **33**：新增 `ARCH-0001 rev34`（占位，due 2026-12-31）。未清 7 条：
`DRW-0023`、`DRW-0024`、`PRD-0001 rev38`、`ARCH-0001 rev32`、`PRD-0001 rev39`、`ARCH-0001 rev33`、`ARCH-0001 rev34`。

- **坑（已踩两次）**：`MILESTONES` 的 rev **不是已注册制品**（计划只登记 `PLAN` 版本），把计划占位写进债务表会被
  `E_REVIEW_DEBT_UNKNOWN` 判死。计划占位只能留在 `reviews/` 里，不进债务表——所以 rev28/29/30 三条占位**在表外**。
- **rev39 的债不清**：它只有 fail 记录。`status:"reviewed"` 在工具里是"写过一份消费该版本的记录"，fail 也满足字节绑定，
  但把它记成 reviewed 等于把"撤销版"算"已审"。按未清留账，M9 收口批分两档：撤销版给"已撤回"结论，现行版给 pass/fail。
- **`binding_report` 的 verified 从 1 变 2**：`prd rev39` 因 fail 记录也绑上了 rev39 快照字节，绑定模式是 verified，
  清不清看 `outstanding`——测试期望同步改成 `["superseded"]*12 + ["verified"]*2` 并写清原因。

### 38.5 测试期望合并批（一次改完，不逐条改）

`test_review_debt`：32 → 33，未清列表加 `("ARCH-0001", 34, "placeholder")`；
`test_review_debt_retro`：未清 id 列表加一条 `ARCH-0001`，绑定断言 `verified` 1 → 2（附原因）。
`test_arch_registry_complete` 靠 `arch rebuild` 转绿（31 → 32），不改断言。

### 38.6 自己踩的两个工具坑

1. **`py -c "...\`...\`..."` 会被 PowerShell 吃反引号**：`` `r `` / `` `t `` 变成 CR/TAB，把 §37 的两行**拆断**
   （`reviewing` → 空行 + `eviewing`，`repair` → 空行 + `epair`）。已用脚本按"上半行结尾 + 下半行开头"配对合并修复，
   并把"长文本一律走 `write` 工具落文件、再用 python 拼接/追加"这条纪律写进 §38。
2. **`d3_milestone_debt_rows.py` 是废脚本**：它就是上面第 38.4 条那个坑的产物（给 MILESTONES rev28/29 补债行），
   已确认会引入 `E_REVIEW_DEBT_UNKNOWN`，本次误跑一次后 `git checkout -- reviews/REVIEW-DEBT.json` 回滚，改用只加一条的
   `dispatch/M9/debt_add_arch34.py`。

### 38.7 下一步

12 门禁 + 全量套件绿 → 提交（PRD rev40 + ARCH rev34 + 计划 rev30 + 债务 33 + 测试期望批）→
把 `dispatch/M9/DRAW-M9A/DRW-0025.draft.md` 移回 `drawings/` 走 dry-run → 出图 → M9a 施工（T01–T06）→ DRW-0026（M9b）。
