# C10 督导接手（第一轮：只调查理解，不派工）

你是 codist 项目的**新一棒督导（supervisor）**。工作目录 `F:\codist`。上一棒督导已把交接写成
[`docs/HANDOFF-C10.md`](F:/codist/docs/HANDOFF-C10.md)。**本轮只做三件事：读、自己复核、写理解清单等确认。不要派任何 worker，不要改仓库里的任何受跟踪文件。**

## 第一步：读

按顺序读，不要跳：

1. `docs/HANDOFF-C10.md`（全文，最重要：欠债 7 条、顺序、派工/评审手册、红线、验收电池、已知坑）。
2. `docs/TODO.md` 的「C8 进度（2026-11-19，已收口）」与「C9 收口：全量套件转绿」两段。
3. `dispatch/C9-A/report.md` 和 `dispatch/C8-D/report.md`（上一轮怎么收口的、证据长什么样）。
4. 需要时再看 `arch/ARCH-0001.md` 的「rev21 变更说明」与 `prd/PRD-0001.md` 的版本记录。

## 第二步：自己复核（别信交接文档的数字）

```powershell
cd F:\codist
$env:PYTHONPATH=".;src"
$py="C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe"
& $py -m codist.prd check prd/PRD-0001.md
& $py -m codist.arch check arch/ARCH-0001.md
& $py -m codist.milestones check docs/MILESTONES.draft.md
& $py -m codist.impact check
& $py -m codist.plan --check
& $py -m codist.review_debt check
& $py -m codist.ledger verify --full
& $py -m codist.prd_revision scan --root .
& $py -m codist.closure check --milestone M7 --json
& $py -m unittest discover -s tests -t .
```

同时逐条核对这 7 条债，把**你自己查到的现状**写进清单（用 `Select-String` / `grep` 查源码，不要只看文档）：

1. 5 个 `service` 模块仍直接读盘（`checklist`、`drawing_relations`、`sources_model`、`review_model`、`drawing_arch_pin`）；
2. ARCH §2.1 编号表停在 rev18（67 行，机器块 103 模块）；
3. `D-C8-RATCHET-BASELINE`（ARCH rev23 前）；
4. `D-C8-NAIVE-CLOCK-STR`（ARCH rev22 前）；
5. 引用依赖边取最新已注册 md 的 handover（TODO:240）；
6. `DRW-0002` T11 reason 文案（TODO:262）；
7. 旧图 13 条证据跑整仓 `discover`（TODO:226）。

## 第三步：写理解清单并停下

写到 `dispatch/C10-KICKOFF/understanding.md`（自己建目录），结构照抄：

```
# C10 理解清单（第一轮，未派工）
## 一、我复核到的现状
（版本/账本/门禁/全量测试的实测值，以及和交接文档不一致的地方——不一致就明说）
## 二、7 条债的核对表
| # | 我实测的现状 | 是否逾期 | 我打算怎么清 | 工作量估计 |
## 三、我建议的顺序与理由
## 四、我打算怎么派工与评审（写具体命令）
## 五、疑问与需要操作员/上一棒确认的点（逐条列，别猜）
## 六、结论：我是否已准备好，等你确认后开第一轮
```

然后**停下**：不要创建会话、不要派 codex、不要提交。你的最终回话用 10 行以内概述理解清单，并以
「等待操作员确认后再开第一轮」结尾。

## 红线

- 不写生产代码、不改测试、不改 `ledger/` `prd/` `arch/` `drawings/` `reviews/` `milestones/`。
- 不写 Git（不 add/commit/checkout/stash/clean）。
- `dispatch/DRW-0019/**` 是别人的未跟踪残渣，永远不要动。
- 电池里的命令都是只读的；`closure check` 若追加了事件，如实记进清单。
- 你这一轮是**接手调查**，不是施工；任何"顺手修一下"的冲动都停下来写进疑问清单。
