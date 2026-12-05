# DRW-0020 rev2 记录与干跑自评审（r2，只读）

你是只读评审者。**不要修改任何文件，不要跑完整测试套件**（`python -m unittest discover` 会挂死在这个仓）。
允许：读文件、`py -m codist.review check --type drawing --root .`、`py -m codist.drawing check --stage list ... --json`
（**不要**跑 `--stage full`，它会注册）、`py -c` 重算 hash、`git status`（不写）。

## 被评对象（本轮不是再评图纸内容，而是评两份记录）

1. `reviews/DRW-0020.rev2.review.json`：rev2 的 `codist/review@2` 记录。
2. `dispatch/DRW-0020/dry-run.md` 的 `## rev2 干跑` 一节（rev1 记录必须原样保留）。
3. `drawings/DRW-0020.md` 只作为绑定对象：`artifact.sha256` 应等于它**当前文件字节**，
   `drawing_hash` 应等于 `confirmation.drawing_hash`。

## 固定事实（请自己复核，不要只信转述）

- 图纸 rev2：`drawing_hash` 全值 `b0fbcd5f0cdf004b33d9ade6aa5a711ea6144b8add95e288040b87271a3daf82`；
  文件字节 sha256 `c28fccac9f649a9dd0f61c375f7883bd881eed99bd282162b8a19588ff7f067e`，110816 字节。
- rev2 评审记录应已落盘，`type=drawing`、`mode=delta`、`stage=已出图未开工`、`conclusion=pass`、
  `findings=[]`；`input.artifact.rev=2` 且 sha/bytes 与上面一致；`pins` 为 PRD rev33 / ARCH rev19；
  `coverage` 覆盖 7 REQ / 7 AC / 6 task。
- 干跑 `at` 应晚于评审记录 `at`，且账本里**没有** `DRW-0020` rev2 的 `drawing.validated`
  （干跑在督导注册之前；账本最新应仍是 seq248 的 `milestones.confirmed`）。
- 干跑记录必须写清 22 条步骤命令的 cmd / exit / 关键输出和“现在能跑到哪”，缺口编号与 rev1 不重复，
  每个缺口有已处置行，且不出现“待定/未决/未处置/TODO/open”这类词。

## 必答问题

1. **评审记录形状与三轴**：`py -m codist.review check --type drawing --root .` 是否退 0？
   用 `review_model.axes('.', 'drawing', 'drawings/DRW-0020.md')` 复核 `mode=delta` /
   `stage=已出图未开工` / `revision=2`；记录声明是否与机器值一致？
2. **字节绑定**：`input.artifact.sha256` / `bytes_len` 是否等于当前 `drawings/DRW-0020.md` 的字节事实？
   `input.artifact.label` 是否等于机器块 `title`？`confirmation.drawing_hash` 与重算值是否一致？
3. **coverage / pins**：`coverage` 是否覆盖 scope 的 7 REQ、7 AC 与 6 个 task（T01–T06）？
   `pins` 是否就是机器块声明的 PRD rev33 / ARCH rev19（含 hash）？
4. **干跑的顺序证据**：`## rev2 干跑` 的 `at` 是否晚于 `reviews/DRW-0020.rev2.review.json` 的 `at`？
   账本里是否确实没有 rev2 注册事件？记录是否明写“评审之后、注册之前”？
5. **干跑内容**：22 条步骤是否逐条有 cmd / exit / 现在能跑到哪？退出码与失败原文是否与
   `dispatch/DRW-0020-REV2/run/dryrun-results.json` 一致（可抽样核对）？是否明确
   `review=not_applicable`、不跑 `drawing check`、不写真账本（真实账本 sha 前后相同）？
6. **缺口与处置**：rev1 的 1–12 是否保留？新增缺口编号是否唯一（应为 13）且逐条有处置行？
   处置行有没有“待定/未决/未处置/TODO/open”这类未决词？缺口 13 的事实（契约测试文件存在但缺
   九个类，失败是 AttributeError 而非 AssertionError）是否与命令输出一致？
7. **没有越界**：记录或干跑是否声称 rev2 已注册、已收口、已通过 AC、或改过任务/AC/判据？
   是否把 rev1 干跑记录改写了（rev1 部分应原样保留）？

## 输出格式

按 P0 / P1 / P2 / P3 分级列 findings，每条写：
`[P?] <位置（文件+行/路径/字段）> — <问题> — <可执行的改法>`。
P0 = 记录不可用/绑定错；P1 = 顺序证据或覆盖漏；P2 = 口径含糊/证据链不自洽；P3 = 文字与建议。
没有 findings 就写 `P0=0 P1=0 P2=0 P3=0`。最后一行必须是 `VERDICT: pass` 或 `VERDICT: changes-requested`。
不要评审与本任务无关的其它图纸、PRD/ARCH 或全量测试套件状态。
