# C2：DRW-0020 / DRW-0021 重出 rev2，走合规顺序（出图 → 评审 → 干跑 → 督导注册）

你是本仓施工 worker。本轮把 M7 那两张图**重出为 rev2**，顺序必须完全合规；**注册不归你**
（`drawing check --stage full` 由督导跑）。不 Git，不调 `ask_user_question`（无人值守；卡住写 `blocked.md`）。

## 事实

- `drawings/DRW-0020.md`、`drawings/DRW-0021.md` 现在都是 rev1，已由 worker 在 03:02 自行注册
  （账本 seq246/247），**早于** M7 确认（seq248）与真实干跑（03:06）——操作员裁决 C②：重出 rev2，
  按「出图 → 评审 → 干跑 → 督导注册」重走一遍。
- rev1 的真实评审记录：`reviews/DRW-0020.rev1.review.json`、`reviews/DRW-0021.rev1.review.json`
  （`@2`、pass、0 findings）；干跑记录 `dispatch/DRW-0020/dry-run.md`、`dispatch/DRW-0021/dry-run.md`。
- 两图 pin 已正确：`prd` rev33 / hash `133accf1…`，`arch` rev19 / hash `9377c816…`；
  `drawing check --stage list` 现在都是 pass。
- 干跑门读**固定路径** `dispatch/<drawing_id>/dry-run.md`，且要求文本里出现本块的 `rev2`
  或 `drawing_hash` 前 8 位；每个缺口号都必须有已处置行（不许出现「待定/未决」这类词）。
- 顺序上有一个必然现象：评审阶段写 review 记录时，rev2 还没干跑记录，`drawing check --stage list`
  会报 `E_DRY_RUN_OPEN` —— 这是预期的，**不要**为此提前造干跑；写完 C 节的真实干跑后再跑一次
  `--stage list`，该条应消失、其余应 pass。

## 要做的事

### A. 出图 rev2（只动这两个文件）

`drawings/DRW-0020.md`、`drawings/DRW-0021.md`：

- `revision: 2`；任务、步骤、AC、traces、`architecture`、`decisions`、`declarations` 与 rev1 逐字相同
  （rev1 已通过真实评审；除非本轮 review 发现真缺陷，否则不改内容）。
- 文档正文加一节 `## rev2 重出说明`：写清 rev1 由施工 worker 自行注册、越过「只申请不自裁」、
  且早于里程碑确认与真实干跑；本轮按操作员 2026-11-16 裁决 C② 重出，顺序为
  「出图 → 评审 → 干跑 → 督导注册」。
- `confirmation` 按图纸 schema 更新：`by: "supervisor"`，`capability_ref` 写明
  `operator@2026-11-15T23:40+08:00` 的授权，`reason` 写「重出 rev2：修正注册顺序」。
- **不跑** `drawing check --stage full`（会注册）；只跑 `--stage list`。

### B. 评审 rev2（真评审，落 @2 记录）

- 题面 `dispatch/DRW-0020/review-task-r1.md`、`dispatch/DRW-0021/review-task-r1.md`：
  只读复核 rev2 相对 rev1 的差异（应当只有 revision/confirmation/正文说明）、任务与 AC 映射、
  干跑前不该有的断言、以及「注册顺序合规」是否被这版如实记录。
- codex（`gpt-6-astra` / `reasoning_effort high` / read-only / 不跑套件）：
  `-o dispatch/DRW-00xx/codex-r1.md`，修到 0/0/0 再复审一轮。
- 写 `reviews/DRW-0020.rev2.review.json`、`reviews/DRW-0021.rev2.review.json`（`codist/review@2`）：
  `type:"drawing"`、`mode:"delta"`（rev1 已注册）、`stage` 由 `codist.review check` 机器算出；
  `artifact.sha256` = **rev2 的 `drawings/DRW-00xx.md` 文件字节** sha256（写完就不再改这个文件）；
  `pins` = 图纸块声明的 prd/arch pin；`coverage` = 全部 traces 的 REQ/AC + 全部 task id；
  `conclusion` pass 或 pass-with-notes。
- 用 `py -m codist.review check --type drawing ...` 验证形状与三轴能过。

### C. 真实干跑（评审之后、注册之前）

- 在隔离副本里（`%TEMP%`，复制仓库，不写真账本）逐任务跑步骤命令：记录 `cmd`、`exit`、
  关键输出摘要、以及「这一步现在能跑到哪」。
- 结果写进 `dispatch/DRW-0020/dry-run.md`、`dispatch/DRW-0021/dry-run.md`（追加 `## rev2 干跑` 一节，
  保留 rev1 记录）：缺口编号不重复、逐条处置表没有未决词、写明本块 `rev2` 与 `drawing_hash` 前 8 位。
- 明确写清：本轮干跑在**注册之前**执行（这是 C② 要证明的顺序）。

## 硬规矩

1. **只在范围内工作**：可写 `drawings/DRW-0020.md`、`drawings/DRW-0021.md`、
   `dispatch/DRW-0020/`、`dispatch/DRW-0021/`、`reviews/DRW-0020.rev2.review.json`、
   `reviews/DRW-0021.rev2.review.json`。不碰其它图纸、`prd/`、`arch/`、`ledger/`、`reviews/P2-DEBT.json`；不 Git。
2. **不注册、不收口、不写账本**：`drawing check` 只用 `--stage list`；干跑只在隔离副本。
3. **不许改任务内容来迁就评审**：除非评审给出 P0/P1/P2 且是图纸真缺陷；改了什么逐条写报告。
4. **报告只能在评审落盘后写**；`gates.log` 只许工具追加；不许伪造命令输出。
5. 评审若要求「改架构/改 PRD」→ 写 `blocked.md`，不要动上层文档。

## 证据

```bat
set PYTHONPATH=src
py -m codist.drawing check --stage list drawings/DRW-0020.md    > run/01-check-0020.out 2>&1
py -m codist.drawing check --stage list drawings/DRW-0021.md    > run/02-check-0021.out 2>&1
py -m codist.review check --type drawing --root .               > run/03-review-check.out 2>&1
py -m unittest discover -s tests -t .                           > run/04-unittest-all.out 2>&1
```

（评审/干跑命令各自的原始输出也落 `run/`。）

## 自评审

每张图的 `review-task-r2.md` 是对「rev2 记录 + 干跑记录」的只读复核 → `codex-r2.md`，修到 0/0/0。

## 回执

`report.md`（`STATUS: done`）+ `receipt.md`：两图 rev2 的 `drawing_hash`、文档字节 sha256、
评审记录路径与结论、干跑缺口数与处置、测试计数、明确「没注册 / 没 Git / 没碰账本」。
