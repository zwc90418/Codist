结论：**需修改后复审：P1 × 1，P2 × 2；未发现 P0。**

1. **P1：N2 未严格验证 `-m`，可把普通脚本误认成测试运行器。**  
   [drawing_selfproof.py:344](/F:/codist/src/codist/drawing_selfproof.py:344) 只检查 `command_key()[0]`；而 [同文件:310](/F:/codist/src/codist/drawing_selfproof.py:310) 分别可选地剥离 `{python}` 和 `-m`。因此：
   ```text
   invoke: {python} -m codist.ledger rotate
   e2e.cmd: {python} unittest tests.test_ledger_rotate
   covers: codist.ledger
   ```
   静态推导会得到 warning 并放行，但 Python 实际执行的是名为 `unittest` 的文件，并非 unittest 模块。[可移植性检查:1900](/F:/codist/src/codist/drawing_checks.py:1900) 也不会挡住该写法。引用入口共用此漏洞。  
   **修法：** covers 分支先验证显式 `{python} -m unittest/pytest` 调用形式，再判断模块；不要改变旧同签名分支。

2. **P2：N1 五表并集真实，但仍漏掉既有码表，“全仓错误码”尚未成立。**  
   [code_registry.py:29](/F:/codist/src/codist/code_registry.py:29) 未包含 [sources_model.py:33](/F:/codist/src/codist/sources_model.py:33) 的 `SOURCE_CODES` 和 [milestones.py:63](/F:/codist/src/codist/milestones.py:63) 的 `CODES`。例如 `E_SRC_NO_DISPOSITION`、`E_MS_EMPTY` 已正式登记，仍会被判未知码，其他领域会重复 N1 的问题。  
   **修法：** 纳入遗漏的权威码表并补消费侧断言；必要时抽出纯码表模块，避免直接引入更多业务依赖。现有五表没有手写重复清单；所检查的 import 链未见新增环，但导入 `closure` 会加载其业务依赖，并非仅加载常量。

3. **P2：N2 有正反向测试，但关键边界未锁定。**  
   [test_drawing_selfproof.py:193](/F:/codist/tests/test_drawing_selfproof.py:193)、[test_entrypoint_reference.py:436](/F:/codist/tests/test_entrypoint_reference.py:436) 已覆盖合法声明、错模块、产品命令和旧写法；缺少无 `-m`、空白 covers、`codist.ledgerX`、pytest 正例，以及多跳引用结合 covers 的用例。现有多跳测试只验证旧同签名规则。  
   **修法：** 补上述正反例，覆盖最终引用目标，并断言放行 finding 的 severity 确为 `warn`。

其余核对结论：

- **严格放宽：** 从修改分支看，未发现原先通过的图纸因此失败。同签名直接返回；不同签名新增 covers 出口；缺 e2e 仍由 [drawing_arch.py:177](/F:/codist/src/codist/drawing_arch.py:177) 拒绝。N1 缺码分支未变。
- **covers 边界：** 普通产品模块、空 covers、错模块、`codist.ledgerX` 均被当前逻辑拒绝；引用比较最终 invoke。测试实际是否覆盖模块仍只是声明，这是明确披露的限制。
- **union 守门：** [test_code_registry.py:86](/F:/codist/tests/test_code_registry.py:86) 的逐表子集断言及规模断言，确实能阻止退回仅 `DRAWING_CODES`；但无法发现清单之外的漏表。

本次只读，未运行测试套件。[基线日志:235](/F:/codist/.baseline-m6fix.log:235) 记载 **2530 tests、9 failures**，不能写成“2530 OK”，也不应归因于本轮；改后是否仍仅这 9 条失败，本次未验证。