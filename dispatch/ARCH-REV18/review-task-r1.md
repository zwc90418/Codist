# ARCH-0001 rev18 定稿评审（r1）

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要修改任何文件，不要相信被评者的自述；
所有事实以仓库里的文件与命令输出为准。

## 被评对象

- `arch/ARCH-0001.md`（rev18；机器块 `schema=codist/arch@3`，`revision=18`）。
- 上游：`prd/PRD-0001.md` 的 `codist-prd` 机器块（rev32，`prd_hash=ce1a577a…`），
  新增 REQ-140…152 与 AC-165…178。
- 讨论记录：`reqdiscuss/codist/2026-11-15-m7-worker.md` 锚点 #01–#15。
- 派工合同与流程规则：`docs/DISPATCH-TEMPLATE.md`、`AGENTS.md`。

## 本轮范围（只做这些，别要求实现）

rev18 只做三件事：① 把 `prd` pin 从 rev31 换到 rev32；② 保留既有 13 个组件不动，
新增 `worker-runtime` / `agent-channels` / `submit-gate` 三个组件并把 13 条新 REQ 各归一个组件；
③ 登记 8 个 M7 **规划**模块与 ADR-017。**不写实现、不注册、不 Git**。

## 五个判断点（逐条给结论）

1. **组件归属是否唯一**：REQ-140…152 是否每条恰好挂在一个组件上（`components[].req_refs`）？
   既有 9 对双挂 REQ（REQ-19/30/31/54/55/56/57/73/116）与 14 条未承载 REQ 是否被**如实登记为债**
   而不是被静默掩盖、也没有被本轮擅自改写？
2. **规划模块是否被误称已实现**：`modules[]` 新增的 8 个模块是否只出现在目标态表（§2.3）与
   债表（§9.1）里？`current_state` 是否**没有**为它们加任何证据？正文是否明确
   “`src/codist/` 当前不存在这些文件”？§9.1 是否逐条写了 owner 与到期、且没有写成已还？
3. **ADR-017 是否写清「stage 由工具给」**：`gap/options/decision/owner/revisit` 五段是否齐全？
   decision 是否明确三轴独立、stage 一律由工具给、worker 只校验、不符即
   `BLOCK_ROUTE_MISMATCH` 且不写 `dispatch.started`？revisit 是否可证伪？
4. **事件三件套与幂等键**：§7.1 的 `dispatch.requested` / `started` / `deferred` / `ended`
   形状是否自洽（`deferred` 无 started 且不计预算；**没有 started 的 ended 一律拒**；
   以 rev32 为界、更早两事件只回放不追溯）？`drawing.activated` 的 payload 与
   幂等键 `(id, rev)` 是否写清？`codist/worker-receipt@1` 的字段与落盘位置是否与 REQ-148 一致？
5. **债是否登记而非伪造**：8 个规划模块未实现、提交门/激活/教学门/探针未接线，是否都在 §9.1
   有 owner 与「M7/M8 收口前」到期口径？§13 的「rev18 没证」是否 ≥3 条且是实话，
   没有把测试夹具写成真实注册门、没有把事件形状写成已接线？

## 同时核对（有则列出，不要展开成实现要求）

- 机器块：`revision=18`；`prd={id:PRD-0001,rev:32,hash:ce1a577a…}`；`title` 是 rev18 口径；
  3 个新组件顺序在 `dispatch` 之后、`adapters` 之前；8 个新模块的 `component` 在 `components` 里、
  `layer` 在 `layers` 里；ADR 只追加 ADR-017、前 16 条未改。
- 只增不删：既有 13 个组件、既有模块、`layers`、`technology`、`build_buy`、`conflict_rule`、
  §1–§13 既有小节不被删除或改写语义；顶部 rev8 及更早的变更说明仍在。
- 正文与机器块一致：§2.1 的 3 行组件、§2.3 的 8 行模块、§9.1 的债、§12.2 的 S7-1…S7-6
  与 §13 的自评互相引用的编号（D-M7-*、S7-*）没有断链。

## 输出格式（必须）

先给一句话结论（`pass` 或 `fail`），再给 findings 表：

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

级别只用 `P0` / `P1` / `P2` / `P3`：P0/P1 阻塞定稿，P2 必须改，P3 记录即可。
**P0/P1/P2 不许用“已知边界”“后续里程碑再说”之类说法绕过**：本轮能改的文本必须本轮改。
最后单独一行逐字写计数，格式固定：

```
计数：P0=<n> P1=<n> P2=<n> P3=<n>
```

若你认为某条属于“评审者过严”，也照写 finding，但要在“建议改法”里写明为什么可以不改。
