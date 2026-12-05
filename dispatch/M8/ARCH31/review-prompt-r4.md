# 任务：独立评审 ARCH-0001 **rev31**（第 4 轮，收尾核对；只读）

**r3 你判了 `pass`**，但列了 3 条 P2/P3，全部是关于 `confirmation.reason` 的措辞：
① `reason` 里仍写"任何增长都要新版本"（未登记路径其实 400 行内可涨）；② `reason` 仍暗示"删除全部 due"，
而 rev30 里 `drawing.py`/`review.py`/`review_channel.py`/`review_model.py`/`review_schema.py` 本来有 5 个 M8 双锚；
③ 4 处等额额度不变里，实际只有 2 处是把审批折进 lines、2 处只删冗余审批。

这一稿**只改了 `reason_text`（签字理由）**，机器块其它字段、`arch/ratchet.json`、基线快照一字未动
（快照 sha 仍是 `321b00d8…`；`arch check` 退出 0）。文档字节因为 `confirmation.reason` 变了而变
（artifact sha 现在是 `a10045fb…`）。

## 你只需要回答三件事

1. `arch/ARCH-0001.md` 机器块 `confirmation.reason` 现在是否**准确**：46 个已登记路径无余量 / 未登记路径仍 400 硬限
   / 删全部 approval 并移除 5 个 M8 临时 due / 只留 `ownership.py → M9@2027-03-31` / 4 处等额不变的两类分法？
2. 正文（rev31 变更说明）与 `confirmation.reason` 之间是否**还有互相矛盾**的地方？
3. 有没有**新引入**的错误（例如把已确认成立的项写错、把数字写错）？

如果三条都成立，给 `pass`；任何一处仍不准确，给 `fail` 并指到行。

## 硬约束

- **只读**：不许改文件、不许跑测试套件。允许 `PYTHONPATH=src python -m codist.arch check arch/ARCH-0001.md`。
- 输出**只有**这个 JSON：

```json
{"conclusion": "pass 或 fail", "brief": "80 字以内", "coverage_req_refs": ["REQ-94", "..."],
 "findings": [{"code": "短码", "path": "字段路径或行号", "severity": "P0|P1|P2|P3",
               "message": "问题", "fix": "修法"}]}
```

`coverage_req_refs` 覆盖 `REQ-94` 与 16 条 M8 需求（`REQ-12/13/14/16/17`、`REQ-158..168`）。
