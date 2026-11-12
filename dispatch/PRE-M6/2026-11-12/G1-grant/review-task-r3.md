# G1 只读评审（第 3 轮，复审 r2 的唯一 P2）

仓库 `F:\codist`，HEAD `a432d47`，工作树有本轮改动（未提交）。
**不要运行任何测试套件**；只读代码、diff、记录与测试。

r2：P0=0，P1=0，P2=1，P3=1。r2 的唯一 P2 是 `impact check` 的默认取钟/传钟缺回归保护。
本轮已补 `tests/test_arch_unblock.py::ClockInjectionTest.test_impact_check_uses_default_and_explicit_clock`：

- 未过期授权 + 省略 `--now`：`impact check` 退 0，`now_iso()` 只调用 1 次；
- 显式有效 `--now`：退 0，`now_iso()` 不调用；
- 显式过期 `--now`：退 2，输出含 `E_IMPACT_GRANT_EXPIRED`，`now_iso()` 不调用。

另已用临时回退验证：把 `check(root, now=now)` 改回 `check(root)` 后该测试变红；恢复后变绿。

请只复审：
1. 该测试是否真的覆盖 r2 指出的回退点；
2. 是否还有 P0/P1/P2；P3 只记录；
3. 不要重复 r1/r2 已关闭项。

输出：P0/P1/P2/P3 计数 + 一句话结论；如有问题，给 `文件:行 | 问题 | 修法`。
不要修改文件，不要 `git commit`。
