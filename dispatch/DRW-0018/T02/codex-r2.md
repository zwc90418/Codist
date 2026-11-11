发现 **1 项 P2**；未发现 P0/P1/P3。r1 的普通目录反例和收据缺失已关闭，但断链符号链接仍会被误放行。

- **P2 — [src/codist/drawing_checks.py:1151](/F:/codist/src/codist/drawing_checks.py:1151)：`exists()` 无法区分真正缺失与既有断链。**  
  反例：`tests/test_future.py` 已是指向不存在目标的符号链接；T01 声明该路径为 `created`，T02 引用 `tests.test_future.FutureCase.test_new`。文件级覆盖与顺序检查通过，而 `target.exists()` 返回假，直接跳过非文件检查和 AST，最终零 finding。既有异常链接因此被当成“尚未创建的文件”；旧实现会拒绝。  
  建议在豁免前通过 `lstat()`／`is_symlink()` 区分断链与真正缺失，保留结构化拒绝，并补断链回归。现有目录回归无法捕获此问题。以上为源码静态推导，未创建链接或运行测试。

其余复审结果：

- [tests/test_m5c_rules.py:451](/F:/codist/tests/test_m5c_rules.py:451)：普通目录回归有效。目录被 `created` 覆盖仍会拒绝；若创建者更晚，会同时报告顺序和非文件两项违规。
- [drawing_checks.py:1131](/F:/codist/src/codist/drawing_checks.py:1131)：无创建者、更晚创建者两向检查仍在；`authority_of` 不算创建，同任务仍只比较任务位置。已存在普通文件必须继续通过 AST。
- [test_m5c_rules.py:416](/F:/codist/tests/test_m5c_rules.py:416)：删除 AST 检查会使 c1 反例失败；删除无创建者分支会使 c3 失败；删除更晚任务分支会使 c4 失败。新增断言锁定错误码、路径和关键消息，无跳过或吞异常。
- [test_m5b_checks.py:1037](/F:/codist/tests/test_m5b_checks.py:1037)：diff 仅涉及 `CreatedCoverage`，原七个方法名称及方法体未改。
- [receipt.md:1](/F:/codist/dispatch/DRW-0018/T02/receipt.md:1)：收据已存在。按任务说明排除 `AGENTS.md`、`scripts/` 后，改动范围符合授权。

已核对现有日志：全量记录为 2487 条、1 条失败；既有失败归因有 T01 收据支持，本轮未独立复跑。全程未修改仓库、未 commit/push、未运行测试套件。

结论：不可收