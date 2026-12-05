# 独立复审（第六轮）：DRW-0025 / T05 —— 只核新增反例

只读：不改文件、不跑测试。中文。

上轮（`dispatch/DRW-0025/T05/review-r6.md`）唯一未关闭项是**测试覆盖**：
缺「`gates.log` 同输出路径、但命令 id 不同」这个反例。

## 只核一件事

`tests/test_supervisor_wake.py` 是否新增了该反例（约 L349，
`test_red_evidence_same_path_other_command_rejected`）：

- 它构造的 `gates.log` 行是否**同输出路径**、但命令 id 是别的门禁、且退出码 0？
- 断言是否为「tick 结果为唤醒 + 触发原因 `red_evidence_missing` + 不产生 `task.completed`/`task.accepted`」？
- 既有八个反例是否仍在（没被替换掉）？

## 输出

一句结论 + 末尾：

```json
{"verdict": "pass|pass-with-notes|fail", "p0": 0, "p1": 0, "p2": 0, "p3": 0}
```
