# M8 第一轮确认件（接班督导 → 操作员）

时间：2026-11-23T01:3x+08:00。本轮只读：读了 `dispatch/M8/HANDOVER.md` 与 `reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md`（rev2，11 个 `##`），另跑了只读命令核对现场。未改任何文件（本文件除外）、未 `git add/commit/checkout`、未跑 `unittest discover`、未读 `ledger/current.jsonl` 全文（只用 grep 与 `ledger verify`）。

---

## 1. 现状三点

### 1.1 HEAD

**`762791d`**，不是交接书写的 `1ed8eea`。

```
$ git log --oneline -1
762791d M8 需求讨论 rev2（按 A1-A5 裁决修订）+ 交班书与首轮确认派工

$ git show --stat --oneline 762791d
 dispatch/M8/HANDOVER.md                            | 133 +++
 dispatch/M8/ROUND1-PROMPT.md                       |  31 +++
 .../codist/2026-11-23-m8-worker-review-channels.md | 168 +++
 3 files changed, 332 insertions(+)
```

`762791d` 的父提交正是 `1ed8eea`（`git rev-parse --short 1ed8eea` → `1ed8eea`），即：**HEAD 只多了一份文档提交，代码零差异**。交接书 `dispatch/M8/HANDOVER.md:28` 写的 `1ed8eea` 是它自己那一版的父提交——它没有把自己这次提交算进 HEAD。

### 1.2 M7B 在账本里的状态

**closed**，且这是账本的**最后一条事件**：

| 事实 | 证据 |
|---|---|
| `milestone.closed` seq=310，`evidence_digest=b736082c…`，M7B | `ledger/current.jsonl:310`（该行 `"seq":310`、`"type":"milestone.closed"`、`"milestone_id":"M7B"`、`"evidence_digest":"b736082c40da…"`） |
| HEAD 指向它 | `ledger/HEAD.json`：`"last_seq":310`、`"last_hash":"3861795a4d09…"`，与该行 `hash` 一致 |
| 投影一致 | `docs/closure/M7B.json`：`"status":"closed"`、`"ledger_seq":310`、`"evidence_digest":"b736082c40da789a…"` |
| 链完整 | `python -m codist.ledger verify --full` → exit 0 |

含义：**M8 在账本里还没有任何足迹**（last_seq 就是 M7B 收口那一行），所以 M8 的起点是干净的，但也意味着本轮的账本操作从 seq=311 开始，不存在"接着上次的半截状态"。

### 1.3 红门禁：**两道，不是一道**

交接书 §0/§2 说"唯一红的是 `codist.sources`"。我实测是**两道**，同一个根因（新文档既没有 `coverage.json` 判定、也没有 `claims.json` 判定）：

| 门禁 | 命令 | 退出码 | 实测输出 |
|---|---|---|---|
| 03 sources | `python -m codist.sources check` | **2** | `codist：11 个问题`，全是 `E_SRC_NO_DISPOSITION`（`#01`…`#11` 各一条"该章节没有判定"） |
| 04 claims | `python -m codist.claims check` | **2** | `E_CLAIM_UNDECIDED` 共 **96 条**：`#01#c01`…`#11#c25` |
| （合并形式） | `python -m codist.sources check --prd prd/PRD-0001.md` | **2** | `codist：107 个问题` = 11 章节 + 96 条款 |

其余 13 条命令我逐条跑过，全部 exit 0：
`prd`(0，120 条 warn)、`arch`(0，含 `W_ARCH_RATCHET_APPROVED`/`W_ARCH_BUDGET_UNCALIBRATED` 两条 warn)、`milestones`(0)、`impact`(0，`PRD-0001.rev36__ARCH-0001.rev28` minor)、`impact_cone`(0)、`doctor`(0)、`doctor --skills`(0，41 条 `{python} -m codist.*` 全部被支持)、`plan --check`(0)、`portability check --all`(0)、`ledger verify --full`(0)、`review_debt check`(0，26 条未清 0 条)。
未跑：`01-full-suite`（禁则）、`09-closure`（它的证据里含 `unittest discover`，会把 20 分钟套件再跑一遍）。

