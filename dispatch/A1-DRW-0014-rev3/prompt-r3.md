# C3C-3：`@7` 不接受「CLI 命令的红步」—— 机制进测试，真实根进未验

上一轮你撞到的 `E_STEP_RED_NOT_TEST` 是对的规则：`@7` 里 `intent: red` 的 `run.cmd` 必须是**真测试**
（`unittest`），不许把一条本来就该失败的 CLI 命令标成「期望红」。我改判据，按下面做，别重开已修的条目。

## 要改的只有三处

### 1. T03/C-04 与 T08/C-05：机制用临时根真跑，真实根标未验

删掉这两步的红意图，改成 **green + 真测试**：

- 命令形如 `{python} -m unittest tests.drw0014_rev3_probes.PlanTest.test_<name>`；
- 测试在临时根里造两种状态，各跑**真实** `codist.plan --check`（子进程或直接调 `plan.main`，用真实 CLI 入口）：
  - 已注册状态（图纸 rev2 已注册、PROGRESS 由 `plan --write` 生成）→ `plan --check` **exit 0**；
  - 再把它改成未注册的 rev3 草稿 → `plan --check` **exit 2**，且派生文本与已注册状态的差异**恰好是两行**
    （M4 行的图纸列、DRW-0014 行的 revision/状态），多一行就失败。
- 这两步的 `expect` 写「临时根两种状态的真实退出码 + 差异恰好两行」，不许写「真实根已绿」。
- **真实根**的结果留在 `run/04-plan-diff.out`（你已有），receipt 的 R07 结论写：
  「真实根：注册前 exit 2、差异恰好两行（`run/plan-baseline.json`）；注册后由督导复跑，见 `post-register.md`」——
  结论列写 `未验（注册后复跑）`，不要写「修好」。

这不是拿夹具换真根：夹具验的是**机制**（写了才绿、草稿会红、差异恰好两行），真实根的事实由独立收据绑定，
两者都保留，且 receipt 明确标注哪一项未验。

### 2. T08/C-11：保持 pending，不许改成红或绿

不变：`intent: green`、`expect_exit: 0`、`summary.json` 里 `pending: review-not-landed`、`ok: false`。
评审落盘后我复跑并写 `run/06-post-review-check.out`。

### 3. 签字工具：现在应该能签了

改完 1 之后不再有红步，`E_STEP_RED_NOT_TEST` 与 `E_PLACEHOLDER_MISSING` 里只剩后者（评审未落）。
`build_rev3.py` 的 `--confirm-at` 要能在这个状态下完成：

- 校验 seq277 的 `operator.override` 存在且 `scope.revision == 3`；
- 校验 `run/dryrun/summary.json` 与 `run/negatives/summary.json` 已落盘、且 `negatives` 失败数为 0；
- 允许 `--pending T08-C-11` 单项；
- 写 `confirmation.at`、重算并校验 `confirmation.drawing_hash`（`confirmation` 不参与规范化，签名不改它），
  写 md，打印最终 md sha256 与字节数；
- 写 `confirm.md`（格式见上一轮 prompt 的固定块），并在 `run/sign-state.json` 记 `md_sha256`；
- 之后任何 build 运行先比 `sign-state.json` 的 `md_sha256`，不一致即报错退出。

**不要自己执行签字**（`--confirm-at` 由我跑）。

## 跑完要给的

```bash
python run_steps.py --pending T08-C-11
python run_negatives.py
python -m codist.drawing check --stage list drawings/DRW-0014.md    # 只允许 E_PLACEHOLDER_MISSING
python -m unittest tests.drw0014_rev3_probes
python -m unittest tests.test_arch_rollback tests.test_impact_matrix tests.test_milestone_hold
python run/build_rev3.py --help
```

`report.md`：`STATUS: done`（若只剩签字则由我完成，不再是 blocked），列各命令退出码、新 `drawing_hash`、
未签 md 的 sha256、wiring 数、plan 两行基线、未验项（真实根 plan / C-11）。`receipt.md` 按上面改 R07、R11。
`blocked.md` 删除。硬规矩同上：不跑全量、不注册、不碰 `ledger/`/`prd/`/`arch/`/`reviews/`/`docs/PROGRESS.md`、不 Git 写、不自起评审。
