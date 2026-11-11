- [P2] [src/codist/drawing_checks.py:1312](/F:/codist/src/codist/drawing_checks.py:1312) — **双实现判定优先于已选集合，误拒已登记技术。** `dual_rows` 非空便直接拒绝，没有排除已经命中 `selected_strings/selected_tokens` 的声明。例如 `chosen="Python 3.12"`、`options=["Python 3.12","Python 3.13"]`，声明 `tech=["Python"]` 同时命中 chosen 和未选项的 token，最终被报“两种实现”。这违反 REQ-124 的子集判据及 AC-149 的已登记放行要求。建议先判已选集合；仅对未登记声明区分“双实现”和“未登记”消息，并保留拒绝路径。[tests/test_m5c_rules.py:208](/F:/codist/tests/test_m5c_rules.py:208) 的 c4 应补充同时命中 selected/dual，以及双实现已明确登记后放行的用例；现有正例只声明单个已选方案，未覆盖该条件。

其余重点核对结果：

- 合法结构下，未登记库的 path 指向声明处；ARCH 缺失时指向 `/architecture/arch`，符合错误对象。
- `_needs_v7` 保留。`tech` 限于 `@7` 合理：旧 schema 原本也不接受该字段，不构成对合法 `@6` 图的回溯。
- 技术选型规则已不读取自然语言字段；删除的 helper 没有生产代码或测试套件引用，历史探针除外。
- `test_m5b_checks.py` 改动限定在约定范围。未发现空断言、跳过测试、吞异常或整句中文文案断言。

本次仅静态审阅文件、diff 和已有日志，未运行测试。全量既有失败的归因与测试源码吻合，未独立复跑。

结论：不可收；存在 1 项 P2，已登记技术仍可能被误拒，需修正判定优先级并补齐对应验收用例。