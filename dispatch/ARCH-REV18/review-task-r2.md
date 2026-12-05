# ARCH-0001 rev18 复审（r2）

你是独立评审者，只读。**不要跑测试套件**（会挂死），不要修改任何文件，不要相信被评者的自述；
事实以仓库文件与命令输出为准。这是对 r1 的复审，r1 落盘在 `dispatch/ARCH-REV18/codex-r1.md`。

## 被评对象与范围

`arch/ARCH-0001.md`（rev18，`codist/arch@3`）的定稿文本。范围仍是：PRD pin rev32、
3 个新组件、8 个 M7 规划模块、ADR-017；不写实现、不注册、不 Git。
上游见 `prd/PRD-0001.md` 的 `codist-prd`（rev32）与 `reqdiscuss/codist/2026-11-15-m7-worker.md` #01–#15。

## r1 的 4 条 P2 与声称的修法（逐条核对是否真改掉）

1. **事件版本规则冲突**：§7.1 现在是否明确——`dispatch.started` / `dispatch.deferred` 是
   **新事件类型**（各自 payload schema，不升信封 `v`）；`requested` / `ended` 只加**可选**字段；
   `stage` 等“必填”是**派发门的门规则**而不是 payload 必填，旧两事件记录仍可原样回放；
   要改成 payload 必填必须按 §7 升 `v` + upcast？`runner.vendor` 是否仍保留、没有改名成 `provider`？
2. **现状声明错误**：§7.1 尾注与 D-M7-5 是否改成“`ledger_core` 已有 `requested`/`ended`，
   尚未加入的是 `started`/`deferred`/`drawing.activated`，且 `ended` 的 started 前置校验未实现”？
   与 `src/codist/ledger_core.py` 的事件闭集/能力表逐条对照（只读，不必跑测试）。
3. **到期矛盾**：D-M7-5 与 S7-2 是否已经统一？即：`started` 的事件类型与派发门校验归 M7、
   tick/退避 fold 归 M8，两处文字不再互相矛盾。
4. **提前宣称验证**：顶部证据段是否只写**已存在**的 `run/*.out`，并明确 `05` 只作参考、
   不写成“套件通过”；是否不再声称 `report.md` 已经存在。

## 同时复核（r1 已通过的三点，别回退）

- REQ-140…152 各恰好归一个组件；既有 9 对双挂与 14 条未承载 REQ 仍被登记为债（D-M7-8/9）。
- 8 个规划模块只出现在目标态与债表，`current_state` 未加证据，§9.1 未写成已还。
- ADR-017 五段齐全且可证伪；机器块 `revision=18`、PRD pin 全哈希、新组件顺序、
  8 个模块的 component/layer 合法；既有字段与旧小节未被删改。

## 输出格式（必须）

先给一句话结论（`pass` 或 `fail`），再给 findings 表：

| 级别 | 位置 | 问题 | 为什么（可核事实） | 建议改法 |
|---|---|---|---|---|

最后单独一行逐字写计数：

```
计数：P0=<n> P1=<n> P2=<n> P3=<n>
```

P0/P1/P2 必须本轮改掉，不许用“已知边界/后续再说”绕过；只报告**当前文本**里还能核到的问题，
不要重复 r1 已关闭的建议。若认为没有 P0/P1/P2，就写 0 并给 `pass`。
