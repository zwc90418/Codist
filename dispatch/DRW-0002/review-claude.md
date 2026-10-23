# DRW-0002 rev2 独立评审（claude，2026-10-23 19:21）

> 通道：claude 2.1.296，`-p --allowedTools "Read,Grep,Glob"`；启动 18:44，返回 19:21（约 37 分钟，超过 30 分钟上限，但仍返回了完整结论）。
> 原文照录（仅去掉计费 banner）。

**结论：不能派。** 有四处结构性问题，不是派下去施工能自己修掉的：T01 的收据要过就得改 forbidden 里的 `reqdiscuss/**`；T02–T07 新增的错误码没有合法的落点；和 0001 有 6 个模块重叠，属主冲突；T05 的里程碑门和 `milestone.closed` 互相等，成了死锁。

## 判四件事

**1. 合同自洽：形式上成立，实质上有缺口。**
- 已核对：10 个任务共 64 条 C，每条 C 恰好一条命令加一个 `expect_exit`；scope 里的 30 条 AC 全都被任务的 traces 认领；18 个模块都有 wiring，也都有唯一的任务属主；8 个入口的 `created_by` 都在本图内。
- 在干净副本里复跑：`drawing check` 的 list 和 full 都退 0；重复校验后账本还是 44 行，没有多写事件。
- 局限：`declarations` 合不合法，现在的校验器判不了。它只认 `@1`，不检查闭集。这一项眼下没有机器证据。

**2. 覆盖：成立，只缺一条 AC。**
- M1 的 32 条 REQ 都有图认领：0001 认 9 条，另带一条 M3 的 REQ-06；0002 认 23 条。
- 0002 的 scope 和任务 traces 的并集完全相等，里面没有 M2 的 REQ。
- 只缺 AC-02（manual，属 REQ-01）：两张图的任务都没有在 traces 里引用它。

**3. 001 仍然无法 close 的项**（假定 0002 完工、0001 rev24 已修完那 5 条 p1）：
- a) L0：AC-02 没有任务认领。
- b) L1：每个任务的 evidence 都含 `intent=red` 的 C-01（期望退 1），实现后它退 0，复跑会永远红（0001 有 6 个任务、0002 有 9 个是这种形态）。
- c) L1：AC-29 的验收命令 `milestones propose --prd …` 现在退 2（不认 `--prd`），而 0002 写了 `milestones.py` 一律不碰，没有任务负责修。
- d) L1：12 条 manual AC（02/05/07/33/34/37/54/57–61）没有人工判定记录，也没有落记录的机制。
- e) L1：AC-65 要求在干净环境里跑通，没有证据；DEC-06 换成 `package_installed` 谓词，等于换了判据；`pip show codist` 查不到，不设 `PYTHONPATH` 时 `import codist` 失败。
- f) L1：在干净副本里（只有被跟踪的文件 + 账本）跑全量 discover，**12 条失败**；HEAD 版本的 `docs/PROGRESS.md` 已过期，`plan --check` 退 2。失败集中在 `test_contract_author` ×8、`test_declaration_tightening`、`test_gitignore_lock_rule` ×2、`test_cli_exit`。
- g) L1：`ledger rotate --force`（AC-06/66）与 `ledger recover`（AC-64）是写操作，在真实仓库上当场复跑会改账本，需要先规定在沙箱根下跑。
- h) AC-35 的原文写“48 个码”，0002 改成 51 个、以后约 65 个，需要 PRD rev10（operator 确认）。
- i) 死锁：T05 的门要求前置里程碑先有 `milestone.closed` 才能开工；M2 的 after 是 M1；而写 `milestone.closed` 的工具 REQ-56 在 DRW-0003（M2 的图）。T05 一落地，DRW-0003 就永远注册不了。

所以 `milestone.closed` 仍是硬依赖，而且在 0002 设计下成了环。

**4. 设计风险判定**

| 项 | 判定 | 处置 |
|---|---|---|
| 跨图符号重叠 | **必须改** | 实际重叠 4 个符号：`drawing#main`、`scope_drift#check`、`ledger#main`、`prd#main`；按模块算重叠 6 个。DEC-01 只列 3 个。0001 的任务按事件流水全部未开工，两图会同时改同一批模块。rev24 必须先注册，再派 0002 |
| `@1` 自举 | **必须改** | 只有 `@2` 才强制闭集，所以 T03/T04/T07 的 C-03 对本图（`@1`）是空检；T01 X-02 写“只追加一条事件”，但 rev1/rev2 早已注册，这条满足不了；OWNERS 表也不会被写出。要求收口前以 `@2` 重新注册 rev3 |
| 码表 48→约 65 | 可接受，但有条件 | 码表文档改放 `docs/`，计数从闭集派生，不写字面量；全部新码由 T01 一次预登记 |
| 18 个模块 > 15 | **必须改** | 新增的 6 个模块不是存量，按 R1 属于“新增即阻断”；DEC-07 也没有到期日。T05/T06/T08/T09 只依赖 T01，拆成两张图每张都在 15 以内，成本低 |
| `.tmp-secret.txt` | **必须改** | 已确认它被 `.gitignore:10` 忽略、从未被跟踪；所有提交与被跟踪文件里都搜不到它的值。删一个未跟踪的凭据文件不可逆，scope_drift 也看不到这个动作。应改成 operator 动作 + DEC 留痕；`portability` 只扫被跟踪的文件集 |
| AC-65 干净环境复跑 | **必须改** | 要么加真正的复跑证据（临时 venv，`pip install -e . --no-build-isolation`，不设 PYTHONPATH 跑 `plan --check`），要么按 AC-72 写 deferred（owner、到期条件、去向） |

