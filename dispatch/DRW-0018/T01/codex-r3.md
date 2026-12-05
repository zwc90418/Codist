- [P2] [src/codist/drawing_checks.py:1170](F:/codist/src/codist/drawing_checks.py:1170) — **名字正则吞掉 `+` 分隔符，导致显式登记的技术被误拒。** `_HEAD_NAME` 的字符集包含 `+` 且采用贪婪匹配：`decision="argparse+json"` 只产生 `{"argparse+json"}`，声明 `tech=["json"]` 会收到 `E_TECH_SUBSET`；`"argparse+ json"` 同样漏掉 `json`。更直接的反例是将 c4 决定改成 `"portalocker+flock（不同平台各用一种，决定记录）"`：虽然明确登记了两种实现，`flock` 仍会落入“双实现”拒绝。合同没有要求 `+` 前必须有空格。建议明确名字与分隔符的词法优先级，补无空格、单侧空格及四个名字逐项放行的断言，并明确 `C++` 等含加号名字的处理。

其余复核结果：

- r2 两种“不采用 flock”写法均不会登记 `flock`，会进入双实现拒绝。
- 说明尾巴中的 `rebuild`、括号排除项中的 `requests` 不进入已选面；当前带空格的 `argparse + json + pathlib + unittest` 能提取四个名字。
- 已登记值优先放行仍成立；`options` 仅用于未选项判定，不加入已选集合。
- 空白声明由结构层拒绝；大小写统一处理，dotted 名字保持整体。
- 新增断言有效，无空断言或整句文案断言；`test_m5b_checks.py` 改动限于约定范围。
- 已读取 r3 证据；本轮仅静态审查，未运行测试、未修改文件。未发现其他 P0/P1/P2/P3。

结论：不可收。r2 问题已修复，但新增 1 条必须修复的 P2：`+` 列表解析与显式名字面合同不一致。