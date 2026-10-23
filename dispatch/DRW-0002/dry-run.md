# DRW-0002 干跑记录（rev3 签署前）

> 对象：`drawings/DRW-0002.md` rev3。
> 时点：rev3 签署（`confirmation.at`）**之前**写出，满足 REQ-44「干跑必须在 `confirmation.at` 之前存在」。
> 方式：三路独立评审（codex、1 路 DSH、claude）在没有出图上下文的情况下只读干跑 rev2，逐条回报任务边界、判据映射与缺口；督导逐条裁定。本文件是那次干跑的记录与处置表，不是评审原文（原文在 `review-codex.md`、`review-dsh.md`、`review-claude.md`）。

## 1. 任务边界（干跑方回报）

- **本图做什么**：把图纸的声明语言补成闭集（`declarations` 21 键）、把路径属主改成按序派生 + 仓库级 `OWNERS` 表、把未覆盖缺口强制落成五段裁决记录、把注册前八问做成门禁；同时收掉 M1 里 DRW-0001 未认领的 23 条 REQ 与 REQ-01 的 AC-02。
- **本图不做什么**：不改 PRD / 需求记录 / `DRW-0001.md`；不实现 REQ-56/57/58/59（M2/M4）；不实现快照与任务状态机；不做 Git 操作。`milestones.py`、`plan.py`、`prd_consistency.py` 不碰（AC-29 因此移交 rev24，见 DEC-11）。
- **入口面**：8 个 CLI 入口；`drawing check` 是唯一注册口。

## 2. 判据映射（干跑方回报）

| 判据 | 本图的落点 |
|---|---|
| AC-77 闭集 | T01 `declarations#check` + `docs/DRAWING-CODES.md`（码表文档移出 `reqdiscuss/`） |
| AC-78 属主 | T02 `ownership#owner_of` + `OWNERS.json`（25 条：16 个入口级测试 + 9 份文档） |
| AC-79 裁决留痕 | T03 `decision#check` + 本图 12 条五段记录 |
| AC-80 八问 | T04 `checklist#check` + 本图八问表 |
| AC-54 升版不追溯 | T05 `prd_revision#stale_drawings` |
| AC-62 里程碑门 | T05 `prd_revision#check_milestone`（DRW-0003 引导期例外见 DEC-10） |
| AC-59 关系检查 | T07 `drawing_relations#check_relations`（`E_STEP_USES_LATER_ENTRYPOINT`） |
| AC-60 干跑门禁 | T07 干跑门禁（本文件就是它的第一条输入） |
| AC-02 快照等价 | T09 快照缺席/损坏两条输入的等价回放断言（DEC-12 定口径） |
| AC-65 干净环境 | T10 `tests.test_install_clean_env`（临时 venv，不设 `PYTHONPATH`） |
| AC-08/09 环境与可移植 | T06 `doctor` + `portability`（含 67 处盘符的清理与冻结） |

## 3. 缺口与处置（逐条）

| # | 干跑方报的缺口 | 处置 | rev3 的落点 |
|---|---|---|---|
| 1 | 自举：`@1` 下用新键注册，`@2` 的新校验器从未验过 | 承认为唯一一次自举；`@2` 从 rev24 起强制；dry-run 提到签署之前 | DEC-03 + 本文件 + T01 D-02 |
| 2 | 干跑记录在签署之后才由 T07 交付，等于事后补前提 | 本文件先写；T07 不再交付 `dry-run.md`（它不再是任务产物） | 本文件 + T07 D-02 |
| 3 | T07 用了 M2 的 `E_ENTRY_OWNER_CROSS`，本图自判红 | 改回 AC-59 的 `E_STEP_USES_LATER_ENTRYPOINT`；REQ-58 留 M2 | T07 D-01 |
| 4 | 跨图属主只列 3 个符号，还错算 `dsh_bridge` | 出符号/模块/入口三张全量表（4/6/4），写清 rev24 让出 EP-07/EP-08、W-20/W-21 | DEC-01 + 正文三张表 |
| 5 | 10 条 `intent:red` 的 C-01 进了 `done_when.evidence`，L1 必红 | red 步骤移出机器块，另立「先红回执」一节；L1 只复跑 green/负例 | 正文「先红回执」+ 各任务 `done_when` |
| 6 | M1 的 41 条 AC 缺 AC-02 | AC-02 与 REQ-01 进 scope 与 T09 traces；判定口径见 DEC-12 | T09 + DEC-12 |
| 7 | `milestones propose --prd` 实跑退 2，而 `milestones.py` 归 0001 | AC-29 移交 rev24，带事实与到期条件 | DEC-11 |
| 8 | AC-65 只有谓词收据，没有干净环境复跑 | T10 加真实 venv 复跑（`pip install -e . --no-build-isolation`，不设 `PYTHONPATH`，先 `plan --write`） | T10 C-13 + DEC-06 |
| 9 | 码表收据要读 `reqdiscuss/**`，而它在 forbidden 里 | 码表文档移到 `docs/DRAWING-CODES.md`，计数从闭集派生；码表规模由代码常量决定（PRD rev10 已改） | T01 D-04/D-05 + DEC-02 |
| 10 | `modified` 的唯一示例落在 `drawings/**`（forbidden） | 换成 `AGENTS.md:10` 的行区间；`drawings/**` 不再是任何声明的目标 | T06 `modified` + 正文「声明模型」 |
| 11 | OWNERS 只 7 条，夹具没有属主 | 表补到 16 个入口级测试 + 9 份文档；夹具改用 `created`，逐文件列进任务交付物 | T02 D-02 + T02/T05/T06/T08 fixtures |
| 12 | 被跟踪文件里有盘符路径，`portability --all` 必红 | 文档类清理、代码与夹具类冻结并登记豁免（带 reason 与到期日）；收据分开报「清理」与「冻结」 | T06 D-04/D-05 + DEC-05 |
| 13 | `.tmp-secret.txt` 未跟踪，但删文件不等于轮换 | 删除与轮换都是 operator 动作，写成 M1 收口的阻塞条件；扫描只扫被跟踪文件集 | DEC-05 |
| 14 | 18 个模块 > REQ-27 的 15 | 按 rev10 的例外路径登记例外（owner、到期日、capability_ref、为什么不能拆） | DEC-07 |
| 15 | M1 与 M2 的收口死锁 | 收口器（DRW-0003）引导期例外，只对 0003 一张、到期=M1 收口 | DEC-10 |
| 16 | 干净副本 12 条测试失败、0001 的 6 条 red C、REQ-06 越界 | 不归本图；在 DEC 里点名交接 rev24 | DEC-01 / DEC-12 的交接段 |

## 4. 结论

16 条缺口全部有处置（12 条落在 rev3 的合同里，4 条转成 DEC 并写明 owner 与到期条件）。未处置缺口为 0，允许签署 rev3。

签署顺序：本文件写盘 → rev3 写 `confirmation.at` → `drawing check` 注册（事件 `at` 晚于本文件与 `confirmation.at`）。
