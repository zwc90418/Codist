# M6-fix / N1N2N3 自评审（第 2 轮，复审）

你是独立评审者。只读、**不要跑测试套件**。仓库根：`F:\codist`。

第 1 轮你给了 P1×1（N2 未严格验证 `-m`）、P2×2（N1 漏 sources/milestones 码表；
N2 测试缺边界）。本轮已按这三条修改，请**重新核对**，不要复述已知项。

## 第 1 轮之后的改动

1. **P1 已修：`e2e.cmd` 必须是显式 `{python} -m unittest|pytest`**
   - `src/codist/drawing_selfproof.py` 新增 `_declared_test_runner()`：按 `{python}` +
     `-m` + 运行器三段形状判，`{python} unittest tests.x`（没有 `-m`）现在返回 `None`，
     covers 出口不放行；`command_key` 仍用来核对归一化结果。
   - `e2e_covers_invoke()` 改为调用它；旧的同签名分支未动。
   - 测试新增：`{python} unittest ...` 正反例、pytest 正例、空 covers、`codist.ledgerX`
     边界、warning severity=warn、多跳引用链（比最终 invoke）。
2. **P2 已修：N1 union 补表**
   - `src/codist/code_registry.py` 现在并上：
     `sources_model.SOURCE_CODES`、`milestones.CODES`、`prd_consistency.LEDGER_CODES`
     （补 `E_USAGE`）、`scope_drift.SCOPE_CODES`（`OTHER_CODES` 子集）；
     不并 `flow_model.BLOCKED_CODES`（`BLOCK_*` 是状态阻塞码，不是校验拒绝码）。
   - 守门测试逐表断言子集，并加了 `E_SRC_NO_DISPOSITION` / `E_MS_EMPTY` / `E_USAGE`
     作为负数例通过；354→355 的 inventory 计数测试也同步。
3. 全量：**2555 tests, 9 failures**（2530 基线 + 25 条本轮新测试；9 条失败与改动前
   `.baseline-m6fix.log` 逐条相同：PROGRESS 过期 ×5、DRW-0019 未进 REVIEW-DEBT、
   `test_next_stage`/`test_arch_unblock` 的硬编码期望。不是本轮引入；本轮改动前
   `HEAD bb87533` 实测就是这 9 条）。修正后日志 `.m6fix-full-r1.log`。

## 请回答

1. 第 1 轮的 P1/P2 是否真的修掉；修法有没有把旧行为改严或引入新绕过。
2. 现在 `KNOWN_REJECT_CODES` 是否已覆盖所有**拒绝码表**；未纳入的表（`BLOCKED_CODES`
   等）理由是否成立；import 方向/环是否仍然安全。
3. `e2e.covers` 出口在 `{python} -m` 形状约束下还有没有“写个 covers 就过”的绕过；
   同签名旧路径、引用链最终 invoke 是否仍与第 1 轮一致。
4. 测试是否两向且覆盖你上轮点名的边界；还有没有 P0/P1/P2。

只输出评审结论（P0/P1/P2 + 文件:行号 + 证据 + 建议修法），不要写代码，不要跑套件。