**为什么红**：`reqdiscuss/codist/coverage.json` 有 373 个锚点判定、`reqdiscuss/codist/claims.json` 有 1359 条条款判定，但**都没有这份新文档的任何键**。条款切分实测：`#01`14 / `#02`7 / `#03`8 / `#04`4 / `#05`5 / `#06`8 / `#07`4 / `#08`6 / `#09`4 / `#10`11 / `#11`25 = **96**（`bullet` 73 + `table_row` 17 + `table_header` 2 + `sentence` 4）。

---

## 2. A1–A5 各一句

| # | 一句话 | 核对到的仓内依据 |
|---|---|---|
| A1 | 已收口里程碑的老 REQ **一字不改**，兼容增量全部立新 REQ（草案 `REQ-158…168`）；只有 6 条老 REQ 原地修订并走 `kind:align` + `retires[]`。 | 9 条"不动"名单的里程碑归属实测：`REQ-47`→M1、`REQ-40`→M3、`REQ-134`/`REQ-19`→M6、`REQ-145`/`REQ-140`/`REQ-141`/`REQ-147`/`REQ-152`→M7（`docs/plan.milestones.json` 的 `requirement_milestone`）；原地修订的 6 条见 `reqdiscuss/...m8-worker-review-channels.md:143–146`。 |
| A2 | **AC-17 属 `REQ-11` 的督导会话交接，不得退役、不得改写**；要改的是 `AC-18/19`（三遍）与 `AC-20/21/24/25`（`review.jsonl`），且这四份当前挂在未出图的 M9，原地改写比删号干净。 | `prd/PRD-0001.md:240` 的 `REQ-11` 正文含 `supervisor.handover`，`:249–253` 的 `acceptance` 恰是 `AC-16/AC-17/AC-45`；`AC-17` 判定在 `:2118–2127`，criterion 是"督导会话交接只改 `session_id`，接班者能读到前任的判断记录"（`kind:manual`）。 |
| A3 | 评审题面走 `rubric.lenses`（`review@2` 的**可选题面段**），**不升 `@3`、不动 `coverage` 四面**，45 份既有 `@2` 报告零改动。 | `src/codist/review_schema.py:314` `OPTIONAL_REPORT_FIELDS = ("rubric",)`；`:316–324` `COVERAGE_LINES=("macro","micro")`、`COVERAGE_FIELDS=("anchors","req_refs","ac_refs","tasks")`；`:621–651` `_validate_rubric` 只校验**已知键**的形状，未知键（如 `lenses`）不拒 → 加 `rubric.lenses` 是纯 additive。全仓 grep `review@3` = 0 命中；`reviews/` 实测 119 份 JSON，其中 `codist/review@2` **45** 份。 |
| A4 | `code` 的 `delta` 不建注册表：同一任务本次派发内上一份已落盘报告即前序，`rev=k / mode=delta`（k≥2），`input.materials` 绑 `prior_report` 与 `delta_diff` 的 sha256。 | `review_schema.py:290` `MODES=("baseline","delta")`、`:48` `TYPES` 含 `code`；`review_schema.py:333/340` 现行"代码 `mode` 恒为 `baseline`"就是这条要改掉的断言。 |
| A5 | 唯一签名 `codist.review run --type code --artifact <code-bundle.json>`，`--task` 只是便捷定位。 | `src/codist/review.py:203–205` 实测只有 `--type`/`--artifact`/`--report`，**没有 `--task`**。 |

### 为什么 `AC-17` 不能退役（单独说清）

因为它根本不是三遍评审的验收项：它挂在 `REQ-11`（`prd/PRD-0001.md:240`），而 `REQ-11` 是"督导会话交接 + 判断落账"需求，本轮**不删只搬**（M8→M9）。`AC-17` 是该需求**唯一**的交接类验收（`AC-16` 是判断接口可离线替换、且它已 `E_AC_UNREACHABLE`；`AC-45` 是另一维度），退役它等于让 `REQ-11` 搬进 M9 后失去交接合同的可核性。三遍评审的验收是 `AC-18/19`（挂 `REQ-12`，`:256–266`、`:2130–2148`），要废的只有那两条。

### 为什么 `rubric.lenses` 不升 `@3`（单独说清）

