**不可收口：仍有 P2 ×1；本轮未发现新的 P0/P1。** 仅只读审阅，未运行测试套件。

**P2：长选项仍跨运行器匹配，正常 unittest 命令被误拒。**

位置：[drawing_selfproof.py:362](/F:/codist/src/codist/drawing_selfproof.py:362)。短选项已区分运行器，但长选项仍共用 `TEST_INFO_ONLY_LONG`：

- `{python} -m unittest --ver tests.test_ledger_rotate`：`--ver` 是 unittest 的 `--verbose` 无歧义缩写，却被匹配到 pytest 的 `--version`。
- `{python} -m unittest --c tests.test_ledger_rotate`：`--c` 是 unittest 的 `--catch` 无歧义缩写，却被匹配到 `--collect-only` 等。

两者都会正常进入测试执行，却在 covers 出口得到 `E_E2E_MISMATCH`。这不是“歧义参数保守拒绝”，而是运行器规格混用。

**可执行修法：**长选项也按运行器维护规格，先精确匹配，再依据该运行器的缩写规则解析；仅对解析出的非执行模式拒绝。普通入口、引用入口均补上述正例及帮助模式反例。

r4 修复核对：

- **已修复：**pytest `-V` 空证据，以及 `-khttp`、`--`、`--trace-config` 三项误拒。
- **尚未完整修复：**长选项解析仍是 `any(startswith)`，存在上述确定误拒。
- **严格放宽、旧同签名路径：**同签名优先返回；N1 扩大允许集合，缺码与伪造码仍拒。
- **union 来源：**直接合并既有码表，包含 sources、milestones，并有逐表包含断言。
- **covers 绕过面：**显式 `-m`、非空声明、模块点号边界、产品命令拒绝、多跳引用最终 invoke 均有检查。
- **两向测试：**主要正反例已补；但引用入口仍未包含所声称的 `--durations -1` 正例，见[引用入口测试:487](/F:/codist/tests/test_entrypoint_reference.py:487)。

**静态边界不另列缺陷：**配置、插件、加载逻辑、全跳过及真实模块覆盖关系，仍须收口执行或人工确认。[边界文档:175](/F:/codist/docs/DRAWING-CODES.md:175) 已明确写明，无需继续枚举。

已有日志显示定向 **104 tests OK**；全量 **2559 tests、9 failures**，失败详情与基线一致。它们不能覆盖上述遗漏的合法缩写场景。