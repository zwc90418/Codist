# DRW-0021 rev1 复审（第三轮）

第二轮（`dispatch/DRW-0021/codex-r2.md`）判 fail（P0=0 P1=2 P2=2 P3=1）。本轮又只改图纸，请复核：

- **P1-1（W-06）**：`negative.expect_exit` 已是 `2`；`negative_case` 写明退出码来自工具的参数校验
  （E_FIELD_MISSING），不走 argparse 用法错误路径。
- **P1-2（W-14）**：不再拿「旧版激活 / 未激活」冒充 `E_CAPABILITY`。W-14 的负例改为非督导角色
  借派工路径取激活能力（能力表拒绝，E_CAPABILITY，与 W-13 共用同一条命令并已标注）；
  AC-175/c1 的 `E_DRAWING_NOT_ACTIVE` 原义留在 T03 的 X-01 与 §7.1。
- **P2-1（教学门首次基线）**：T05 D-01 的材料形状改成
  `{run_id,wall_hits,baseline,previous_run?,previous_hits?}`：首次（M7）以冷启动复跑建基线、
  `previous_*` 允许缺席；后续（baseline=false）缺 `previous_run/previous_hits` 即拒。
  X-01 与 `done_when.fail` 同步；Teaching 类另补两条接缝测试。
- **P2-2（与 REQ-19 同一实现）**：T01 新增 D-05 `src/codist/review_channel.py` 的调用适配交付，
  Channels 类补一条接缝测试（评审入口与 worker 入口对同一配置调用同一 probe、得到同一 group_id）。
- **P3-1**：正文 §3 改为「`drawing.activated` 由 T03 登记、T06 只做回归」；§6 改为 T06 只有一个
  自有符号；T06 的收据形状改为十个回归步骤；T06 的 title 改名。

仍是已知上游阻塞、不算 finding（已写 §7 与 `blocked.md`）：`reviews/DRW-0021.rev1.placeholder.json`
缺失、`arch/impacts/…rev32__…rev18.json` 缺失、`prd_revision.review_gate` 读不了 `@2` 的 PRD 记录。

请按第一轮格式输出（`P? | 位置 | 问题 | 为什么 | 建议`），最后给结论与 P0–P3 计数。若只剩
P3 或没有 block 级问题，也请给出 pass / pass-with-notes 的明确结论。
