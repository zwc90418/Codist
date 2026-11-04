# codex 只读评审：A6a `E_ENTRY_RELABELED` 家族判据

你是独立评审者，工作目录是仓库根（`<仓库根>`）。**只读**：不修改文件、不写账本、不写 Git。

## 先做（省上下文，按这个顺序）

1. `git status --short` 与 `git diff HEAD -- src/codist/drawing_selfproof.py src/codist/drawing_codes.py docs/DRAWING-CODES.md tests/test_entry_relabel.py`——本轮改动**只有**这 4 个文件（外加 `dispatch/M3/A6a/` 未跟踪文档）。先看 diff，再决定要不要读上下文。
2. 只读必要的片段，**不要整文件读** `drawings/*.md`（很大）；用 `rg -n` 定位入口即可。
3. 可以跑只读命令：`py -m codist.drawing audit <DRW-id> --root .`、`py -m unittest tests.test_entry_relabel`。不要跑全量测试，不要跑任何 `--write`/`--stage full`/`arch register`/`closure confirm`。

## 背景（本轮只做 A6a）

- operator 2026-11-04 决定：`E_ENTRY_RELABELED` 从“逐字同签名”**扩**到“同 CLI 不同子命令”。
- 四条同时成立才报：① 入口是创建形式（不是 `ref`）；② 另一张已注册图里有同家族入口（`{python} -m <module>` 的 `<module>` 相同；逐字同签名是特例）；③ 本图既没有声明/接收该模块（`architecture.modules[].path_prefix` 映射到该模块或其子模块，或 `handover` 接收），也没有本图 wiring；④ 该入口不是本图 `created_by` 的真实创建（按现有口径由 ③ 证明，`created_by` 真实性由 `E_ENTRY_CREATOR_UNKNOWN` 单独报）。
- 同一张图内的不同子命令不得误报；本图声明了模块的入口不得误报；`@5`/`@6` 都判；`audit` 与 `check` 共用 `run_checks`。

## 重点（只看 diff 能回答的，逐条给结论）

1. **宽度**：模块根相同即同族是否合理（按 operator “扩”的语义判，不要建议退回逐字同签名）？`codist.demo` vs `codist.demo_extra` 会不会误判同族？`--help`/`--stdout` 按家族处理、只由声明/接收/wiring 豁免，是否“一刀切”？
2. **豁免真实性**：`_module_declared` 用 `_module_names`（`path_prefix`→模块名）而不是 `modules[].id`，是否漏掉/放过了真实声明的形态？目录前缀、单文件前缀、子模块三种都要覆盖。同图、handover、wiring、ref 是否都真的豁免？
3. **确定性/可解释性**：孪生选择是否确定性（R22）？finding 是否写清“同 CLI 家族 `<module>`、命中图/入口、未声明/未接收/无 wiring、逐字同签名还是子命令不同”？
4. **测试是否假绿**：`tests/test_entry_relabel.py` 是否真断言？旧用例 `test_different_signature_is_not_this_defect` → `test_different_subcommand_is_now_the_same_family` 是否只是因为旧期望与新契约冲突（不是放水）？有没有删断言/跳过 `@6`/只断言“没崩”？`run_checks` 路径用例是否真的覆盖 `audit`/`check` 共用入口？
5. **9 图影响**：`dispatch/M3/A6a/report.md` §3 的“9 图 0 命中 + 22 条同族近失全部豁免”是否与只读实跑一致（跑 9 条 `audit` 即可核）？特别核 `DRW-0004/EP-05`（仅靠声明豁免）与 `DRW-0005/EP-01`（`--help` 形态，靠声明+wiring 豁免）。有没有漏报/误报、有没有偷偷改图？
6. **边界**：`git status --short` 是否只出现 `src/**`、`tests/**`、`docs/DRAWING-CODES.md`、`dispatch/M3/A6a/**`？有没有改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、账本？

## 输出

- 第一行：`P0=n / P1=n / P2=n`。
- 逐条：`[P0/P1/P2] 文件:行 问题 → 建议`。
- 最后明确写：`未发现未处置 P0/P1` 或列出阻断项。不要复述背景，不要改文件。
