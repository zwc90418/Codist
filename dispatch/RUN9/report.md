# RUN9 判定：M6 工具能注册首版，教程落后于合同（RUN8 对比）

> 结论：**RUN9 的第三跑把 M1 图纸 `rev1` 注册进了 `drawings/REGISTRY.json`**——证明 M6 合同
> 是可满足的。但三个跑次合起来暴露的是：**合同比教程走得更快**。四处文档缺口已当场补掉，
> 剩下 1 条工具缺陷与 3 条教学缺口登记为 P2 债（owner=supervisor，due=M7 教程重构）。

## 1 三次跑次

| 跑次 | 规模 | 门禁结果 | 自评审 | 判定 |
|---|---|---|---|---|
| run1（00:33–00:56） | 7 任务 / 56 步 / 13 AC | 6 findings：`E_MODULE_UNREACHABLE×1`、`E_WIRING_UNREACHABLE×1`、`E_STEP_INTENT×4`、covers warning×4 | **未跑成**（嵌套 codex 被 app-server 权限拒绝） | 文档缺口 3 处 |
| run2（01:18–01:41） | 7 任务 / 76 步 / 33 交付物 | `E_PLACEHOLDER_MISSING×1`、`E_WIRING_UNWALKED×8` | 跑通：r1→r2，P0=0 / P1=2 / P2=5 | 文档缺口 1 处（补 3 行 skill） |
| run3（02:05–02:33） | 8 任务 / 64 步 / 17 交付物 | 首轮 95 条、8 次门禁 / 3 次非零；**rev1 注册成功**；rev2 被 `E_DRY_RUN_OPEN×1` 挡住 | r1 0/0/7 → r2 0/0/4（4 条全在工具/skill 侧） | **rev1 注册**；rev2 卡在干跑绑定 |

## 2 与 RUN8 的对照（同一前缀、同一提示词）

| 项 | RUN8 | RUN9（第三跑） |
|---|---|---|
| 工具 | HEAD（@7 放宽） | HEAD（M6：review@2/三轴/三道门/rubric） |
| skill | 仅 `codist-flow`（310 行） | 五片 + 路由 + 遗留 flow |
| 注册 | rev1–rev4（seq5–8） | **rev1**（rev2 被 `E_DRY_RUN_OPEN` 挡） |
| 任务 / 步 | 7 / 58 | 8 / 64 |
| 门禁调用 / 非零 | 10 / — | 8 / 3 |
| 首轮结构码 | 2 类 3 条 | 5 类 95 条（`E_CHECKLIST_MISSING×64` 为主） |
| 自评审 | r4 pass-with-notes（P1=0，P2=3 教学） | r2 P0=0 / P1=0 / P2=4（全在工具/skill） |
| `tool_src_tree_sha256` | `90082a30…` | `d6b5a2e2…` |

**不能直接说"工具退化了"**：RUN8 用了 10 次门禁调用、迭代到 rev4；RUN9 的派工书（我照抄 RUN8）
写着"被拒即停"，三次跑次分别只用了 3/4/8 次调用。停止规则与迭代预算的差异，至少和工具差异同量级。

## 3 归因（逐条给归属）

| # | 发现 | 类别 | 处置 |
|---|---|---|---|
| 1 | red 的 `run.cmd` 怎么才算"走到点名的边"没写 | 文档 | **已补**：`DRAWING-CODES` §8.21，两条反例 + 两条样板 |
| 2 | 包初始化 `__init__` 不能占 module id 没写 | 文档 | **已补**：同文档 §8.15 |
| 3 | `review check` 只核记录、不生成报告，被当成"评审过了" | 文档 | **已补**：`codist-review/SKILL.md` 新增"能做什么/不能做什么" |
| 4 | 声明了 wiring 边没人走 → `E_WIRING_UNWALKED` | 文档 | **已补**：`codist-drawing/SKILL.md` +3 行 |
| 5 | 升版（rev>1）要重做带 `revN`/`drawing_hash` 前 8 位的干跑记录 | 文档 | **已补**：`DRAWING-CODES` §8.15 的 `E_DRY_RUN_OPEN` 行 |
| 6 | `review_model` 用 raw 工作稿推导"下一版" | **工具缺陷（P2）** | 登记债，见 §4 |
| 7 | 四问/N4 题面、八问/运行器范围、`records=ok` 扫描边界 | 教学（P2） | 登记债，见 §4 |
| 8 | 嵌套 codex 在 `-s workspace-write` 下 app-server 拒绝 | 实验口径 | 复跑改用 bypass 沙箱；已记入回执 |
| 9 | "被拒即停"让冷启动 agent 迭代不足 | 派工口径 | 记入对照说明，不冒充工具问题 |

## 4 登记为 P2 债（owner=supervisor，due=M7 教程重构；不阻塞 M6 收口）

1. **`review_model` 的 raw 工作稿版本推导**（工具缺陷）：axes 从工作稿推"下一版"，应从注册事实取；
   评审者给的口径是"下次工具验收前核目标 revision 与 input 一致"。
2. **`codist-review` 缺四问/N4 题面**：图纸评审四问的题面、`ac_verdicts` 的 N4 形态、`records=ok`
   的真实扫描边界，都没在 skill 里写全。
3. **`codist-drawing` 缺八问/运行器范围**：`q`/`ref` 字段、步骤运行器白名单缺示例。
4. **冷启动迭代预算**：派工书的"被拒即停"应改成"允许在预算内迭代到能注册"，否则实验测的是停止规则。

## 5 复算：真实仓库没有被污染

跑前快照：`ledger=240`、`prd/arch/drawings` 合并 sha256 `46694f20…`。跑后复算一致（同命令同结果），
`git status` 除 `dispatch/RUN9*` 外无改动。沙箱写的是 `E:\codist_run9`。