`rubric` 已经在 `review_schema.py:314` 的**可选项面段**名单里，且 `_validate_rubric`（`:621–651`）是容器级校验——只对 `questions`/`delta`/`milestone`/`ac_verdicts`/`lines_disagreement` 判"是不是对象"、对 `omissions`/`drawing_advice` 判"是不是数组"、对 `fundamental` 判布尔，**闭集之外的新键直接放行**。所以 `rubric.lenses` 落在既有结构内，45 份 `@2` 报告逐字节不动。反过来，升 `@3` 会撞 R12（已发布 V1 schema 不原地改语义）：得升 V2、加 golden fixture、给 45 份报告全部做兼容登记，而能力一点没多——三透镜本来就只是题面，不需要新 schema 版本承载。`coverage` 四面（`:324`）同理：动它会同时废掉既有 45 份报告的 `coverage` 校验。

---

## 3. M8 ↔ M9 置换

现行计划（实测 `docs/plan.milestones.json`）：`M8` = `scope:"督导运行时…"`，REQ 只有 `{REQ-08, REQ-11}`；`M9` = `scope:"代码评审三遍…"`，REQ 只有 `{REQ-12, REQ-13, REQ-14, REQ-16, REQ-17}`。全表 157 条 REQ、最大 `REQ-157`（所以新号从 `REQ-158` 起是对的）。

| 里程碑 | 置换后 scope（我的理解） | 持有的 REQ |
|---|---|---|
| **M8** | Worker 标准工具化（新增 `src/codist/worker.py` / `codist.worker`）+ 架构与代码评审收口（本地零 Token 预筛、单次三透镜必答、`delta` 锁焦复审、`code-bundle.json` 报告契约、`max_self_review_rounds` 默认 3）+ 四层账本投影 + 统一配置 `~/.codist/agents.json` 与薄通道适配器（`agy`/`codex`/`dsh`/`custom-cli`/`fake`）+ 进度监听与完工通知占位 | `REQ-12/13/14/16/17`（原地改写后归此）+ `REQ-158…168` |
| **M9** | 督导常驻自动 tick 运行时（判断归 agent、落账归代码、预算/退避/裁决/repair/会话交接）+ 消费完工信箱唤醒下一棒 + `review-reuse.json` 退役 | `REQ-08`、`REQ-11`（原样迁移，`scope/from_state/to_state` 重写为"督导自动运行时"） |

- **`REQ-08/11` → M9**；**`REQ-12/13/14/16/17` → M8**。两边都要重写 `scope / from_state / to_state`，不能只删一侧（`m8-worker-review-channels.md:20–31`）。
- 置换后"**M9 不再持有任何评审 REQ**"这句我核过：是**真的**，M9 目前正好只有那 5 条，且 `REQ-15`（findings 分级）、`REQ-18`（P3/P2）都在 **M6**，不构成反例。
- 一个连带项：`docs/plan.milestones.json` 换完，`requirement_milestone` 需要全量重映射（`REQ-158…168` 也要登记进去），否则 `codist.milestones check` 会因"REQ 无里程碑"报错。

---

## 4. 第一步做什么

### 结论

**先把需求覆盖账本的**两**层一起补齐**：`coverage.json` 的 11 个锚点判定 **+** `claims.json` 的 96 条条款判定，`target` 直接钉到 rev37 计划号（`REQ-158…168` 与 6 条原地修订的老号）。不是只写 `coverage.json`。

### 为什么它必须最先做（三条链，都有行号）

1. **它是 PRD rev37 注册门的组成部分**：`src/codist/prd.py:491` 在注册时调 `gate_findings(Path(root), block)`；`src/codist/sources_model.py:430–448` 里，同一个函数先做章节双向核对（`:444–445`），**再**做条款层 `claims_check.gate(directory, requirements)`（`:447`）。而 `claims.json` 本仓**已采用**（存在，1359 条），所以条款层这次一定会跑，96 条未判定就是 96 个 `severity:block`。
2. **因此 rev37 注册会被它直接挡住**——不是警告，是 `check()` 里 `:63–67` 的 `E_CLAIM_UNDECIDED`（`_f` 固定 `"severity":"block"`）。而 M8 后续每一步（里程碑置换、出图、派工）都要引用新 REQ 号，rev37 是它们唯一的上游。
3. **只能"先写账本、再注册"，不能反过来**：`claims check` 的 `prd`/`to_prd` 判定必须是**真实存在的 REQ**（`src/codist/claims_check.py:111–123`、`:290–292`；`claims.py:98` 默认读 `prd/PRD-0001.md`）。rev37 没注册前，裸 `claims check` 里 `REQ-158…` 一定是 `E_CLAIM_TARGET_UNKNOWN`。所以正确顺序是：**按计划号写账本 → 一次注册 rev37（注册门用候选块 `requirements` 校验，`sources_model.py:438`）→ 两道门同时转绿**。这也说明交接书 §6 的 step 1 与 step 2 其实**不可分**，是同一批。

