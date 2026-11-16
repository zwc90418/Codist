# DRW-0021 rev2 重出评审题目（r1，delta）

你是只读评审者。**不要修改任何文件，不要跑完整测试套件**（`python -m unittest discover` 会挂死在这个仓）。
只读动作：读文件、`py -m codist.drawing check --stage list ... --json`（**不要**跑 `--stage full`，它会注册）、
`py -c` 解析 JSON/重算 hash、`git status`（不写）。

## 被评对象

- `drawings/DRW-0021.md`：**rev2**，`codist/drawing@7`，milestone M7。
- 文件字节 sha256：`3261620b034028e5f1542ab4aa5ed2d55c1beb98382a595aec6f483b9fe53fb0`（96345 字节）。
- 机器块 `drawing_hash`：`d253d48a141104210125149e847d5387ed54c9ce445becc4968cbe40b2417a4a`。
- **本轮是第 2 轮**：第 1 轮（`dispatch/DRW-0021/codex-r1.round1.md`）只给了一条 P2 —— 开头引用块
  「rev2 的真实干跑记录在……」把尚未落盘的事实写成现存事实。已按建议改为「rev1 的静态自检保留在
  `dry-run.md`，rev2 的真实干跑记录将在评审记录落盘后、督导注册之前追加到同一文件」；请复核这一处
  已修好，并重新检查全文没有引入新问题。
- rev1 原文备份（逐字）：`dispatch/DRW-0020-REV2/run/DRW-0021.rev1.md.bak`。
- rev1 评审记录：`reviews/DRW-0021.rev1.review.json`（`@2`、pass、0 findings，artifact sha256 `77225459…`）。
- rev1 干跑：`dispatch/DRW-0021/dry-run.md`。

## 本轮只回答一个问题：rev2 相对 rev1 的差异是否恰好是允许的那组，且顺序合规被如实记录

必须核对（自己读，不要信转述）：

1. **差异面**：rev1 与 rev2 的**机器块**除 `revision`（1→2）与 `confirmation` 外，其余字段
   （`tasks` / `steps` / `AC` / `traces` / `architecture` / `decisions` / `declarations` / `scope` 等）
   是否逐字相同？建议用 Python 读两份文件、解析 ` ```codist-drawing ` 块、去掉
   `revision`/`confirmation` 后做规范化 JSON 比较，并报告第一处差异（如果有）。
   正文差异是否只有：标题 rev1→rev2、开头引用块 rev1→rev2、开头「静态干跑记录」一句、以及新增的
   `## rev2 重出说明`？
2. **重出说明是否属实**：rev1 由施工 worker 在 03:02:27 自行登记（账本 seq247），早于 M7 确认
   （seq248）与 03:06:37 真实干跑；说明是否写清了「越过只申请不自裁」、操作员 2026-11-16 裁决 C②、
   以及「出图 → 评审 → 干跑 → 督导注册」的顺序？
3. **有没有干跑前的越界断言**：rev2 正文是否声称 rev2 已经干跑、已经注册、或任何 AC 已通过？
   只允许写「将在注册之前写入」这类承诺，不允许把还没发生的事写成事实。
4. **confirmation 是否按 schema**：`codist/drawing@7` 的 `confirmation` 键闭集只有
   `{by, at, drawing_hash, capability_ref}`。检查 `by=supervisor`、`capability_ref` 含
   `operator@2026-11-15T23:40+08:00` 授权、`reason=重出 rev2：修正注册顺序` 的文字是否在
   `capability_ref` 中如实出现；`drawing_hash` 是否等于重算值。**不要**要求新增 `reason` 键
   （那会被 `E_FIELD_UNKNOWN` 拒）。
5. **任务与 AC 映射是否被这次重出改动**：6 REQ / 6 AC / 36 case / 6 任务的映射、T06 回归
   AC-170/AC-175、跨图前置，是否与 rev1 一致？有任何内容改动都必须指出。
6. **注册顺序合规是否被如实记录**：rev2 说明是否明确「评审记录先于干跑、干跑先于督导注册」，
   且没有把注册写成 worker 的动作？rev1 §7.7 曾把 `dry-run.md` 称为「静态自检」，rev2 说明的
   更正是否只澄清记录口径、没有借机改任何任务/AC/判据？

## 已知的预期现象（不是 finding，别重复计入）

- 现在（评审记录与 rev2 干跑都还没落盘）`py -m codist.drawing check --stage list drawings/DRW-0021.md --json`
  会报 `E_DRY_RUN_OPEN` 与 `E_PLACEHOLDER_MISSING`；这是**预期**。`W_*` 是 rev1 继承的警告。
- 本 worker 不跑 `--stage full`，不写账本/注册表。评审只判图纸内容与顺序记录，不替督导判注册。

## 输出格式

按 P0 / P1 / P2 / P3 分级列 findings，每条写：
`[P?] <位置（文件+行/路径/字段）> — <问题> — <可执行的改法>`。
P0 = 图纸不可施工或口径错；P1 = 判据不能红绿或覆盖漏；P2 = 口径含糊/证据链不自洽；P3 = 文字与建议。
没有 findings 就写 `P0=0 P1=0 P2=0 P3=0`。最后一行必须是 `VERDICT: pass` 或 `VERDICT: changes-requested`。
