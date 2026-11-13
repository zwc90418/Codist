# M6-fix / N1N2N3 自评审（第 7 轮，收口确认）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

r6 指出两个问题，本轮都按督导口径处理：

1. **N2 判据形状收窄（按督导 steer-1，不再扩展 runner 参数解析）**：
   `e2e.cmd` 只接受两种可判定形状：
   - `{python} -m unittest tests.x[.Case[.method]]`（恰好一个目标 token）；
   - `{python} -m pytest <一个非选项路径/节点 id>`（恰好一个目标 token）。
   除目标外任何 token（`-v`、`-k`、`-V`、`--help`、`--`、第二个目标）一律按
   “不是可判定的测试命令” → `E_E2E_MISMATCH`。原先的短选项簇/长选项前缀/别名黑名单
   已整段删除。两向测试：minimal unittest/pytest 通过，带选项/`--`/第二目标拒绝。
2. **9 条仓库状态漂移已收口（按督导 steer-2，明确授权）**：
   - `py -m codist.plan --write` 重生成 `docs/PROGRESS.md`；`plan --check` exit 0。
   - `reviews/REVIEW-DEBT.json` 只加 DRW-0019 rev3 一条（hash 取 REGISTRY 的
     `4216a19c…`，status=placeholder，owner=supervisor，due 用校验器要求的
     `2026-12-31`，reason=“DRW-0019 自评审 3 轮，无独立正式评审（占位）”，
     target_milestone=M6）；`review_debt check` exit 0（22 条）。
   - `tests/test_next_stage.py`：改为从 `collect_facts` 的已注册事实派生
     `ready_task`，不再写死图号/任务号。
   - `tests/test_arch_unblock.py`：冻结 r2 记录的 affected 值为记录值（逐键精确比较，
     不放宽为子集），注释写明“历史记录不随上游升版重算”。
   - 顺带把 `tests/test_review_debt.py` 的“17 张图”改为按 `known_artifacts` 派生。

## 当前证据

- 定向：`tests.test_next_stage tests.test_arch_unblock tests.test_review_debt` = 56 tests OK；
  `tests.test_cli_exit tests.test_contract_e2e tests.test_m5_progress tests.test_m5_gates`
  = 27 tests OK；`tests.test_install_clean_env` = 2 tests OK；
  N1/N2 定向 = 104 tests OK。
- `py -m codist.review_debt check` → 22 条，exit 0。
- `py -m codist.plan --check` → 一致，exit 0。
- `py -m codist.drawing check drawings/DRW-0016.md --stage list` → pass；DRW-0019 同。
- 全量：`.m6fix-full-final.log`（预期 0 失败）。

## 请回答

1. N2 收窄后的形状判定是否真的只放行两种 minimal 形状；有没有可静态绕过的空证据，或
   正常目标被误拒。
2. 9 条红灯的收口是否成立（PROGRESS/债务/两条测试），有没有为了变绿而放宽断言语义。
3. 还剩哪些 P0/P1/P2。若只剩“静态判据无法保证运行时执行/真实模块覆盖”这类已知边界，
   明确写「可收口」并列出核对点；这类边界不再要求加判据，只确认已写进
   `docs/DRAWING-CODES.md` 与 `report.md` 的残留项。
4. 若仍有**可静态修复**的硬伤，给文件:行号 + 可执行修法。

只输出评审结论，不要写代码，不要跑套件。
