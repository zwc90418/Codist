发现 **1 项 P2、1 项 P3**；未发现 P0/P1。

- **[P2] [src/codist/drawing_checks.py:1151](/F:/codist/src/codist/drawing_checks.py:1151)：把“已存在但不是文件”也当作“尚未创建”放行。**  
  `not target.is_file()` 包括目录。具体反例：本图 module 的 `path_prefix` 声明 `tests/fixtures`，步骤引用 `tests/fixtures::DemoCase.test_missing`，不声明任何 `created`。仓库中该目录确实存在，`_existing_declared()` 返回真，随后新加的 `continue` 跳过方法检查，产生零 finding；旧实现会拒绝。REQ-125 的豁免针对 created 覆盖的未创建文件，不包括这种既有目录。建议先拒绝“存在但不是文件”的方法目标，再对真正不存在的目标免 AST，并补回归用例。现有 `_test_target_ok` 在第 799 行已有对应防御。

- **[P3] [dispatch/DRW-0018/T02/review-task-r1.md:176](/F:/codist/dispatch/DRW-0018/T02/review-task-r1.md:176)：收据链接指向不存在的文件。**  
  当前有 `evidence-r1.txt`、`full-suite1.log`，但没有声明的 `receipt.md`。请在交付前补齐收据及评审处置，满足 M1 的可复核交付要求。

逐项核对结果：

1. **语义边界**：除上述 P2 外，分支正确。[drawing_checks.py:1131](/F:/codist/src/codist/drawing_checks.py:1131) 对更晚创建者始终拒绝；若文件已存在且方法也缺失，可以再报 AST 问题，两项是独立违规。缺失文件即使命中 module 前缀，`_existing_declared()` 也会因不存在而返回假。同任务比较使用 `>`，没有引入步骤顺序限制。
2. **AC-150 真实性**：[test_m5c_rules.py:416](/F:/codist/tests/test_m5c_rules.py:416) 的 c1 包含缺失方法反例；删除整个方法级 AST 检查，该断言会失败。c2 锁定未创建文件放行；c3、c4 分别锁定无创建者和更晚创建者拒绝。
3. **保留项**：[drawing_checks.py:638](/F:/codist/src/codist/drawing_checks.py:638) 仍只收集 `declarations.created`；文件覆盖、创建顺序与同任务口径未改。`authority_of` 不算创建。
4. **迁移范围**：[test_m5b_checks.py:1037](/F:/codist/tests/test_m5b_checks.py:1037) 的 diff 仅涉及 `CreatedCoverage` 类，原七个方法的名称与方法体均未改。
5. **测试质量**：[test_m5c_rules.py:411](/F:/codist/tests/test_m5c_rules.py:411) 直接调用真实检查函数；正例断言空 findings，反例锁定错误码、路径及关键语义，c3/c4 额外锁定总条数。新增部分没有跳过测试或吞异常，但缺少 P2 所述目录反例。
6. **越权范围**：工作区 diff 与声明一致，未见受保护目录改动；按任务说明排除 `AGENTS.md` 与 `scripts/`。T01 测试增强也在 [prompt.md:43](/F:/codist/dispatch/DRW-0018/T02/prompt.md:43) 明确授权。
7. **严重遗漏**：未发现 P0/P1；已存在普通文件仍必须证明方法存在，没有把 created 直接当成方法存在证明。

本轮未修改文件、未运行测试套件。已核对现有日志；既有失败归因依据 T01 收据，未独立复跑。只读 Python 探测因 `py` 报告未安装解释器而未执行，上述反例为源码静态推导。

结论：不可收