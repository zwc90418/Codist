结论：**pass-with-notes；新增 p0/p1/p2 均为 0**。

- ARCH 仅修改 `revision/prd/confirmation`；里程碑仅修改 `prd/arch`，10 个里程碑、139 条需求归属及 `scale_hint` 不变。
- PRD、ARCH、账本与占位哈希一致；影响面覆盖候选下界及旧集合，diff 摘要复算一致。
- `arch check`、`milestones check`、`impact check` 通过。`plan --check` 因只读环境无法打开 `ledger/.lock`；直接调用同一派生与渲染函数，结果与 PROGRESS 完全一致。
- 未运行测试套件；预期图纸旧 pin 不计为新增问题。

```json
{
  "conclusion": "pass-with-notes",
  "summary": "机械重锚核验通过；plan CLI 受只读锁权限限制，同源派生比对一致。",
  "issues": []
}
```

当前沙箱禁止写文件，因此**未写入** `dispatch/PIN-REV31/codex-r1.md` 和 `codex-r1.json`；以上为可供落盘的评审结果。