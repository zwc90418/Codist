# C3D：独立复评 DRW-0014 rev3（adversarial，逐条举证）

你是**独立评审**，走 codex 通道，**只读**。仓库根 `<repo>`。不许跑测试套件、不许写任何文件（除你的输出）、
不许 Git 写命令（`git show/diff/log` 只读可以）。

## 背景

- `DRW-0014` rev3（`codist/drawing@7`，M4）已按账本 **seq277** 的 `operator.override`
  （`scope={drawing_id:"DRW-0014", revision:3}`）重开，用于逐条修 **`dispatch/C3B/review-r1.md`** 的 11 条
  （1 P0 + 9 P1 + 1 P2）。rev2 已注册（seq274），其评审记录已据实改写为 `fail`（`reviews/DRW-0014.rev2.review.json`）。
- 本轮返工由三个 codex worker 轮次完成：`dispatch/A1-DRW-0014-rev3/{prompt.md, prompt-r2.md, prompt-r3.md}`
  是合同，`receipt.md` / `report.md` / `run/` 是交付。
- 监督方的三条裁决（评审要判的是**这些披露是否诚实**，而不是它们是否理想）：
  1. 真实根 `plan --check` 在「rev3 已起草未注册」期间必红，`@7` 不许把 CLI 命令标成红步（`E_STEP_RED_NOT_TEST`），
     因此**机制**进临时根真测试，**真实根**的 exit 2 + 两行差异留在 `run/04-plan-diff.out` 与 `run/plan-baseline.json`，
     receipt 标为「未验（注册后复跑）」。
  2. `T08/C-11`（`drawing check --stage list`）要评审记录落盘才绿，已标 `pending: review-not-landed`，
     由监督方在评审落盘后复跑并写 `run/06-post-review-check.out`。
  3. `arch/REGISTRY.json` 现存投影只有 2 条而账本有 17 条 `arch.registered`（索引陈旧 15 版），
     所以 rev3 只声明「可重建」，不声明「现存索引一致」。

## 被评对象

| 对象 | 位置 |
|---|---|
| 图纸（rev3，已签字） | `drawings/DRW-0014.md`，`sha256=8eaee14e7eb74aa99ac5428b7f1a70a8b7aa2da236591fecb7c0620bb16dfd52`，`130335` 字节，`drawing_hash=9621d1583306a42dc6062844d7d2441494642538d8868c8c6aa8e0efa0b0b3d6`，`confirmation.at=2026-11-18T16:16:48+08:00` |
| 签字收据 | `dispatch/A1-DRW-0014-rev3/confirm.md` |
| 复评来源（11 条原文） | `dispatch/C3B/review-r1.md` |
| 本轮收据与报告 | `dispatch/A1-DRW-0014-rev3/receipt.md`、`report.md` |
| 干跑证据 | `dispatch/A1-DRW-0014-rev3/run/dryrun/summary.json` 与同名 `.out` |
| 负例证据 | `dispatch/A1-DRW-0014-rev3/run/negatives/summary.json` 与同名 `.out` |
| 基线 | `run/plan-baseline.json`、`run/claims-baseline.json` |
| rev2 原文（对照差分） | `dispatch/A1-DRW-0014-rev3/DRW-0014.rev2.md` |
| 上游 | `prd/PRD-0001.md`（rev33）、`arch/ARCH-0001.rev19.md` |

## 判据

**逐条**判 R01–R11 是否真的修好。每条必须写出：

- 你**核了什么**（文件、行号、命令、证据文件名）；
- 你**怎么核的**（读代码路径？跑只读命令？比两个文件的差异？重算哈希？）；
- 结论：`修好` / `部分修好` / `没修` / `不实`（不实 = 声称的证据不支持其结论）。

不接受「只读图纸就下结论」。凡是声称「断言了 X」，就去对应 `.out` 里看 X 是否真的出现；
凡是声称「码是 Y」，就去负例输出里找 Y；凡是声称「差异恰好两行」，就去比 `plan-baseline.json`
与图纸/证据里的文本。

另外必须独立核这些（不因 R01–R11 通过就免）：

1. **注册身份**：排除 `confirmation` 后按 `codist.drawing_schema.drawing_hash` 重算，是否等于
   `confirmation.drawing_hash`；md 字节 sha256 是否等于 `confirm.md` 里绑定的值；`confirm.md` 绑定的
   `dryrun_summary_sha256` / `negatives_summary_sha256` 是否等于两个当前文件。
2. **逐任务差分**：以 `DRW-0014.rev2.md` 为基线，比对 rev3 的 tasks/steps/wiring/entrypoints/deliverables/declarations：
   有没有**删掉**旧编号、旧 `must_not`、旧 negative；有没有新增/删除 wiring 与入口；数量变化是否有说明且对应真实理由。
   特别看：`run/negatives/summary.json` 的 wiring 数与图纸声明是否一致；删掉的旧 wiring（如 W-24/29/30/32/37）
   理由是否成立（去读对应源码，判断那两条符号之间是否真有调用）。
3. **`@7` 形状**：每步 `do/intent/expect` 非空且 `expect` 可观察；red 步是否真测试；wiring 负例的码是否在闭集；
   AC 的每个 case 是否被本任务某步点名。
