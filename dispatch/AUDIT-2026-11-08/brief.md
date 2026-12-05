# 审查任务：这套链为什么还不能"用"

## 背景（先读这段，再看仓库）

`codist` 是一条**施工链工具**：需求讨论 → PRD → 架构 → 里程碑 → 施工图纸 → 账本 → 派工 → 评审。
它服务任意主项目；它自己也是一份 Python ≥3.12 纯标准库的项目，仓库在 `<tool-repo>`（**只读**，不要改）。

刚做了一次冷启动实验（run2）：一个不知情的施工 agent，只拿 27 份需求讨论文档 + 一个 skill，
从空目录自己 `init`，走完 PRD → 架构 → 里程碑 → 第一张图纸，**四件产物全部注册成功**，
全程没有人工口授设计；门禁调用 40 次、打回 6 次。

然后换一轮做"独立评审"，结论是 **PRD 不通过、图纸 fail**（11 组未解决项）。
图纸评审意见见 `<sandbox>\docs\drawing-opinion.md`，PRD 评审记录见
`<sandbox>\reviews\PRD-0001.rev1.review.json`。

## 要回答的问题

**除了下面已知的 6 条，还有什么真实存在于工具里的问题，会让这套链"过得了门禁但用不起来"？**

已知（不要只是复述；可以验证、驳回、或说明影响面）：
- K1 统一入口 `codist <子命令>` 只转发 14 个模块，`review_placeholder`、`closure`、`dispatch`、`note`、`evaluate` 等没进；agent 只能回退 `python -m codist.<module>`。
- K2 `codist.sources` 把"制品有问题"（如 `E_BLOCK_MISSING`）也退 3，而文档里 3 = 用法错误。
- K3 图纸可以声明 `-m codist.xxx` 入口却没有任何任务/模块交付它，门禁全绿（评审 DR-01）。
- K4 `drawing_selfproof.RUNNER_WHITELIST = {"unittest"}`：用 pytest 的步骤一律 `E_STEP_CMD_UNRESOLVED`。
- K5 `codist doctor` 在施工项目里因 `repository: src/` 退 2（M5 说好要修，没修）。
- K6 评审机器化整段推到 M6：作者用一个"占位"就能让图纸注册，评审是事后补的。

## 材料

| 东西 | 位置 |
|---|---|
| 工具源码（合同、校验器、schema） | `<tool-repo>\src\codist\*.py` |
| 工具文档（错误码与判据） | `<tool-repo>\docs\DRAWING-CODES.md`、`<tool-repo>\ARCH-0001.md` |
| run2 产物（PRD/ARCH/图纸/评审/日志） | `<sandbox>\`（`prd/ arch/ drawings/ reviews/ docs/ run/`） |
| run2 每轮终答 | `<sandbox>\run\0X-*.out.md` |
| run2 门禁原始计量 | `<sandbox>\run\gates.log` |
| run1（上一次实验，被同一方法判 fail） | `<run1-archive>\`（含 `RUN-REPORT.md`） |

## 判定口径（很重要）

- "能用"的定义：一个不知情的人/agent 拿这套链，**不读工具源码、不看本仓文档**，只靠 skill 与错误提示，
  能把需求走到"可施工且经得起独立评审"的图纸。只要有一类错误必须靠读源码才能避开，就算不可用。
- 只报**工具**问题。需求记录本身的缺口（例如"只用标准库"这条约束 27 份讨论里根本没有）单独标出来，不要和工具缺陷混在一起。
- **不要相信产物里的自证**。产物作者可能与你在同一侧，它写的"已授权/已核对/合规"要自己去核。

## 证据规则

每条发现必须给：`文件:行` 或 `命令 + 输出摘录`。给不出证据的降到"观察"并标低置信度。
允许跑只读命令（设 `$env:PYTHONPATH='<tool-repo>\src'`，例子：
`py -3 -m codist drawing check <sandbox>\drawings\DRW-0001.md --stage list`）。
**禁止**任何写操作：不改 `<tool-repo>`、不改 `<sandbox>`、不写账本、不建会话。

## 输出格式

最多 8 条，按"挡不挡能用"排序。每条：

```
### <编号> <一句话标题>   [P0|P1|P2] 置信度=<高|中|低>
- 证据：<file:line 或 命令与输出>
- 为什么挡"能用"：<一两句，说清哪类用户会踩到>
- 修法方向：<一句话，不要写实现>
```

最后加一段「如果不修，最先崩的是哪一步」。