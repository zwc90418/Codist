- [P2] [src/codist/drawing_checks.py:1235](F:/codist/src/codist/drawing_checks.py:1235) — **decision 中提到的未选技术也被当成已登记，提前放行可绕过双实现拒绝。** 静态反例：`decision="采用 portalocker，不采用 flock"`，同一能力 `chosen="portalocker"`、`options=["portalocker","flock"]`，声明 `tech=["flock"]`。`_latin_tokens(decision)` 仍把 `flock` 加入 `selected_tokens`，随后第 1307 行直接放行，不再进入 `dual_rows`。这里明确记录的是“不采用”，不满足 REQ-124 的已选子集要求。建议明确并校验 ARCH 已选名称的提取合同，不能把 decision 中任意拉丁词都视为已选；增加上述拒绝反例，同时保留本轮两个放行用例。

其余复核结果：

- r1 指出的优先级误拒已修复；两个新增 c4 断言有效，分别覆盖共享 token 与 decision 明确登记双实现。`"pytest 7"`、`"pytest 8"` 均提取出 `{"pytest"}`。
- 原 c4 未登记 `flock` 的拒绝路径仍成立，但不能覆盖上述 decision 否定场景。
- 图纸散文抽词路径已删除；声明只来自 `/tech`、`/tasks/N/tech`，合法结构下错误路径指向声明项。ARCH 侧仍保留散文 token 提取。
- `@7` 门控保留；`test_m5b_checks.py` 改动限于约定范围。未发现空断言、`skipTest`、吞异常或整句文案断言。
- 已读 r2 日志；全量唯一失败的归因与源码吻合。本轮未运行测试、未修改文件。

结论：不可收；r1 的误拒已修复，但仍有 1 项 P2：ARCH 否定性决定可能被识别为已登记并放行。