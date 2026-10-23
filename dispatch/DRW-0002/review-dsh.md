**结论：不能派。** 它钉的 PRD rev9 与自身有两处硬冲突：AC-35/REQ-25 的 48 码被改成 51，REQ-27 的 15 模块被做成 18；且 T07 把 REQ-58 的 `E_ENTRY_OWNER_CROSS` 塞进 M1，按此规则本图 EP-01 的调用链会被判红；一旦派下去，必然验收不过。

## findings

| # | severity | 位置 | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p1 | `drawings/DRW-0002.md:181-182,278,193,364` | T07 用 REQ-58 的 `E_ENTRY_OWNER_CROSS` 替换了 AC-59 的 `E_STEP_USES_LATER_ENTRYPOINT`；EP-01 的链 `drawing#main→…→ownership#owner_of` 穿过 T02/T03/T04/T05/T07 的符号，T07 的 C-03（本图 `drawing check`）按此规则必红 | T07 D-01/W-07、EP-01 链；PRD `:793`（REQ-58）、`:1605`（AC-74）、`:1461`（AC-59）；本图 `:364` 又写“不实现 REQ-58” | 按 AC-59 实现步骤入口检查；REQ-58 留 M2；若保留跨属主检查，必须给 EP-01 双属主声明并改 C-03，否则删掉该规则 |
| 2 | p1 | `drawings/DRW-0002.md:1073,325,355`；`prd/PRD-0001.md:1184,394` | 新增 `E_DECL_UNKNOWN`/`E_DECL_NOT_REGISTERED`/`E_SCHEMA_UNSUPPORTED` 使码表 48→51；AC-35 与 REQ-25 明写 48；把 AC-35 收据改成“每码有 fix”是改 AC 语义；`:355` 自认 REQ-52 规模检查“会红一次，那是预期” | `DRAWING_CODES` 实测 48；PRD AC-35/REQ-25 | 不新增码（复用现有码），或先由 operator 升 PRD rev10 再注册；不得在图纸里改 AC |
| 3 | p1 | `drawings/DRW-0002.md:59,330,356`；`prd/PRD-0001.md:417` | 18 模块 > REQ-27 的 15；“6 新增/12 既有”是错的——`ownership.py`、`prd_revision.py` 也是新增，实际 8 新增/10 既有；`scope_drift.py` 已 465 行 > 本图 `:612` 的 400 行上限，T02 还要加 | `src/codist` 文件清单与行数；PRD REQ-27 | 合到 ≤15 模块；先拆 `scope_drift.py` 或按 R1 登记带 owner/到期日的例外；修正新增清单 |
| 4 | p1 | `drawings/DRW-0002.md:337,338,326`；T01 D-02 `:1061` | `@1` 兼容自相矛盾：一边说 `@1` 只读兼容、`@2` 才强制闭集，一边说 rev23 的 `forced` 判 `E_DECL_UNKNOWN`；两者不能同时成立。0002 在 `@2` 还不存在时以 `@1` 注册，`owners/decisions/checklist` 从未被新校验器验过；C-04 只跑 `--stage list` | `src/` 中 `E_DECL_*`/`E_OWNER_*`/`E_DECISION_*`/`E_CHECKLIST_*` grep 为 0；`:76`；DEC-03 | 定一条规则：要么全局强制闭集并承认 rev23 必须 rev24；要么版本门控并承认本图新键未验；T01 合入后以 rev3 `@2` 重登记，C-04 改 full check |
| 5 | p1 | `drawings/DRW-0002.md:324`；`drawings/DRW-0001.md:1193,1777,1936,2114`；`drawings/DRW-0002.md:620,704,718` | 跨图属主重叠加少报：实际 4 个符号（`drawing#main`、`scope_drift#check`、`prd#main`、`ledger#main`）、6 个模块文件、4 条入口命令重叠；DEC-01 只列 3 个，把 `dsh_bridge` 算进去（0002 只多 `credential_state`，无符号重叠），漏了 `prd#main`/`ledger#main` | 逐项对比两图机器块；0001 EP-05/07/08、0002 EP-07/08/01 | 按符号/模块/入口三张表全量对账；rev24 必须说明 EP-07/EP-08、W-20/W-21 改归谁；否则两图至少 4 条入口违反“每入口一个创建者” |
| 6 | p1 | `drawings/DRW-0002.md:359,3119-3123`；`dispatch/DRW-0002/` | REQ-44 要求干跑记录在 `confirmation.at` 之前；0002 在 10:46:18 注册时 `dispatch/DRW-0002/dry-run.md` 不存在；T07 之后才交付，DEC-08 又规定已注册版本不重判时间戳，等于永不判本图 | `Test-Path` = False；REGISTRY rev2 = 10:46:18；`:182` T07 D-02 | 先写 dry-run 再以 rev3 重签（真实 `confirmation.at`）；或撤回本次注册，标为 provisional；不能靠 DEC-08 自免 |
| 7 | p1 | `drawings/DRW-0001.md:187-198`；`prd/PRD-0001.md:851,1587` | M1 的 41 条 AC 只被图认领 40 条：REQ-01 的 AC-02 既不在 0001 的 `scope.ac_refs`，也不在任何任务的 `traces.ac_refs`；REQ-56 的 L0 直接红 | 两图 scope/traces 并集比对；M1 REQ→AC 求和 41 | rev24 把 AC-02 加进 0001 的 scope 与 T01/T03 的 traces（REQ-01 在 M1，不能 deferred）；否则 M1 永不绿 |
| 8 | p1 | `drawings/DRW-0002.md:1132,1195`（T01，T02–T09 同型） | 10 条 `intent: red` 的 C-01 带 `expect_exit: 1` 且进入 `done_when.evidence`；代码实现后同一命令退 0，AC-72 的 L1 要求“逐条复跑、退出码等于 expect_exit”，这 9 个任务必红 | 全图 64 个 C，10 个 red；PRD `:1587` | red 步骤移出 `done_when`，另存一份“先红”回执（不在 L1 复跑范围）；L1 只复跑可重放的 green/负例命令 |
| 9 | p1 | `drawings/DRW-0002.md:198,144,329,1793,364`；`prd/PRD-0001.md:1127,1524,1587` | 三条 L1 门禁没有交付：① REQ-20/AC-29 被 T05 认领，但 `codist.milestones propose --prd prd/PRD-0001.md` 实跑 exit 2（argparse 不认 `--prd`），T05 又不碰 `milestones.py`；② AC-65 的干净环境复跑没有 C，当前 `codist.plan --check` exit 2（PROGRESS 过期）；③ M1 有 12 条 manual AC（0002 占 9），仓库里没有任何 `manual.jsonl` | 三条命令实测；`dispatch/M1-CLOSE/` 只有 3 个 md；`:360` 仍写“0/61” | 修 `milestones propose --prd` 或改 AC/任务；T10 加不设 PYTHONPATH 的 `plan --check` 并先 `plan --write`；新增 `dispatch/M1/manual.jsonl` 并逐条落人工判定 |
| 10 | p1 | `drawings/DRW-0002.md:364`；`docs/plan.milestones.json:4-17`；`reqdiscuss/codist/2026-10-23-closure.md:85`；`prd/PRD-0001.md:766` | M1 的 L2 没有交付：`milestone.closed` 是 REQ-56（M2），当前 31 类闭集与账本 44 条事件里都没有它；本图明确“不实现 REQ-56”；DRW-0003 是 M2 首图，却被 `after: [M1]` 与 T05 的 `E_MILESTONE_NOT_READY` 挡在 M1 收口之前——形成 M1 等 M2、M2 等 M1 的死锁 | PRD `:766`；plan.milestones M2 after M1；closure #11；issue-inventory #11 | 先做一个显式的收口 bootstrap 决定（例如 DRW-0003 以 `after: [M1]` 豁免注册，或把 `milestone.closed` 写入器拆成 M1 的 baseline），否则 M1 无法收口；`milestone.closed` 仍是硬依赖 |
| 11 | p2 | `drawings/DRW-0002.md:328`；`.tmp-secret.txt` | 跟踪结论正确（`.gitignore:10` 覆盖、`git ls-files`/`git log --all` 为空、43 B 未跟踪），但删文件不是轮换；文件此刻仍在工作树；DEC-05 只“建议”operator 轮换 | `git check-ignore` 命中；文件 43 B；`Test-Path` True | 把“operator 确认已轮换”写成 M1 收口的阻塞条件并留痕；T06 的删文件+整仓扫描+历史断言保留，但不得当成凭据已失效 |
| 12 | p2 | `drawings/DRW-0002.md:301,341,1479-1515,1336,2000,2185,2534`；`src/codist/scope_drift.py` | 声明机制仍不可用：`modified` 的唯一示例目标是 `confirmation.at`，但 `drawings/**` 在 `forbidden` 里，合法目标为空；OWNERS 只 7 条 vs 33 个测试文件与多数 fixtures；T02/T05/T06/T08 新建 fixtures 没有 `writes/created/OWNERS`；`scope_drift.py` 465 行超 400 | `:3114` forbidden；`src` 清单；`Test-Path` 显示 5 个夹具目录不存在 | 给 `modified` 一个非禁区目标或改机制；补全 OWNERS/夹具的属主与 writes；先拆 `scope_drift` 或登记例外 |
| 13 | p3 | `drawings/DRW-0002.md:1560,1566,1580,1617,320,235,181,199,2922,59,330,360,3121` | 事实性残留：T03 四处写“八条”但机器块 9 条 DEC；T10 正文仍写 AC-75（REQ-59/M2 已移出）；T07 正文写 REQ-45/AC-61 但 traces 只有 43/44、59/60；T08 写“8 条 AC”（REQ-61 只 4 条）；T10 断言“只有一条 drawing.validated rev1”而账本已 rev1+rev2；“6 新增/12 既有”“0/61”与事实相反；`confirmation.at` 10:46:09.328 与 md mtime 10:46:14.5 不符 | 机器块计数、ledger seq 43/44、`src` 清单、PROGRESS | 逐条改成事实值；receipt 表用 task+C 限定；若要写“真实写盘时刻”需按真实签名时间重签 |

