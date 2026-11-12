**pass-with-notes；R2-01 可关闭，未发现新增 p0/p1/p2。**

**未落盘**：沙箱只读，以下为 `dispatch/PIN-REV31/codex-r3.md` 报告全文。未修改文件、写账本或提交 Git；未运行全量测试。

- 四个脚本均使用 `pathlib.Path(__file__).resolve().parents[2]`，未发现残留机器路径。跨工作目录运行及 `--root` 正反向检查通过。
- 两个占位脚本的 `--dry-run` 均通过；里程碑明确使用 `--revision 22`。未发现写文件尝试，检查前后文件内容、时间戳及 Git 状态一致。四个脚本原有 `??` 状态不变。
- 占位 `artifact.hash` 分别保持 `aa524085d37d896457b625e6fc216997b15d43037e122ab08119eb0eceffa77c`、`14577f456f46bd5e33697d3036216a5f5e49b8484a6214aa0e5ebe4d5115e3df`。
- ARCH、里程碑检查及账本 `--full`、`--schema` 均通过。账本前 233 条不变，尾部为 seq234/235；影响面重算一致，计划派生一致，PROGRESS 经同源 `derive/render` 比较字节一致。
- R2-02 仍为既有 p3：title 参与 `content_digest`，正文与 rev17 快照目前一致。应在下次合法升版时修正，本轮不原地修改。

```json
{
  "conclusion": "pass-with-notes",
  "summary": "R2-01 已修复，可关闭；未发现新增 p0/p1/p2，既有 title 残留继续按 p3 留待合法升版。",
  "issues": [
    {
      "id": "R3-01",
      "severity": "p3",
      "target": "arch/ARCH-0001.md:538",
      "note": "沿用 R2-02，非新增：title 残留 rev15/PRD rev29。src/codist/arch_schema.py:294 的 content_digest 仅排除 confirmation，title 参与摘要；实测改 title 会改变摘要。最小修法是在下一次合法升版注册时同步修正标题，本轮保留。"
    }
  ]
}
```

结论：**pass-with-notes；本轮新增 p0/p1/p2 = 0/0/0；R2-01 已关闭。**