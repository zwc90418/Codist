# 任务：独立评审 ARCH-0001 **rev31**（第 5 轮，最后一句措辞；只读）

**r4 你判 `fail`**，只因为正文两处关于 `due` 的表述与快照矛盾：
① 正文说"删除全部 `approval` 与 `due`"，但快照里还有 `ownership.py → M9@2027-03-31`；
② 正文把"其余 45 行"写成既"删掉 due"又"本来就没有到期约束"——实际是 5 行移除 M8 临时锚、40 行本来就没有。

本稿**只改这两句**（外加开头摘要里的一句同义表述）。机器块其它字段、`arch/ratchet.json`、基线快照一字未动
（快照 sha 仍 `321b00d8…`，`arch check` 退出 0）。文档 artifact sha 现在是 `c5d37369…`。

## 你只需要核三件事

1. 正文现在是否准确区分了三件事：**删掉全部 approval** / **移除 5 个 M8 临时 due** / **40 行本来无 due**，
   并明确"撤销到期锚不是收紧额度，收紧来自 22 行 lines 降到实测"？
2. 正文与 `confirmation.reason`、与 `arch/ratchet.json` 是否**再无矛盾**？
3. 有没有新引入的错误（数字、文件清单、措辞）？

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