### 我打算跑哪条命令验它变绿

```powershell
$env:PYTHONPATH='src'; python -m codist.sources check
# 期望：codist：全部章节都有判定      exit 0
python -m codist.claims check
# 期望：无输出                        exit 0
python -m codist.sources check --prd prd/PRD-0001.md
# 期望：无输出                        exit 0（现状是 “codist：107 个问题”，exit 2）
```

说明一句：**只写 `coverage.json` 的话，第一条会变绿**（`sources check` 裸跑只查章节，`sources_model.py:201` 注释即"只查每一节都有判定这一半"），但第二条和 rev37 注册照样红。这就是交接书 §6 step 1"目标 sources check exit 0"容易造成的错觉，也是我把它排成"两层一起补"的原因。

### 还有一个顺序细节要请你定

96 条条款里有大量是 #01/#11 这种"决策类"内容（置换表、退役口径、编号草案），它们的 `verdict` 用 `prd` 还是 `to_prd`，会直接决定 rev37 的 `source_refs` 长什么样。我倾向：**能力类判 `prd` 并指向对应新 REQ**；**决策/来源说明类判 `out_of_scope` 并写理由**（同 `2026-10-21-decisions#01` 的既有写法：`{"verdict":"out_of_scope","reason":"…"}`）。等你确认口径我再落盘。

---

## 5. 交接书里的矛盾 / 缺口 / 风险（共 6 条，按严重度）

### 5.1〔硬矛盾〕HEAD 写错，而且是交接书自己的提交

`HANDOVER.md:28` 写 `HEAD = 1ed8eea`。实测 HEAD = `762791d`，且 `762791d` 就是提交这本交接书 + 需求文档 + 本轮派工单的那次（`git show --stat 762791d` 三文件 332 行）。结论：**交接书没有把自己算进现状**。不影响施工，但会让下一位接班者一上手就怀疑"我是不是弄脏了工作区"。

### 5.2〔硬矛盾〕"唯一红的是 `codist.sources`"不成立

`HANDOVER.md:9` 与 `:31`。实测 **`codist.claims check` 也 exit 2**，96 条 `E_CLAIM_UNDECIDED`（见 §1.3）。第 04 门在 M7B 的证据是 `dispatch/M7B/T6C/gates/04-claims.out`（1 字节空文件，当时确实是绿的），说明它是**12 门里的一员**，只是交接时没人重跑它。我判断成因：§2 的"12 门"是从 `dispatch/M7B/T6C/gates/` 的旧证据目录**推**出来的，不是现场重跑的。

顺带：`HANDOVER.md:31` 的"复核方式：见 §3"，但 **§3 里没有任何 12 门清单**（`HANDOVER.md:39–50` 只讲 M7B 的 T0–T6 与三个坑）。这份清单目前只存在于证据文件名里：`01-full-suite / 02-prd / 03-sources / 04-claims / 05-arch / 06-milestones / 07a-impact / 07b-impact-cone / 08a-doctor / 08b-doctor-skills / 09-closure / 10-plan / 11a-portability / 11b-ledger / 12-review-debt`（12 个编号、15 条命令）。建议把这张表补进交接书，否则"12 门全 0"每次都要靠猜。

### 5.3〔缺口〕§6 step 1 的配方不足以让 rev37 注册通过

`HANDOVER.md:90` 说"给文档写 `coverage.json` 判定……目标：`sources check` exit 0"。按 §4 的三条链，这只覆盖第 3 门；第 4 门与**注册门**都还红。若照此执行，会得到"step 1 声称完成 → step 2 一注册就被 96 条 `E_CLAIM_UNDECIDED` 打回"的假完成。建议把 step 1 改写成"写 coverage + claims 两层判定（按计划号），并与 step 2 的 rev37 注册同批交付"。

### 5.4〔矛盾，在需求文档本身〕"三处/三组"与"4 项"对不上；"9–10 条"与 11 行对不上

