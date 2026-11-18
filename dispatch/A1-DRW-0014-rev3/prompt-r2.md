# C3C-2：DRW-0014 rev3 收口 —— 只剩两个「顺序型红灯」要如实表达

你上一轮交了 `STATUS: blocked`，我看过了：R01–R06、R08–R10 的修法成立（R02 的生产门、R08 的实际码、
R10 只声称可重建，都对）。本轮只做三件事，**不要重开已修好的条目**。

上一轮的产物不要丢：`dispatch/A1-DRW-0014-rev3/run/` 里的 `build_rev3.py`、`run_steps.py`、
`run_negatives.py`、`run/probe.py`、`run/claims-baseline.json`、`run/dryrun/`、`run/negatives/` 都在原处改。

## 背景裁决（我的判断，照此执行）

你 blocked 的三条里，前两条不是契约缺口，是**顺序事实**，按下面表达；第三条（签字）本来就是督导做。

### 1. T03/C-04 与 T08/C-05：真实根 `plan --check` 在注册前必红 —— 如实表达

`plan --check` 之所以红，唯一原因是「rev3 已起草但未注册」这件本轮工作自身造成的事实：
派生进度里 M4 不再列已注册的 rev2、DRW-0014 列为 rev3 未注册。**任何 draft 版本都会这样**，
rev2 当年也是靠夹具绕过去的，那正是 C3B 判它不成立的原因。

改成：
- 两个 step 保留**真实根命令** `{python} -m codist.plan --check`；
- 声明 `intent: red`，`run.expect_exit: 2`；
- 判据写成：**差异集合必须恰好等于落盘基线**（`run/plan-baseline.json`，两条，逐行给出），
  出现任何第三条漂移即失败。基线文件由脚本生成，不许手写；
- `expect` 文案要写清「注册前差异只能是这两行；注册后由督导复跑并记 `post-register.md`」，
  **不许**出现「pass / 一致 / 已收口」这类主张；
- prose 里对应段落同步改：真实根在注册前是红的、原因是什么、注册后归属谁复跑。

（这不是放宽：`exit 0` 一个字节都不比「差异恰好等于基线」严格。）

### 2. T08/C-11：`drawing check --stage list` 要等评审落盘 —— 标 pending，不许记 green

保持 `intent: green`、`expect_exit: 0`。在 `run/dryrun/summary.json` 里给这条加
`"pending": "review-not-landed"`（`ok` 不许填 true）；`run/dryrun/T08-C-11.out` 照实记当前输出与 exit 2。
评审落盘后由督导复跑，结果写 `run/06-post-review-check.out`，**不要**由你伪造 pass。

### 3. 签字工具：让 `build_rev3.py` 能签，但签的人是我

加两个参数（默认行为不变，不带参数时仍拒绝在红灯下签字）：

- `--confirm-at <ISO8601 带时区>`：把 `confirmation.at` 写成该值，重算并校验
  `confirmation.drawing_hash`（应为 `62bafb57…`，`confirmation` 不参与规范化，签名后仍不变），
  写 md，然后**打印最终 md sha256 与字节数**；
- `--pending <step-id[,step-id]>`：允许这些 step 为「未落盘」而不阻断签字（只接受 `T08-C-11`）。

签字动作还要产出 `dispatch/A1-DRW-0014-rev3/confirm.md`，内容固定为：

```
# rev3 签字收据
md: drawings/DRW-0014.md
md_sha256: <签字后 md 的 sha256>
bytes_len: <n>
drawing_hash: <规范化重算>
confirmation_at: <--confirm-at 的值>
dryrun_summary_sha256: <run/dryrun/summary.json 的 sha256，签字那一刻>
negatives_summary_sha256: <run/negatives/summary.json 的 sha256>
pending: T08-C-11（评审落盘后由督导复跑，见 run/06-post-review-check.out）
signed_by: supervisor
note: 最终干跑（除 pending 项）已落盘后才签字；本收据绑定其摘要哈希，不用 mtime 证明顺序。
```

签字后脚本**必须拒绝**再改 md 的其它字节：签字完成即在 `run/sign-state.json` 记 `md_sha256`，
后续任何 build 运行先比对该值，不一致就报错退出。

## 本轮要跑完的

```bash
python run_steps.py --allow-red T03-C-04,T08-C-05 --pending T08-C-11   # 生成新 summary
python run_negatives.py                                                # 0 失败
python -m codist.drawing check --stage list drawings/DRW-0014.md        # 只允许 E_PLACEHOLDER_MISSING
python -m unittest tests.test_arch_rollback tests.test_impact_matrix tests.test_milestone_hold
python -m unittest tests.drw0014_rev3_probes
```

然后**不要签字**（`--confirm-at` 由我执行）。更新 `report.md`（`STATUS: done`，列出上面各命令的退出码、
新 `drawing_hash`、新 md sha256、plan 基线的两条、wiring 数量、以及仍未验的项）与 `receipt.md`
（R07 结论改成「真实根，注册前红且差异锁定基线；注册后督导复跑」，R11 改成「待督导签字」）。
`blocked.md` 可以删或改成「无待裁决项」。

## 硬规矩（同上轮，重点重复）

- 不跑全量套件；不注册；不写 `ledger/`、`prd/`、`arch/`、`reviews/`、`docs/PROGRESS.md`、其它图纸；不 Git 写。
- 不自己起 codex 评审。
- 不许把红写成绿、把 pending 写成 ok、把未验写成已验。