## 四问直答

**1. 合同自洽。** `drawing check` 的 pass 是旧校验器给的：`src/` 里还没有任何 `E_DECL_*`/`E_OWNER_*`/`E_DECISION_*`/`E_CHECKLIST_*`，所以它证明不了新合同。wiring 22 条、8 个入口、18 个模块在形式上闭合；问题在 C 的可复跑性（10 条 red）、`@1` 自举、9 条 DEC 只写 8 条、`modified` 无合法目标、以及 EMPTY 的 `dispatch/DRW-0002/dry-run.md`。

**2. 覆盖。** M1 的 32 条 REQ 在 scope 上全覆盖（0001 9 + 0002 23）；0002 的 `scope.req_refs` 与 `tasks[].traces.req_refs` 并集都是 23，`scope.ac_refs` 与 traces 并集都是 30；没有把 M2 的 REQ 混进 scope（REQ-59/AC-75 已移出，DEC-09 只作记录）。但 L0 的 AC 面少 AC-02；REQ-20/AC-29 与 AC-65 只是“名义认领”，没有交付；T07/T10 正文各漏一条 M2 残留。

**3. 001 能否 close。** 不能，具体项如下。
- rev23 的 5 条 p1 里，0002 只提供 `forced`/`created`/`modified` 的机制；①自判（reviewer-1 p1-3 / reviewer-2 P1-1）、C-17/C-18 拆分与 `cf6bf27`/`b097631`、`b786728` 注册后提交，仍是 rev24 的活，0002 没有设计。
- 0001 scope 还有 REQ-06（M3），缺 AC-02；rev24 若保留 REQ-06，图无法按 M1 收口。
- rev24 必须 `@2` 注册、补 `OWNERS`、把 dry-run 写在 `confirmation.at` 之前、用真实签名时刻、去掉 `forced`、`forbidden` 补 `ledger/**` 与 `reqdiscuss/**`。
- rev24 的 6 条 red C 与 AC-05/AC-07 两条 manual AC 同样过不了 L1。
- rev24 的 `drawing#main`/`prd#main`/`scope_drift#check` 交给 0002 后，0001 的 EP-07/EP-08、W-20/W-21 与 `created_by` 怎么改，DEC-01 没写；按现文无法同时满足“每入口一个创建者”。
- M1 的 `milestone.closed` 仍是 M2 的 DRW-0003，且 M2 `after: M1` + T05 的 `E_MILESTONE_NOT_READY` 形成循环；`milestone.closed` 是硬依赖，不是可选项。
- `plan --check`（AC-65）在 0002 注册后已红（PROGRESS 仍是 0001 rev23 口径），rev24 之后还会变，收口前必须重生成。

