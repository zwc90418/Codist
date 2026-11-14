结论：fail  
P0 0 / P1 0 / P2 3 / P3 0

- [P2] **第 8、10 项：red 探针是人为固定失败。** [open_p2.py:31](/F:/codist/tests/review_debt/open_p2.py:31) 与 [closure_gate.py:32](/F:/codist/tests/review_debt/closure_gate.py:32) 均无条件 `self.fail()`，未调用各自要验证的 `open_p2` / `closure_gate`。实现正确或失效都会输出同一失败文案，不能证明图纸要求的真实缺口。应通过实际调用及断言产生失败，保留对应实现版本的收据。

- [P2] **第 3 项：非文件路径会被当成零债务放行。** [review_debt.py:336](/F:/codist/src/codist/review_debt.py:336) 用 `not path.is_file()` 判断清单不存在；若 `reviews/P2-DEBT.json` 实际是目录，同样返回 `present=False`，随后 [review_debt.py:506](/F:/codist/src/codist/review_debt.py:506) 放行。应区分真正缺失与存在但不可读取的清单，后者返回 `E_REVIEW_DEBT_SHAPE`。

- [P2] **第 4 项：提示词校验不能识别档位口径反转。** [review_debt.py:129](/F:/codist/src/codist/review_debt.py:129) 分别检查标签、标记是否出现在全文，没有绑定到对应档位。例如把 P1 行改成“不阻塞继续派工”，所有检查仍通过：原标记仍是其子串，且 P0 行也保留该标记。应逐档校验完整规则或从策略生成对应文本。

逐项核对补充（未发现问题的项目不计严重度）：

1. **清单来源**：最新工作树已修正 CLI 过滤重复；[findings.py:49](/F:/codist/src/codist/findings.py:49) 委托形状校验及查询，severity 使用模块闭集。
2. **自动降级**：未发现。核销仅改状态；[review_debt.py:110](/F:/codist/src/codist/review_debt.py:110) 按索引取最严重档位。
3. **收口门**：合法记录的拒绝分支正确；[closure.py:712](/F:/codist/src/codist/closure.py:712)、[closure.py:807](/F:/codist/src/codist/closure.py:807) 均在 `_collect` 执行证据前判门。另有上述路径漏洞。
4. **提示词**：[review.md:29](/F:/codist/src/codist/prompts/review.md:29) 包含三句取高原文；检查引用策略常量，但存在上述校验漏洞。
5. **拒绝码**：现有 [W-01 日志:1](/F:/codist/dispatch/DRW-0019/T01/run/04-findings-neg.out:1)、[W-02 日志:1](/F:/codist/dispatch/DRW-0019/T01/run/06-closure-malformed.out:1) 首行正确；代码返回 2，两码经 [code_registry.py:43](/F:/codist/src/codist/code_registry.py:43) 纳入闭集。
6. **能力基线**：只读复算确认旧 355 条原文未变，仅新增 4 条，total=359；摘要为 `37ddf0487aa55b3a40093e248f3bb27085c054d0e8cd1bd711ee69b2f0d33804`，匹配[冻结常量:44](/F:/codist/tests/test_code_capability_trace.py:44)。计数断言未放宽。
7. **真实根保护**：当前禁区目录无 Git 差异；新增测试的实际 closure 调用使用夹具或临时副本，见 [test_review_closure.py:94](/F:/codist/tests/test_review_closure.py:94)。工作树和日志不能证明历史上从未运行过真实根检查。
8. **red 合同**：现有单独运行日志文案匹配图纸，文件名不匹配 `test*.py`；但固定失败不能作为真实 red 证据。
9. **夹具可跑性**：[closed 日志:1](/F:/codist/dispatch/DRW-0019/T01/run/05-closure-closed.out:1) 记录两条证据、零缺口；[测试:167](/F:/codist/tests/test_review_closure.py:167) 检查真实执行结果。malformed 日志显示在形状层拒绝。
10. **凑绿检查**：未见新增 `skipTest` 或删除既有断言；发现上述人为固定 red 问题。

本轮未修改文件、未运行测试套件或 closure；运行结论依据现有日志与代码审查。评审期间工作树有更新，以上引用采用最后复读版本。