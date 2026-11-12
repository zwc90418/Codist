# 第三轮评审（复审）：R2-01 修复后确认清零

你是独立评审者。工作目录 `F:\codist`（仓库根）。前两轮：
`dispatch/PIN-REV31/codex-r1.md`（pass-with-notes，0 条）、
`dispatch/PIN-REV31/codex-r2.md`（fail，p2 一条 R2-01：辅助脚本写死机器路径；p3 一条 R2-02：ARCH title 残留）。

## 本轮只做两件事

1. **复核 R2-01 是否真的修好**：四个脚本
   `dispatch/PIN-REV31/{arch_placeholder,ms_placeholder,assert_scope,tail}.py`
   现在是否都从 `pathlib.Path(__file__).resolve().parents[2]` 推导仓库根、没有任何
   `F:\codist` / 盘符 / 用户名之类的机器路径；`--root` 是否真的能覆盖；`--dry-run` 是否真的
   只读不写。证据：`git status --porcelain --untracked-files=all` 在这四个脚本上没有新增改动；
   占位文件未被重写（`reviews/ARCH-0001.rev17.placeholder.json`、
   `reviews/MILESTONES.rev22.placeholder.json` 的 `artifact.hash` 仍分别等于
   `aa524085…a77c` 与 `14577f45…e3df`）。
   若还有残留机器路径或 dry-run 仍会写盘，判 p1/p2 并给最小修法。
2. **确认没有新的 p0/p1/p2**：pin、占位、影响面记录、账本事件（seq234/235）、
   `docs/PROGRESS.md` / `docs/plan.milestones.json` 派生一致性，与前两轮结论一致即可，
   不需要重新论证，只要指出有没有**新**问题。
   R2-02（ARCH title 残留 rev15/PRD rev29）已知且定为 p3：本轮**不修**，因为 title 参与
   `content_digest`，原地改会让已注册 rev17 的内容与快照/hash 不一致；留给下一次合法升版。
   请确认这个处置仍然成立（若你认为它必须本轮修，说明为什么并给证据）。

## 边界

- **不要运行全量测试套件**；只读命令（`py -m codist.* check/status`、`git diff/status`）可以跑。
- 不要改任何文件、不要写账本、不要 git 提交。
- 判级：p0/p1 阻塞，p2 收口债，p3 只记录。**本轮要求 p0/p1/p2 清零**。

## 产出

写进 `dispatch/PIN-REV31/codex-r3.md`（沙箱若不允许写，就把全文作为最终回复，并注明「未落盘」）：

```json
{"conclusion": "pass | pass-with-notes | fail",
 "summary": "一句话",
 "issues": [{"id": "R3-01", "severity": "p0|p1|p2|p3", "target": "文件:行号", "note": "问题 + 证据 + 最小修法"}]}
```

结束回一句：结论 + 本轮新增 p0/p1/p2 计数 + R2-01 是否关闭。
