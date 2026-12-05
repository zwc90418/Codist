# M7 两张图的 REQ-144 干跑（只读执行，不改仓库）

你是本仓施工 worker。这一轮只做**干跑**：把 `drawings/DRW-0020.md` 与 `drawings/DRW-0021.md`（各 rev1，未注册）当成要施工的图，在**只读**前提下逐任务核一遍，把「任务边界、判据映射、缺口与处置」写成干跑记录。**不写实现、不改图纸、不注册、不 Git。**

## 为什么做（REQ-144）

图纸签署前必须干跑：由代码 worker 在只读 runner 执行，豁免「必须已激活」与 current 任务前置，回报任务边界、判据映射与缺口，记录落 `dispatch/<图>/dry-run.md`，**必须早于该图注册时间**；干跑不得写仓库。

## 产物（只写这两个文件）

`dispatch/DRW-0020/dry-run.md` 与 `dispatch/DRW-0021/dry-run.md`（覆盖已有内容；现在那两份是出图侧静态检查，不是干跑）。别的路径一律不写。

## 每张图怎么做

1. 读图：机器块（`codist-drawing`）+ 正文。列出每个任务的 `task_id`、目标、`done_when`、`expected`、`must_not`、`deliverables`、`traces`。
2. 判据映射：把每个 `run.cmd` 映射到**当前仓库里真实存在的东西**：
   - 命令入口是否存在（`py -m codist.<模块> --help` 之类，只读执行，可接受非 0 退出，记下真实退出码）；
   - 目标测试/文件/符号是否存在（`Test-Path`、`grep`、`py -c "import ..."`）；
   - 判据是「red→green」形态的，说明当前必然红在哪一步（预期红）。
3. 缺口清单：逐条写「缺口 N：…」并给处置（已处置 / 顺延到哪个任务 / 需要督导决策）。**编号不得重复**。
4. 判定这段干跑属于哪类 worker/制品/阶段（REQ-144 的三轴：`artifact_kind=drawing`、`stage=已出图未开工`、runner 只读），写明「未激活 + 无 current 任务是豁免项，不是缺口」。
5. 记录头部必须能自证是这一稿：写 `图纸 rev1` 与 `drawing_hash` 前 8 位（用 `PYTHONPATH=src py -c "from codist import drawing_schema; ..."` 或从图里抄），并写 `at`（真实时间，带 `+08:00`）。

## 记录格式（工具会解析，别改形状）

```markdown
# <图号> rev1 干跑记录（REQ-144 只读执行）

- 图纸：`drawings/<图号>.md` rev1，`drawing_hash` 前 8 位 `<hash8>`
- 干跑 at：`2026-11-16T…+08:00`
- 三轴：artifact_kind=drawing / stage=已出图未开工 / runner=只读
- 执行的只读命令与真实退出码：…

## 任务边界与判据映射

| 任务 | 目标 | 判据（run.cmd） | 当前仓库事实 | 预期（红/绿/不可判） |
|---|---|---|---|---|

## 缺口

1. 缺口 1：…（处置：…）
2. 缺口 2：…（处置：…）

## 缺口处置表

| # | 处置 | 证据/去向 |
|---|---|---|
```

（`## 缺口` 段里每条以 `1. ` `2. ` 开头；处置表每行首列是缺口编号。）

## 硬规矩

1. 只读：不写 `src/`、`tests/`、`docs/`、`drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`dispatch/` 下除这两份记录以外的任何文件。不 Git。
2. 干跑不提交、不进提交门，`review` 记 `not_applicable`——不要写评审记录、不要跑 codex。
3. 不伪造：命令没跑就写「未执行」，退出码照抄真实值；缺口不许写成「无缺口」蒙过去。
4. 不许用 `ask_user_question`：卡住写 `dispatch/DRY-RUN/blocked.md`。
5. 两张图都做完再写 `dispatch/DRY-RUN/report.md`（首行 `STATUS: done`）：每张图的缺口条数、执行过的命令数、预期红/绿分布、以及「干跑记录早于注册时间」的自证（记录 in-file `at`）。

## 回执

`report.md` 写：两份记录的路径与字节数、各自 hash8 与 at、每张图缺口数与处置分布、真实执行的只读命令清单（含退出码）、明确没碰的目录与「没 Git」。
