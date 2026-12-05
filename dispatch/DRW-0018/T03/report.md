# DRW-0018 / T03 汇报

**结论：实现与夹具迁移已完成，AC-151 c1–c5 全绿、全量只剩任务书注明的 1 条既有失败；但 REQ-126 完整验收还差督导两件事：另派 RUN6 实验、追认 `drawing_codes.py` 两行文案。** 代码侧可收，流程侧 r3 仍判“不可收”。

| 项 | 内容 |
|---|---|
| 任务 | T03：`MIN_REGISTERABLE_SCHEMA=7`；@6 及以下首次注册拒（`E_CHECK_MISSING /schema`）；已注册 @6 不回溯；`SchemaPromotion.test_c1…c5`；skill 教学；夹具迁移 |
| 关键证据 | c1–c5 各 exit 0；`tests.test_m5c_rules` 17 tests exit 0；`drawing check DRW-0018/0017 --stage list` 均 pass exit 0；全量 2494 tests，仅既有 `test_real_root_with_real_record_has_zero_findings` 失败；RUN6 规则侧复验 exit 0（0 block / 14 warning，`run6-check.log`） |
| 夹具迁移 | 字面量 @6→@7：8 个 py 文件 10 处 + `arch_support.pin` 1 处；共享 `upgrade_to_v7` 改造 6 个夹具构造器/5 个测试；静态夹具重建 137 个文件（45 个 `.md` = 25 图纸/候选 + 20 dry-run）；保留 @6 最小样本 8 个 py 文件 23 处 + 3 个只读夹具图纸（理由见收据 §2.3） |
| 评审轮次 | r1：P2×3+P3×1；r2：P2×3+P3×2；r3：P0/P1=0，c3 已闭环，余 P2×2（均为派工/授权阻塞，非实现缺陷）+ P3×2（已修） |
| 遗留 P3 | 无（r3 的 P3-1 证据引用、P3-report 已补） |

## 需要督导裁决

1. **RUN6 另派独立会话**：r2/r3 判定“同一 RUN5 输出图的新规则复验”不能验证新 skill 的生成过程，且 `--stage list` 不过首次注册门；需要新沙箱 + 同前缀/同提示词 + agent 重新生成，写 `dispatch/RUN6`。worker 无法在 T03 允许路径内闭环。
2. **追认 `src/codist/drawing_codes.py:113,125` 两行 fix 文案**：docs 码表是常量的逐行投影，只改 docs 会新增 2 条失败；这是“先同步、后申请”，请补 repair 裁决。
3. **保留 @6 样本口径**：8 个 py 文件 23 处 + 3 个只读夹具图纸，全部按“版本边界/已注册旧图”保留，请确认。

收据与完整命令/退出码：`dispatch/DRW-0018/T03/receipt.md`；评审原文：`codex-r1.md`、`codex-r2.md`、`codex-r3.md`。
