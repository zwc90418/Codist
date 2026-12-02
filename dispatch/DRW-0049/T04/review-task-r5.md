# 独立评审：DRW-0049 / T04 rev14（AC-210/c5 的两个生产面）

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要改任何文件，不要写账本。

## 受审对象

- 图纸：`drawings/DRW-0049.md`（**rev14**，`drawing_hash` `ed813d120c7719a4bb4ddbcac5fc3428bcac0dce386e1625ea5ceeb9d3a5a056`）中 `task_id == "T04"` 的任务块、`AC-210` 的 wiring/authority、以及 `## rev14 变更说明` 小节。
- 回执：`dispatch/DRW-0049/T04/report-r4.md`（本轮）、`report-r3.md`（上一轮，含分层的两次停工与裁定）。
- 需求原文：`prd/PRD-0001.md` 的 `REQ-184`、`AC-210`。**以 AC-210 的文本为准**，不要用回执的自我描述当判据。

## 本任务的边界（评审判定要用）

T04 只交付 **AC-210/c5** 依赖的两个生产面：

1. `arch headroom` 只读子命令（逐文件 `splitlines()` 实测 + 生效 `arch.line_limit` + 超限文件剩余额度）；
2. `arch.module.provisional` 事件（闭集、形状、深校验、追加时校验、回读时校验）。

AC-210 其余六条 case 由 T03 的正式用例证明，**不要**因为本任务没有覆盖 c1–c4/c6/c7 就扣分。

## 必须逐条核的判据

1. **唯一判定**：`src/codist/ledger_core.py` 的 `provisional_layer_violations` 是否是"模块能不能挂到该层"的唯一权威；`src/codist/ledger_store.py`（追加）与 `src/codist/ratchet_inputs.py`（回读）是否**直接调用**它，而不是各写一份判据。
2. **薄委派不是第二份实现**：`src/codist/arch_headroom.py:validate_provisional_layer` 只做委派（签名、`HeadroomError` 文案与 `fix` 不变）；`tests/test_m10_provisional.py` 是否真的断言"同输入同结论 + 实际调用领域函数"。
3. **分层**：`ledger_store`、`ratchet_inputs` 都是 io，是否**没有**依赖 service（`arch_headroom`）或产生环。用静态导入图核对，不要只看注释。
4. **两条反例**：未知层被拒、已在正式 ARCH 登记的模块被拒；以及"绕过追加直接写进账本文件的坏事件在回读时被拒"。
5. **快照可信**：追加路径是否用**事件钉住并核验哈希**的已注册 ARCH 快照取 `layers`/`modules`，而不是读工作区正文（工作区可被改）。
6. **闭集与权限**：`arch.module.provisional` 只许 `supervisor` 写；payload 形状（必填/未知键/空串）是否真的拒；`tests/test_arch_schema_versions.py`（46 类，逐类点名）与 `tests/test_ledger_core_closure.py`（历史差集等值）是否**保住了断言强度**（有没有改成 `>=`、`in`、删断言）。
7. **不改禁区**：层白名单、层间边、ADRs、技术选型有没有被动过（`arch/ARCH-0001.md` rev55→rev56 的差异应当只有 `revision`、棘轮快照与 markdown 说明）。
8. **干跑/证据是否可复核**：回执里每条命令的退出码能否与代码行为对上；有没有"没跑却写成跑了"的迹象。

## 输出格式

按 P0/P1/P2/P3 分组，每条给：**对象（文件:行 或 图纸路径）** + **规则（引用 AC-210/REQ-184 原文或图纸声明）** + **可执行的修法**。没有发现就写"无"，不要凑条目。

**已披露且不算缺陷的边界**（不要重复报告，除非给出可利用的反例）：

- 分配事件无法绑定"可信的预测量收据"，回放用 `min(from, 实测)`/`min(limit, 生效行限)`；
- 11 条历史分配事件没有 `limit` 字段，走回退；
- 逐笔拆分债的记账推迟到收口；
- 四条历史测试在 rev10 授权下被重写，新语义是"只有已注册基线才豁免"。
