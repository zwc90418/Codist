**结论摘要：R12 不通过。P0: 0 / P1: 1 / P2: 1 / P3: 0。** R11 三条中两条已核销，一条仍开放。另发现一条 P1：正式答案若含 `findings`、缺 `lenses` 但 JSON 已闭合，旧空示例仍会被当成最终结论。本次仅做静态复审，未修改文件、未运行测试。

**R11 逐条核销**
- **P1 · `resolved`。** `src/codist/review_channel.py:1035` 不调用 `json.loads` 即可识别普通及 Unicode 转义的键；`:1085` 记录顶层 `findings`，`:1102` 将对应未闭合对象登记为截断候选。`tests/test_review_channel.py:1471` 覆盖指定输入，`:1486` 起同时断言选中 priority=2 的答案并保留“最新候选 JSON 未闭合”诊断。
- **P2-1 · `open`。** `tests/test_review_channel.py:1489` 已覆盖三反引号围栏，并在提取和 `review_once` 两层核对 `P1-FINAL`。但 `src/codist/review_channel.py:1065` 只识别反引号：将该用例的两组围栏都换成 `~~~json` / `~~~`，两段仍共用扫描栈；第一段未闭合的 `{"lenses":` 会在 `src/codist/review_channel.py:1104` 删除第二段完整答案的跨度，导致误回退。建议识别波浪号围栏，并将此变体纳入同一组断言。
- **P2-2 · `resolved`。** `tests/test_review_channel.py:1519` 保留总字节上限，`:1520` 精确断言调用记录只含完整候选的 UTF-8 长度。若恢复逐键 `json.loads`，即使总量仍在预算内，也会因多出一次调用而失败。

**新发现**
- **P1 · 已闭合但缺 `lenses` 的正式答案会被静默跳过。** `src/codist/review_channel.py:1097` 在对象闭合时丢弃 `has_findings`，只登记含 `lenses` 的对象。旧空示例后若跟着 `最终结论：{"findings":[{"id":"P1-FINAL","severity":"P1"}]}`，`:1139` 选中的仍是旧示例：主通道成功返回空 findings，而不是拒绝不合格的正式答案。建议闭合时也登记含顶层 `findings` 的候选，让最新候选接受结构校验；补一条 `review_once` 断言，确认以缺少 `lenses` 为由回退到 priority=2。