**4. 设计风险（可接受/必须改）。**
- 跨图符号重叠：**必须改**。实际 4 符号/6 模块/4 入口，DEC-01 只列 3 且含 `dsh_bridge`；模块与入口无法靠“删符号”解决。
- `@1` 自举：**必须改**，不是可接受的常态。可以保留为“唯一一次”，但必须同时有：机器可读的例外标记、`@2` 落地后 rev3 重登记、以及不把 rev23 的 `forced` 兼容性说成 `@1` 可读。
- 码表 48→51：**必须改**。AC-35/REQ-25 是 PRD 原文，图纸无权改；要么不新增码，要么先升 PRD rev10。
- 18 模块：**必须改**。REQ-27 的 15 是上限，存量“不得再增”；8 个新增不是 6 个。
- `.tmp-secret.txt`：**跟踪结论可接受，处置必须改**。删文件+扫描+历史断言可以留，但“轮换建议”要升级为 operator 的阻塞条件。
- AC-65 干净环境：**必须改**。DEC-06 把它推给 T10，但 T10 没有这条命令；当前 `plan --check` 已退 2。
- `confirmation.at`：**可接受（有保留）**。10:46:09.328 < 注册 10:46:18，方向对了；但 md mtime 10:46:14.5，仍不是“真实写盘时刻”，且无 dry-run 前置。
- `modified` 目标：**必须改**。`confirmation.at` 在 `drawings/**`，而 `drawings/**` 是 `forbidden`；机制没有合法落点。

