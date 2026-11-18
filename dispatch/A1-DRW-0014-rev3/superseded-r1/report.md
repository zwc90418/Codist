STATUS: done

T03/C-04、T08/C-05 改为以真实 `plan` CLI 验证临时根的 green 测试；EP-07 与相关接线同步指向同一证据。真实根注册前结果单独留存。签字前检查已过，实际签字由督导执行。未签字、未注册、未启动评审、未跑全量套件、未执行 Git 写操作。

## 验证结果

- `python run_steps.py --pending T08-C-11`：exit **0**；51 步，50 通过、0 失败、仅 C-11 pending（实跑 exit **2**、`expect_exit: 0`、`ok: false`）。见 `run/dryrun/summary.json`。
- `python run_negatives.py`：exit **0**，35 条 wiring，失败 **0**。
- `python -m codist.drawing check --stage list drawings/DRW-0014.md`：exit **2**，仅 `E_PLACEHOLDER_MISSING`。见 `run/01-check-list.out` 和 `run/dryrun/T08-C-11.out`。
- `python -m unittest tests.drw0014_rev3_probes`：exit **0**，14 项通过，见 `run/07-rev3-probes.out`。临时根已注册 rev2 经 `--write` 生成进度后 `--check` 退出 **0**；换未注册 rev3 后退出 **2**，仅 M4、DRW-0014 两行变化。
- `python -m unittest tests.test_arch_rollback tests.test_impact_matrix tests.test_milestone_hold`：exit **0**，38 项通过，见 `run/02-target-tests.out`。
- `python run/build_rev3.py --help`：exit **0**，见 `run/08-build-help.out`。另以只读方式验证 seq277 的 rev3 授权、未签哈希与两份摘要均通过签字前校验；未运行 `--confirm-at`。

## 未签稿与基线

- `drawing_hash`：`a70b7ae1fe0da2c0541f85c10fcfc60c4a5de21f14de6424a8dbd7546d479492`。签字字段不参与规范化，签字本身不改变此哈希。
- 未签 Markdown SHA-256：`924d73cc0f42d563f2fbb8d49af4f678be6cae08306b09742b1ed01277a33a48`（129828 字节）；wiring **35**。
- 真实根注册前 `plan --check` 退出 **2**（`E_PROGRESS_STALE`）。以 `run/plan-baseline.json` 替换旧进度文本的两行后，与 `plan --stdout` 完整输出逐字节一致；见 `run/04-plan-diff.out`。没有写回进度。

  ```diff
  -| M4 | 设计链闭环与评审占位 | DRW-0014 rev2 | 12 / 152 | 17 / 178 | 已注册 |
  +| M4 | 设计链闭环与评审占位 | 无 | 12 / 152 | 17 / 178 | 未出图 |
  -| DRW-0014 | M4 | rev2 | 已注册（账本 seq 274） | REQ-95 … REQ-101 | 8 个，全部未开工 | T01 |
  +| DRW-0014 | M4 | rev3 | 未注册 | REQ-95 … REQ-101 | 8 个，全部未开工 | T01 |
  ```

## 尚未验证

- 真实根 plan：注册后未验，由督导复跑 `plan --check` 并记 `post-register.md`。
- T08/C-11：评审缺失，`pending: review-not-landed`。评审落盘后由督导复跑 list 门并记 `run/06-post-review-check.out`。
- 由督导运行 `python dispatch/A1-DRW-0014-rev3/run/build_rev3.py --confirm-at <带时区的实际时间> --pending T08-C-11`，生成 `confirm.md` 和 `run/sign-state.json`。

## 文件清单

- 图纸及索引：`drawings/DRW-0014.md`、`dispatch/DRW-0014/dry-run.md`（只追加 rev3 索引，保留 rev2 段）。
- 生产代码：`src/codist/arch_impact.py`、`src/codist/arch_register.py`、`src/codist/claims.py`、`src/codist/code_registry.py`、`src/codist/plan.py`。
- 测试与证据入口：`tests/test_arch_rollback.py`、`tests/test_impact_matrix.py`、`tests/test_code_registry.py`、`tests/drw0014_rev3_probes.py`。
- 本目录：`DRW-0014.rev2.md`、`receipt.md`、`report.md`。
- 脚本和基线：`run/build_rev3.py`、`run/probe.py`、`run/run_steps.py`、`run/run_negatives.py`、`run/write_dryrun.py`、`run/claims-baseline.json`、`run/plan-baseline.json`。
- 机器证据：`run/dryrun/summary.json` 及 51 个步骤输出，`run/negatives/summary.json` 及 35 个逐边输出；本轮独立命令见上述 `.out`，`run/03-schema-owner.out`、`run/05-related.out` 保留前轮证据。
