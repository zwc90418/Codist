# 独立评审（第六轮）：T04 rev15 是否堵住了两条越权路径

你是独立评审者，只读。**不要跑测试套件**（会挂死），不改文件，不写账本。

## 受审对象

- 图纸 `drawings/DRW-0049.md`（**rev15**，`drawing_hash` 见 `## rev15 变更说明` 前的确认块）中 T04 的任务块、`EP-03`/`EP-04`、`W-11`/`W-12`。
- 上一轮你的结论：`dispatch/DRW-0049/T04/astra-r5.md`（P1-a 连续换层、P1-b 旧注册重放、P2 `remaining` 语义）。
- 本轮回执：`dispatch/DRW-0049/T04/report-r5.md`。
- 需求原文：`prd/PRD-0001.md` 的 `REQ-184`、`AC-210`（**以原文为准**，不要用回执自述当判据）。

## 必须自己动手验的四件事（允许写临时目录下的探针，不许改仓库）

1. **连续换层**：在内存/临时根里，用真实 rev56 快照依次提交同一新模块 `domain`、再 `io`，追问：第二条 `arch.module.provisional` 在**追加时**是否被拒？把它手工写进账本文件后，**回读**是否也拒？两条路径是否都走 `ledger_core.provisional_module_layers` 这一份投影（不是各写一份）？
2. **旧注册重放**：构造 `rev53 → rev56 → 重复 rev53` 事件顺序，追问：追加与回读是否都按**截止当前 seq 的最大 revision**（rev56）判定？「同 revision 不同 payload」是否被拒？「完全相同的重复」是否不移动首个注册 seq（否则会引入第二条时间线）？
3. **`remaining` 语义**：`arch headroom` 对 `ledger_core`（实测行数、锚点、有效分配）给出的 `remaining` 是否等于 `分配 to − 实测`（用尽为 0、无分配为 0、过期或撤销后为 0），`default_remaining` 是否单独表示常设 +50% 规则下的可申请额度？会不会把"用尽"报成 200？
4. **`E_CAPABILITY` 没被挪用**：层拒绝必须是 `E_LEDGER_SCHEMA`，权限拒绝仍是 `E_CAPABILITY`；`W-12` 的 `negative.error_code` 与真实行为一致。

## 另外要判的

- 两条新纯函数是否**真的纯**（无 I/O、无事件写入、无全局状态）；`ledger_store`（io）与 `ratchet_inputs`（io）是否都只调用它们，没有第二份投影。
- 有没有为了变绿而放宽判据：层白名单、`arch_ratchet.py`、`arch/**`、`AC-210` 用例名/数量、既有三条反例、"薄委派不是第二份实现"的断言。
- `tests/test_arch_schema_versions.py` 的注释是否已经不再自相矛盾（断言 46，注释是否写明 44→45 与 45→46 两步）；`tests/test_ledger_core_closure.py` 的历史差集是否仍等值。
- 行数额度：`ledger_core` 1104/1170、`ledger_shapes` 580/580、`arch` 180/400、`arch_headroom` 202/400、`ledger_store` 413/545、`ratchet_inputs` 335/400。

## 已披露、不要重复报的边界

- ARCH rev55/rev56 的 `confirmation.at`/`reason` 随版本变化（机器块里除 `revision` 外还改了确认元数据），已登记，不原地改快照；
- `tests/test_arch_register.py::test_unreadable_ledger_blocks_unregistered_arch` 的 `E_SAMPLE` 夹具失败是**既有缺陷**（DRW-0048/T03 的 `BLOCK_CODE_TABLE@1` 收紧了任务阻塞码，旧夹具未跟改），不在本任务写集内，已记待办；
- 分配事件没有"可信预测量收据"，回放用 `min(from, 实测)`/`min(limit, 生效行限)`；11 条历史分配无 `limit` 走回退；逐笔拆分债推迟到收口。

## 输出

P0/P1/P2/P3 分组，每条给 **对象（文件:行 或 图纸路径）+ 规则（引用 AC-210/REQ-184 原文或图纸声明）+ 可执行修法**；没有就写"无"，不要凑条目。最后给一句明确结论：**受理 / 暂不受理（列出阻塞项）**。
