# 任务：独立评审 ARCH-0001 **rev31**（第 6 轮，最后一句数字限定；只读）

**r5 你判 `fail`**，只有一处：正文把"22 行有效额度下降"写成"22 行 lines 下降"，而 22 行里 `lines` 字段是
13 降 / 5 升 / 4 平。本稿**只加了一个"在这 22 行里"的限定**，没有改任何数字、没有动机器块与基线
（快照 sha 仍 `321b00d8…`，`arch check` 退出 0；文档 artifact sha 现在 `752df4aa…`）。

## 你只需要核

1. 正文现在是否**准确**区分了"有效额度下降 22 处"与"22 行里 `lines` 13 降/5 升/4 平"？
2. 正文、`confirmation.reason`、`arch/ratchet.json` 三者是否**再无矛盾**？
3. 有没有新引入的错误？

三条都成立就给 `pass`。

## 硬约束

- **只读**：不许改文件、不许跑测试套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`。
- 输出**只有**：

```json
{"conclusion": "pass 或 fail", "brief": "80 字以内", "coverage_req_refs": ["REQ-94", "..."],
 "findings": [{"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
               "message": "问题", "fix": "修法"}]}
```

`coverage_req_refs` 覆盖 `REQ-94` 与 16 条 M8 需求。