## 如果只能改三处

1. **消掉两处 PRD 硬冲突**：`T01 D-04` 不新增 3 个码（复用现有码）；模块合到 ≤15（`ownership` 并入 `scope_drift`、`declaration` 并入 `drawing_schema`、`decision` 并入 `checklist`、`portability` 并入 `doctor` 或等价）；`scope_drift.py` 先拆到 400 行内。这样 AC-35/REQ-25/REQ-27 才不是“预期红”。

2. **重写 T07 与跨图属主**：T07 按 AC-59 实现 `E_STEP_USES_LATER_ENTRYPOINT`，把 `E_ENTRY_OWNER_CROSS`/REQ-58 留给 M2；同时把 DEC-01 扩成“符号/模块/入口”三张全量表，写明 rev24 对 EP-07/EP-08、W-20/W-21、`prd#main`/`ledger#main` 的归属。这样 EP-01 不会自判红，rev24 才有可执行的对账。

3. **把注册与证据改成可复跑**：T01 合入后以 rev3 `@2` 重登记；`dispatch/DRW-0002/dry-run.md` 必须在 `confirmation.at` 之前；red C-01 移出 `done_when`；补 `dispatch/M1/manual.jsonl`、AC-65 的干净环境步骤、AC-29 的 `milestones propose --prd` 修复；把 T10 的“只有一条 rev1”改成 rev2 口径。这样 M1 的 L0/L1 才有事实基础。
