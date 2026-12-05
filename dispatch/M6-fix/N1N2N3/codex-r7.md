**暂不可收口：P0×0、P1×1、P2×2。** 九条状态漂移已修复；N2 仍有可静态修复的漏洞。本轮只读，未运行测试套件。

1. **P1：带引号的 pytest 选项被当成目标，仍可放行空证据。**

   位置：[drawing_selfproof.py:344](/F:/codist/src/codist/drawing_selfproof.py:344)、[350](/F:/codist/src/codist/drawing_selfproof.py:350)。

   例如 `e2e.cmd = '{python} -m pytest "--help"'`，配正确的 `covers`：`.split()` 得到四个 token，最后一个以引号开头，因此通过 `startswith("-")` 检查，最终只报 warning。实际命令执行时引号被去除，pytest 收到 `--help`，显示帮助并退出 0，没有执行测试。

   **修法：**明确最小命令的引号语法，按解析后的实际目标检查非空及非选项；不能把引号当成目标字符。无需恢复 runner 参数黑名单。普通入口和引用入口均补带引号 `--help`、`-V` 的拒绝用例，并保留合法目标正例。

2. **P2：删除方括号内容后才数 token，不符合“恰好一个目标”的合同，也会误拒正常节点。**

   位置：[drawing_selfproof.py:344](/F:/codist/src/codist/drawing_selfproof.py:344)。

   - `{python} -m unittest tests.test_x [--help]` 中的额外内容被整段删除，仍获放行。
   - 合法 pytest 参数化节点 `tests/test_x.py::test_case[a[b]c]` 被改成 `tests/test_x.py::test_case c]`，产生两个目标 token，遭到误拒。

   **修法：**新 `covers` 分支不要调用 `_OPTIONAL_SEGMENT.sub()`；保留目标内的方括号，依据原始命令的实际参数计数。补额外括号段拒绝、参数化节点通过的两向测试。旧同签名路径可保持原行为。

3. **P2：报告与收据尚未反映本轮结果，残留边界未完整落入 report。**

   [report.md:50](/F:/codist/dispatch/M6-fix/N1N2N3/report.md:50) 仍声称测试“会执行用例”，随后仍描述已删除的选项分表；[109](/F:/codist/dispatch/M6-fix/N1N2N3/report.md:109) 仍记九条失败，末尾仍称未修改债务、未运行 `plan --write`。[receipt.md:117](/F:/codist/dispatch/M6-fix/N1N2N3/receipt.md:117) 更仍将 r6 写成“零问题、可收口”，与 r6 原文相反。

   **修法：**同步最终形状、授权后的改动、最新日志及真实评审结论；在 report 明列配置、插件、加载逻辑、全跳过和真实模块覆盖属于执行验收边界。[DRAWING-CODES.md:175](/F:/codist/docs/DRAWING-CODES.md:175) 已写明实际执行与覆盖核对要求，report 尚不能算同步完成。

**九条红灯的修复成立，未见为变绿而放宽断言：**

- PROGRESS 已纳入 DRW-0019；债务新增项的 rev3/hash 与 REGISTRY 一致，仍为 placeholder。
- `test_next_stage` 保留 M6、dispatch、存在可派任务和阻塞项断言，动作改从事实派生；依赖选择另有固定夹具测试。
- `test_arch_unblock` 对历史 `affected` 做整字典精确比较，未改成子集判断。
- `test_review_debt` 从固定数量改为与已注册图纸集合精确相等。
- [最终全量日志:101](/F:/codist/.m6fix-full-final.log:101) 已记录 **2559 tests，OK**，不是仅有“预期零失败”。

运行时执行及真实模块覆盖的已知边界不另列缺陷，也不要求增加判据；当前阻塞是上述静态解析问题和交付记录不一致。