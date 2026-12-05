# C3C-4：按独立复评 r1 的 F01–F05 返工（rev3 未注册，可以改）

独立复评（`dispatch/A1-DRW-0014-rev3/review-r1.md`，codex gpt-6.2-astra，逐条举证）结论 **fail**：
5 条，2 P0 + 2 P1 + 1 P2。它同时认定 R01、R03–R08、R11 已修好，R02/R09/R10「部分修好」。**只修下面 5 条，别重开已认定的。**

rev3 还**没注册**（账本 seq274 仍是 rev2），所以可以改字节重签；上一位签字作废，你**不要签**。

## F01（P0，R02）：新回滚在「回滚目标未登记」时仍能过

`arch_impact.py:575` 的 `verify_content` 在「没有较早的同 ARCH 注册事件」时直接 `return []`；
`arch_schema.py:267` 只判 `rollback_of` 是较小正整数，不判目标版已登记。

要求：**新回滚**分支（`register_file` 里 `rollback_of` 走到写快照之前那一段）加前提校验：
- 回滚目标 revision 必须**已在本账本登记**（`arch.registered` 有该 revision 且快照可读、hash 对得上）；
- 比较基线可核验（能从快照取出正文并算出 diff）；缺任一项即拒（稳定拒绝码，复用既有码），
  断言**无快照文件、无新事件**。
- 已登记同内容版本的幂等重放**顺序不变**（先返回已有事件）。
- 补测试：首次即以 `rollback_of` 注册、目标不存在 → 拒绝且事件数不变；目标存在 → 注册成功。
  在 `tests/test_arch_rollback.py` 里加，并在 receipt 写清是「新回滚」还是「幂等重放」。

## F02（P0，R09）：三条负例没经过声明的接线

- `W-23` 声明 `impact#main → arch_impact#status`，实际 `tests/test_arch_impact.py:47` 直接调 `validate_record`。
  改成经真实 CLI：`{python} -m codist.impact status --root <夹具>`，断言输出含 `E_IMPACT_SHAPE` 且退出码匹配。
- `W-27`、`W-28` 声明 `prd#review_gate`，实际 `tests/test_review_placeholder.py:75` 直接查 **ARCH**。
  改成用**真实 PRD 注册候选**触发「缺评审记录」「陈旧评审记录」，断言拒绝码、且**没有新增 `prd.registered`**。
  端点符号改成生产里实际的 `prd#_review_gate`（`src/codist/prd.py:418`）。
- 改完后这三条的 `negative.cmd`、`negative_case`、`to` 必须与证据一致；`run/negatives/summary.json` 的
  `observed_code` 照旧必须真的在输出里。

## F03（P1，R10）：两条 e2e 会写真实索引

`W-15`、`W-18` 的 `e2e.cmd` 是裸 `{python} -m codist.arch rebuild`；默认根 `.`，非 `--dry-run` 时**会替换
`arch/REGISTRY.json`**（`arch_snapshot.py:237`）。照图纸执行等于把真实索引 2 条写成 17 条。

要求：两条都补 `--dry-run`（只读）；若确要验写入语义，用**显式临时根**。改完把这两条 e2e 在 `run/negatives/`
或 `run/dryrun/` 里各跑一次留证据，并在 receipt 标注「只读、不改真实索引」。

## F04（P1，R02）：`validate_record` 对嵌套字段直接 `set(...)`，会抛 `TypeError`

`arch_impact.py:471` 的 `validate_against_record` 对 `components.added` 等嵌套成员直接 `set(...)`；
成员若是 JSON 对象就 `TypeError`，到不了 `arch_impact.py:613` 的稳定拒绝。

要求：提取候选集前先校验嵌套字段类型（必须是字符串列表；否则给稳定拒绝码，不许抛未捕异常）。
补一条走**真实回滚注册入口**的用例：嵌套成员是对象 → 稳定拒绝码、无快照、无新事件。

## F05（P2，声明一致性）：正文与机器块不符

- 正文（`drawings/DRW-0014.md:40`）说 `created` 只有 8 份任务收据和 `test_artifact_review.py`；
  机器块 `:1348` 还列了 `tests/drw0014_rev3_probes.py`。正文要按机器块改，并说明「本轮新增的验证文件」。
- 正文（`:86`）称 22 个模块，`architecture.modules` 实为 21 个。按机器块改数字（或改机器块并说明为什么 22 才对，
  但**不许**只改一边）。

## 收尾要求

1. 先删掉上一位签字（它绑的是旧字节）：把 `confirm.md` → `superseded-r1/confirm-signed.md`，
   `run/sign-state.json` → `superseded-r1/sign-state.json`；**不要自己签**（我重签）。
2. 重建未签稿并重跑：
   ```bash
   python dispatch/A1-DRW-0014-rev3/run/build_rev3.py
   python dispatch/A1-DRW-0014-rev3/run/run_steps.py --pending T08-C-11
   python dispatch/A1-DRW-0014-rev3/run/run_negatives.py
   python -m codist.drawing check --stage list drawings/DRW-0014.md    # 只允许 E_PLACEHOLDER_MISSING
   python -m unittest tests.drw0014_rev3_probes
   python -m unittest tests.test_arch_rollback tests.test_impact_matrix tests.test_milestone_hold tests.test_arch_impact tests.test_review_placeholder
   ```
3. `receipt.md` 增加一张 `F01–F05` 表（改法 / 证据 / 结论）；`report.md` 写 `STATUS: done`，
   列各命令退出码、新 `drawing_hash`、新未签 md sha256 与字节数、wiring 数、未验项（真实根 plan、C-11）。
4. 硬规矩不变：不跑全量套件、不注册、不写 `ledger/`/`prd/`/`arch/`/`reviews/`/`docs/PROGRESS.md`、不 Git 写、
   不自己起 codex 评审。不许为了变绿删判据、放宽断言、把未验写成已验。
