# 交接：DRW-0001 rev21（M1 第一张图）

> 给下一个会话（派工方）。上一版交接是 `docs/HANDOFF-REV18.md`；本版只写差异与现在能派什么。
> **结论先行**：T01 可以派（r3 的两个硬阻断已处置）；T06 要等 T01 与 T04 收口；T07 要等 T01 收口。
> 三路评审里 claude 那一路本轮无输出（第三次），codex 与一个独立会话两路都用上了。

## 1. 四个事实

| 对象 | 版本 | 哈希 | 账本 |
|---|---|---|---|
| PRD | rev8（55 REQ / 71 AC） | `38f4e15cec7505876f3051e16eae72594a5c0ad18ddfad6a2717b60549aeed9e` | seq 35 |
| 里程碑 | 6 个 / 55 条（M1 30 条） | — | seq 36 |
| 图纸 | rev21（7 任务 / 11 模块 / 9 入口 / 24 接线） | `9b893d82ef2d491104d3354ab516af5d0d1b569b0c2321686a3cce7d5b7b85cb` | seq 38 |
| 测试 | 245 通过（`{python} -m unittest discover -s tests -t .`） | — | — |

`{python} -m codist.prd check prd/PRD-0001.md` 退出 0，19 条 warning 全是"验收命令指向还没交付的模块/测试"（REQ-53 允许）。

## 2. rev18 之后发生了什么

| 版本 | 事 |
|---|---|
| rev19 | T01 取得 `prd` 属主（旧夹具与新语义冲突，而它属于 `prd`）；新增 T06（消费者出口）、T07（DSH 通道）；重钉 PRD rev7 |
| rev20 | 处置两路评审：`plan` 补属主、`milestones` 出口改到 `confirm`、T02 收回越权、`ledger_codes` 补属主、T05 改前缀规则、T07 补离线密钥夹具；重钉 PRD rev8 |
| rev21 | 处置复审：越界规则按**符号**判（否则 `import_only` 作废）、`recover` 不再拒普通崩溃、W-22 改口、T02 的 C-02 动作收窄 |

处置清单逐条在 `dispatch/DRW-0001/dry-run.md`。

## 3. T01 的 r4 派工要说什么

- 合同变了：T01 现在 **14 项交付 / 13 步（C-00…C-12）**，新增 D-14（`prd check` 的拒绝出口 + 空账本夹具）、X-07、C-12。
- 权限变了：T01 的 `authority_of` 多了 `prd#main`、`prd#_full`、`ledger_codes#spec`；`import_only` 只剩 3 个 src 文件 + 1 个测试文件。
- r3 卡住的两条应当消失：C-08（旧夹具）与 C-12（半账本 → 退出 2 且首行 `E_SEGMENT_TAMPERED`）。
- r3 的实现没有留在仓库里（隔离副本），所以 r4 是**从零实现**，不是接着改。

派工包里必须给的三件：图纸 rev21 的 T01 段全文、`docs/DSH-BRIDGE.md`（如果由 agent 开新会话）、`{python} -m unittest discover -s tests -t .` 的基线 245 条。

## 4. 现在能派什么

| 任务 | 何时可派 | 前置 |
|---|---|---|
| T01 | 现在 | `prd_registered(PRD-0001,8)` |
| T02 | T01 accepted | 读面 + 能力表都是 T01 的交付，T02 只消费 |
| T04 | T01 accepted | 它是 `plan` 的出口与 `plan_model` 的属主 |
| T05 | T01 accepted | 正例就是 T01 那次 import 迁移 |
| T07 | T01 accepted | 只依赖 T01，不依赖账本语义 |
| T06 | T01 与 T04 accepted | `test_cli_exit` 要同时看见四个消费者 |
| T03 | 其余全部 accepted | 收口 |

## 5. 三个已知缺口（不要假装它们被机器判住了）

1. **REQ-43 的关系检查与 REQ-44 的干跑门禁没实现**：`E_MODULE_UNREACHABLE`、`E_ENTRY_CREATED_TWICE`、`E_STEP_USES_LATER_ENTRYPOINT`、`E_DRY_RUN_*` 都不在码表里。rev21 按这三条规则**手工自检过**（脚本在仓库外的 `codist-dryrun/rev20_audit.py`），但 AC-59/AC-60 仍只能靠评审与人。
2. **`tests/test_ledger_codes.py`（T01 的 D-10）与 `tests/test_cli_exit.py`（T06 的 D-02）都还没有收据步骤**：前者挂在 W-23 的 e2e、后者挂在 T06 的 C-03，但都不在 T01 的 `done_when.evidence` 里。派工时按 D-10 / D-02 的 shape 验，不要只跑 evidence。
3. **`milestones confirm` 目前先写 `docs/plan.milestones.json` 再 append**：T06 的 D-01 要求它改成先过读取面再落盘，这条是对现有代码的行为改动，不是加一个 except 就完。

## 6. 评审记录

| 轮 | 方式 | 结果 |
|---|---|---|
| rev19 → rev20 | codex + 独立会话（claude 无输出） | 10 条，全部处置 |
| rev20 → rev21 | codex | 4 条，全部处置 |
| rev21 | 独立会话（进行中/未回） | — |

原文：仓库外的 `codist-dryrun/review13-codex.md`、`review14-codex.md`。