## findings

| # | sev | 位置 | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p1 | DRW-0002.md:1073、:310、:3112；tests/test_drawing_codes_have_fix.py:11,28 | 码测试要求每个码都写进 `reqdiscuss/codist/DRAWING.draft.md`，而 `reqdiscuss/**` 在 forbidden 里，T01 的 C-05 过不了；新码要进 `drawing_codes`，这个模块归 T01，T02/T03/T04/T07 没有合法写入路径 | 硬规矩 1、AC-35 | T01 预登记全部新码；码表文档移到 `docs/`；计数从闭集派生 |
| 2 | p1 | DRW-0002.md:36、:324 | 和 0001 rev23 重叠 4 个符号、6 个模块，DEC-01 只列了 3 个 | 本图“一模块一任务”、AC-78 | 补全 DEC-01；0001 rev24 先注册让出这些模块，再派 0002 |
| 3 | p1 | DRW-0002.md:144、:346、:805 | 里程碑门依赖的 `milestone.closed` 由 M2 的图交付，形成死锁；该事件类型还不在闭集里 | REQ-46、REQ-56 | REQ-56 落地前不判 `E_MILESTONE_NOT_READY`（DEC 带到期条件），或把 close check 移进 M1 |
| 4 | p1 | 每个任务的 `done_when.evidence`（如 :1194） | evidence 含期望退 1 的红步，且和 C-02 是同一条命令 | AC-72 的 L1 | evidence 排除 `intent=red`；红步只作施工记录 |
| 5 | p1 | DRW-0002.md:173、:348 | `portability check --all` 必红：被跟踪文件里有 **32 处盘符路径**（AGENTS.md:10、docs/HANDOFF*.md、DSH-BRIDGE.md 等），T06 没有声明这些文件的属主或改动 | AC-09 | 给这些 docs 登记 OWNERS 并由 T06 声明修改；或先用 baseline 任务冻结存量再 ratchet |
| 6 | p1 | DRW-0002.md:266、:329、:139 | AC-65 被认领，但没有任何一条 C 在不设 `PYTHONPATH` 的环境里跑 | AC-65 | 见第 4 节 |
| 7 | p2 | DRW-0002.md:337、:1093、:1710 | `@1` 下新门是空检；X-02 满足不了；OWNERS 表不会产出 | AC-77、DEC-03 | T10 加一步：用 `@2` 注册 rev3，作为收口条件 |
| 8 | p2 | DRW-0002.md:182、:331、:359 | 本图签署前没有干跑记录；T07 在签署之后自己写 dry-run.md，等于事后补前提 | REQ-44 | 先由无上下文的 worker 干跑，再注册 rev3；T07 的 writes 去掉 dry-run.md |
| 9 | p2 | src/codist/scope_drift.py（539 行）、drawing_schema.py（400 行） | T02/T01 还要往这两个已超限或到线的文件里加东西 | REQ-27 高水位 | 版本表放进 `declaration.py`；T02 先拆 scope_drift，不做净增 |
| 10 | p2 | DRW-0002.md:59、:330 | 18 个模块里有 6 个是新增，却记成越线存量 | R1、REQ-27 | 拆成两张图 |
| 11 | p2 | DRW-0002.md:923/937/951/965/979 | wiring 负例用到的 `dsh/missing.yaml`、`portability/leaky`、`sources/baseline-missing.json`、`ledger-payload/oversize` 没有任何任务交付；22 条 wiring 里 14 条负例只是“单测退 0” | wiring 闭合、R15 | 把夹具列进 T06/T08/T09 的 deliverables；负例改成真正的反向调用 |
| 12 | p2 | DRW-0002.md:175、:328、:2211 | T06 由 worker 删一个未跟踪的凭据文件，不可逆，scope_drift 也不可见 | 安全边界 | 改为 operator 动作 + DEC 留痕；扫描只扫被跟踪文件集 |
| 13 | p2 | docs/PROGRESS.md（HEAD 8ff4391） | 在 HEAD 上 `plan --check` 退 2；干净副本里 discover 有 12 条失败 | 硬规矩 3、R14 | 补提交重新生成的 PROGRESS.md；依赖 git 历史的测试改成吃固定夹具 |
| 14 | p2 | DRW-0002.md:338、:284 | 0001 rev23 的 `forced` 在 `@1` 兼容下怎么判没写清楚，而 EP-07 的 e2e 正好拿 DRW-0001 跑 | X-03 与 X-04 矛盾 | 写明：`@1` 图里的 forced 一律无效，或只读不判 |
| 15 | p3 | DRW-0002.md:31、:108/119/1560、:235 | 文案过时：`confirmation.at` 还写“固定值”；裁决记录写“8 条”实际 9 条；T10 还有 AC-75 | 一致性 | rev3 一并改 |

## 如果只能改三处

1. **码表与属主**（#1）：T01 预登记全部新码，码表文档移出 `reqdiscuss/`，计数从闭集派生。不改这条，T01 过不了收口。
2. **跨图属主先结清**（#2）：0001 rev24 先注册、让出 6 个重叠模块，补全 DEC-01，然后才派 0002。
3. **收口判据面**（#3 连带 #4）：拆掉 T05 里程碑门与 `milestone.closed` 的环，同时让 evidence 排除红步。

---

评审在临时副本里跑验证命令（已清理）；仓库里只跑只读命令与离线 discover（全 OK）。工作树里 `docs/PROGRESS.md` 被改过、多了未跟踪的 `dispatch/DRW-0002/review-codex.md`（18:57），不是它写的。
