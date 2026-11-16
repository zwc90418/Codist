# DRW-0021 rev1 自评审（第一轮）

你是只读评审者。请评审 **F:\codist\drawings\DRW-0021.md**（rev1，`codist/drawing@7`，milestone M7），
只回答下面的问题，给 P0/P1/P2/P3 findings。**不要跑测试套件、不要写文件、不要改图纸。**

## 必读事实（都已在仓库里）

- `drawings/DRW-0021.md`：被评对象（正文 + 一个 `codist-drawing` 机器块）。
- `drawings/DRW-0016.md`：`@7` 结构样例（字段形状、entrypoints/wiring/handover/confirmation）。
- `docs/DRAWING-CODES.md`：`@7` 必有字段、交付物 `produces` 的 ref 语法、`traces` 覆盖、
  `E_ARCH_MODULE_UNKNOWN`、`E_IMPACT_HOLD`、`E_AC_CASE_UNPROVEN`、`E_ARTIFACT_UNUSED`、
  `E_STEP_INTENT` 等规则。
- `prd/PRD-0001.md` 的 `codist-prd` 块：REQ-142/143/144/145/150/152 与 AC-167/168/169/170/175/177。
- `arch/ARCH-0001.md`（rev18）：组件 `agent-channels` / `submit-gate`，规划模块
  `channel_probe` / `submit` / `activation` / `dry_run` / `teaching`，§2.3、§7.1、ADR-017、§9.1 债表。
- `reqdiscuss/codist/2026-11-15-m7-worker.md#05/#06/#07/#08/#13/#14`。
- `dispatch/DRW-0020/prompt.md`：同批另一张图（worker 运行时基础）的 scope。

## 请逐项回答

1. **任务边界与覆盖**：6 条 REQ / 6 条 AC（36 个 case）是否都被认领；有没有顺手带上
   DRW-0020 的 REQ-140/141/146/147/148/149/151 或它们的 AC；T06 作为 `integration`
   只做回归锚（AC-170/AC-175）是否会与 T01/T03 的认领冲突。
2. **判据可执行性**：每步的 `run.cmd` 能否真红/真绿（red 用 unittest 类命令、`expect_exit: 1`；
   green 的 `expect` 是否落到可观察 token）；16 条 wiring 的 `negative` 是否真的会拒绝，
   `error_code` 与 `negative_case` 的对应是否诚实（注意 M7 新码尚未登记）。
3. **traces 漏挂 / 多挂**：逐任务检查 `traces.req_refs` / `ac_refs` 与 `scope` 的一致性，
   以及 `deliverables[].req_refs` 是否覆盖到每条 traced REQ。
4. **模块与层**：`architecture.modules` 的 10 个 id 是否都在 ARCH rev18 的 `modules` 里；
   层是否只用 ARCH 声明的层；`handover` 与 `depends_on` 是否自洽。
5. **与 PRD rev32 / ARCH rev18 的口径冲突**：阶段序列、提交门只关制品类、review type 匹配、
   激活幂等键、干跑豁免、教学门适用范围（M7 起），逐条对照是否写错或写漏。
6. **与 DRW-0020 的跨图依赖**：`codist/worker-receipt@1`、三事件生命周期、类型映射三块是否
   写清；用 `package_installed(codist.worker_*)` 表达跨图前置是否可接受（理由见 §3 与 §7）。
7. **可实施性**：施工 worker 能否只按本图就写出实现与测试；有没有「图纸说了但判据没落地」的段落。

## 已知且不在评审范围（不要当 finding）

- `drawing check` 目前非 0 的三组 finding 是**上游缺失**，已写进 §7 与 `blocked.md`：
  缺 `reviews/DRW-0021.rev1.placeholder.json`、缺 `arch/impacts/PRD-0001.rev32__ARCH-0001.rev18.json`、
  以及 `prd_revision.review_gate` 读不了 `@2` 的 `reviews/PRD-0001.rev32.review.json`。
- `W_ARTIFACT_UNUSED_EXEMPT` / `W_ORDER_DECLARED_ONLY` 是 warning，理由已在 §6。

## 输出格式

按 P0 / P1 / P2 / P3 分组，每条形如：

`P1 | 位置（task/step/deliverable/wiring 字段路径）| 问题一句话 | 为什么违反合同 | 建议改法`

最后一行写：`结论：pass / pass-with-notes / fail（P0=x P1=y P2=z P3=w）`。