- `m8-worker-review-channels.md:140` 写"**只有三处**真冲突原地修订"，`:142` 写"原地修订（**仅此三组**）"，但紧接着 `:143 / :144 / :145 / :146` 数是 **4 项**（`REQ-06`；`REQ-12`；`REQ-14`+`REQ-17`；`REQ-142`+`REQ-143`，共 6 条 REQ）。若按"三组"编 `retires[]`，会漏掉一组；若按"四组"，`§11` 的总原则句要改。
- 同一节 `:29` 写"本轮新增 `REQ-158` 起（**约 9–10 条**）"，而 `:154–164` 的表是 **11 行**（`REQ-158`…`REQ-168`），行号与 `docs/plan.milestones.json` 的最大号 `REQ-157` 也对得上"从 158 起 11 条"。

这两处都是**rev37 编排时会被当成权威的字面**，落 PRD 前必须先定死是哪一版。

### 5.5〔风险〕`AC-20/21/24/25` 不只是"文本口径矛盾"，它们的验证器本身就是悬空的

文档 `:64` 说这四份与 `REQ-127/130/131` 冲突、`:145` 说原地改写即可。但仓内实测：

- `AC-21` 的 verify 是 `{python} -m codist.review render reviews/RV-0007 --check`（`prd/PRD-0001.md:2164`），而 `codist.review` 的子命令只有 `run/check/status/request/tick/argue/waive`（`src/codist/review.py:191`、`:199–228`）——**没有 `render`**。
- `AC-24` 的 verify 是 `{python} -m unittest tests.test_review_codes_have_fix`（`:2191`），`Test-Path tests/test_review_codes_have_fix.py` → **False**；`codist.prd check` 已对它报 `warn E_AC_UNREACHABLE`（同类还有 `AC-13` 的 `src/codist/supervisor.py`、`AC-16` 的 `tests.test_supervisor_judge`）。

所以"原地改写这四份 AC"时要**连 `verify` 一起换成能跑的目标**，否则改完口径仍是三条悬空 warn 债。这不是文档的错，但交接书没有提到这笔连带成本。

### 5.6〔风险，需你先拍板〕锚点 `#08` 内部还留着一个"待拍板"

`m8-worker-review-channels.md:112`：「待拍板（不阻塞本轮修订）：L3/L4 的消费者是 M9……可考虑 L1/L2 留 M8、L3/L4 随 tick 进 M9」。问题是**锚点是判定的最小单位**：`#08` 只能整体判一个 verdict，而 `AGENTS.md`/`REQ-60` 明令不许把 `prd`/`to_prd` 降级回未决。也就是说，一旦我现在按"L1–L4 全进 M8"给 `#08` 判 `prd`，你日后想把 L3/L4 挪去 M9，就只能走 amend/新锚点，不能回退。

建议：**在判 `#08` 之前把这条拍掉**（我的倾向是 L1/L2 留 M8、L3/L4 进 M9，理由和文档自己写的一样——M8 建完 L3/L4 没有消费者，而 `ledger view --tier` 的 CLI 面可以一次建好、只把消费时机留给 M9）。若你决定维持全在 M8，我就按 `prd` 判，不再回头。

### 我没能核实、因而没有当成事实的

- `HANDOVER.md:9/30` 的"全量 3455 tests / OK / 1202.5s"：本轮禁跑 `unittest discover`，我只核到 `dispatch/M7B/T6C/gates/01-full-suite.out` 存在，**没有重跑**，故不作为我的结论引用。
- `HANDOVER.md:47` 说两条 P1 被驳回并附 `adjudication.md`：我未逐条读 M7B 裁决卷宗，本件不评价其正确性。

---

## 本轮的停止点

已按禁则停手：只新增了本文件；没有写 `coverage.json`/`claims.json`、没有碰 PRD/图纸/账本、没有提交、没有派工。

请你回三件事，我再动第二步：
1. §4 末尾的 verdict 口径（能力类 `prd`、决策类 `out_of_scope`）是否照此？
2. §5.6 的 `#08` 待拍板（L3/L4 归属）拍哪边？
3. §5.4 的"三组还是四组原地修订 / 新 REQ 是 10 条还是 11 条"，以哪一版为准（我倾向以表为准：4 组、11 条 `REQ-158…168`，并回改 `:29`/`:140`/`:142` 三处措辞）。