4. **prose 与机器块一致**：prose 里凡「已绿 / 一致 / 修好」的主张，机器块或证据是否支持；未验项是否被如实标出。
5. **R11 的顺序**：`confirmation.at` 是否晚于干跑证据落盘（用 `confirm.md` 里绑定的摘要哈希与文件 mtime 共同判断，
   并说明 mtime 不是唯一依据）；`pending` 项是否被当作绿。
6. **R02 的生产门**：`arch_register` 回滚路径是否真的在写快照/事件**之前**调用影响面校验；缺记录、错配、错 diff、
   缺签字是否都拒绝且不追加 `arch.registered`；有没有把下游 `major` hold 当注册门（那是另一条判据，不能混）；
   幂等重放是否不被追溯。
7. **R03 的矩阵**：PRD 与 ARCH 注册入口是否在**同一矩阵夹具**下被真实调用并核对注册事件，还是又只查常量。

## 输出格式

```
CONCLUSION: pass | pass-with-notes | fail
FINDINGS: <n>

<一段话结论>

| severity | id | path:line | 证据（你核了什么、怎么核的） | 为什么 | 怎么修 |
|---|---|---|---|---|---|
...

NOTES:
- <逐任务差分摘要：编号增减、数量变化、删掉的 wiring 及理由是否成立>
- <注册身份：重算的 drawing_hash / md sha256 / 两个摘要是否都对上>
- <未验项与 pending 的处理是否诚实>
```

P0 = 声称的证据不支持结论或有安全/数据完整性后果；P1 = 判据不成立或覆盖缺失；P2 = 事实/文案不符；
P3 = 可读性与一致性问题。**空泛结论（没有文件/行号/证据名）一律按未评审处理，视为 P1。**

不要跑测试、不要写仓库、不要 Git 写。你的回复正文即评审结论。


## 第二轮：这是重签后的复评 r2

上一轮（`review-r1.md`）结论 `fail`、5 条；这一轮只判 **F01–F05 是否真修好**，以及修的时候有没有把已判「修好」的项改坏。
上一轮签字件与收据已归档在 `dispatch/A1-DRW-0014-rev3/superseded-r1/`（`DRW-0014.rev3-signed.md`、`confirm-signed.md`、`sign-state.json`），
本轮被评对象是**重新签字**的字节（上面的 `sha256` / `drawing_hash` / `confirmation.at`）。

必须逐条核：

| r1 条目 | 要核什么 |
|---|---|
| F01（P0） | `arch_impact.check_rollback_record` 是否在 `arch_register.register_file` 写快照/事件**之前**要求：回滚目标 revision 已在账本登记、目标与前一版的快照可核验；缺任一项是否稳定拒绝且**无快照、无新事件**；幂等重放顺序有没有被改坏。去读 `tests/test_arch_rollback.py` 的新用例与 `run/dryrun/T01-C-02.out`。 |
| F02（P0） | `W-23` 是否走 `impact status` 真入口（`run/negatives/W-23.out` 的 CLI 行与退出码）；`W-27/W-28` 是否用**真实 PRD 注册候选**触发缺记录/陈旧记录，且断言**无 `prd.registered`**；端点符号是否为生产实际的 `prd#_review_gate`。切断对应生产调用后负例是否真的会红。 |
| F03（P1） | `W-15`/`W-18` 的 `e2e.cmd` 是否带 `--dry-run`；`run/dryrun/W-15-e2e.out`、`W-18-e2e.out` 是否证明真实 `arch/REGISTRY.json` 未被改写（与 `run/r1-protected-before.txt` 或 git 状态对得上）。 |
| F04（P1） | `validate_against_record` 是否在取候选集前校验嵌套字段类型（字符串数组 / `relayered` 的对象数组）；嵌套成员是对象时是否得到**稳定拒绝码**而不是 `TypeError`；新用例是否走真实注册入口且断言无快照、无事件。 |
| F05（P2） | 正文 `created` 是否含 `tests/drw0014_rev3_probes.py` 并区分「本轮新增」；正文模块数是否与 `architecture.modules`（应为 21）一致。 |

另外必须独立复核这些**没有变**的事实（防回归）：

1. 注册身份：排除 `confirmation` 后重算 `drawing_hash`；md 字节 sha256 与 `confirm.md` 一致；两份摘要哈希一致。
2. R01/R03–R08/R09/R10/R11 的结论是否仍然成立（尤其 R09：现在 W-23/27/28 改过之后，其余保留边有没有被顺手改弱）。
3. 与 `superseded-r1/DRW-0014.rev3-signed.md` 的差分：除了 F01–F05 相关段落，有没有别的判据被改、被删、被放宽；步骤数与 wiring 数是否变化及理由。
4. 真实根 `plan --check` 仍应为 exit 2 且差异恰好两行；`docs/PROGRESS.md`、`arch/REGISTRY.json`、`ledger/`、`prd/`、`reviews/` 是否一字未动。

输出格式同上（`CONCLUSION:` / `FINDINGS:` / 表 / `NOTES:`），并对 F01–F05 各给一行裁定。
只读、不跑测试、不写文件、不 Git 写。
