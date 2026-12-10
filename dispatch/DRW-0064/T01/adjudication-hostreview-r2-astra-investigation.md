# DRW-0064/T01 第二轮修复后正式复核裁决：转 codex astra 只读独立调查

## 结论

零改动官方复核派工 `D-074999d440734cb1879750ee99ad289c` / run `e50fd880c2ef44d2982462b03c9b8868` 已在 seq 2135 以 `propose_pending` 结束。正式 HostReview 已完成并通过 `codist.review check`，报告 `reviews/D-074999d440734cb1879750ee99ad289c.json` 结论为 **fail（P0=0、P1=3、P2=3、P3=0）**。

上一轮 F-01–F-04 与旧六项均未复发，但出现 6 条新 finding。按操作员既定规则，**停止盲补，不自行开第三轮修复**；批准转入 `codex / gpt-6.2-astra / xhigh / 只读` 独立调查。本裁决不是受理，不授权生产修改、T02、P2 豁免或 REQ/AC 变更。

## 授权与身份

- 操作员原话：`直接A，如果修了以后再有其他新问题问题或者不收敛，换一个调查worker，codex astra再次调查`。
- `capability_ref = operator@2026-12-09T18:36:40+08:00:t01-second-bounded-repair#DRW-0064/T01`。
- 唤醒包 SHA-256：`34a89f164656a4f9e483e65d190375a556cac1f091ffe68a372f22c2aaa47419`，已校验后归档为 `run/supervisor/wake_packet.handled-20261209T133600Z.json`。
- 终态信封：`run/inbox/e50fd880c2ef44d2982462b03c9b8868.done.json`，SHA-256 `586c34df1f67271f606b7823332482e33c4f218dd5d8561b560272946d77190f`。
- 终态提案：`terminal:9e37fb621c47499217a83a8dfa1d42a0c31e42267eff95cf033d6c91fe78fdd6`。
- 正式报告 SHA-256：`941b3c3b5985d6483fab550b14a1824d781d4b52a2f402003a2acb9b92512284`；`review check` 退出 0。
- 督导裁决：`terminal_resume(continue)`，seq **2136**，`allowed=true`；请求文件 `resume-request-hostreview-r2-astra-investigation.json`。

## 待调查 finding

| ID | 级别 | 定位 | 问题 |
|---|---|---|---|
| F-01 | P1 | `src/codist/closure.py:1147` | 收口重判从物理历史读取隐藏 `task.accepted`，并可能选择旧版 L1 策略；债务到期集合亦消费连续前缀外事件。 |
| F-02 | P1 | `src/codist/supervisor_adhoc.py:379` | adhoc 恢复按旧观测点选图，写入仅 `append_planned` 盖章，时钟回拨可重复追加同图激活。 |
| F-03 | P1 | `src/codist/submit.py:690` | `begin_code_review` 将物理全链直接交给 `register_code_review`，可依据截止点后可见的 `dispatch.ended` 登记评审。 |
| F-04 | P2 | `src/codist/review.py:1649` | `review waive` 用 `args.at or None` 将显式空 `--at` 视为未传入。 |
| F-05 | P2 | `drawings/DRW-0064.md:105` | C-01 实施前红测原件跨机缺件；当前证据仅能证明现行绿测，不能伪造历史红证。 |
| F-06 | P2 | `src/codist/activation.py:156` | 绘图激活模块承担 adhoc 工作区基线、保护制品指纹与行级写权解析，并依赖 `supervisor_loop._is_link`，存在 R16 职责归属问题。 |

## 调查任务与边界

调查必须回答：

1. 逐条判定 6 条 finding 的真伪、严重度与最小触发序列；误报须给出可复核反证。
2. 找出共同根因与门禁漏检机制，解释为何两轮点状修复后仍出现新入口问题。
3. 给出文件级修复方案 A/B（代价、风险、影响面、行数预算、是否越出 T01 声明写集、是否触及四禁区）。
4. 给出能证明收敛的测试矩阵与验收标准，尤其覆盖隐藏事实只能否决不能解阻、同锁可见前缀、同键幂等、显式空参数与历史证据诚信。
5. 对 F-05 明确哪些历史证据可合法找回、哪些只能记录缺件或走正式证据豁免；不得建议伪造退出码或回填历史。
6. 对 F-06 评估职责迁移是否会引入循环依赖、架构升版或新模块登记。

调查只读：不改源码、测试、账本、注册表、图纸、正式报告、配置或 Git；不跑测试套件，不起嵌套 worker/reviewer，不推进 T02。

## 派发方式与留痕

官方 `supervisor adhoc run --readonly` 当前只能从 `.codist/agents.json` 的 `worker.requirements/arch/management/code` 选组；这些组首 selection 为 agy、后备为 codex sol，无法合法选择操作员指定的 codex astra。为不改动真实施工通道梯子、不污染其他 worker 角色，本次按督导篇 §3 的降级派工口径，以受管后台任务直接运行 `codex exec --model gpt-6.2-astra -c model_reasoning_effort="xhigh" -s read-only`。

- 提示词：`dispatch/M10/investigation-t01-hostreview-r2-prompt.md`。
- 调查产出：`dispatch/M10/investigation-t01-hostreview-r2.md`。
- 原始 stdout/stderr：`run/t01-astra-investigation-r2-20261209/`。
- 开始、结束、退出码、提示词 SHA-256 与产出 SHA-256 在完成后补入 `dispatch/M10/status.md` 和问题记录。

## 后续

调查结果回来后，由督导结合当前代码、契约、证据链与修复成本裁决；不得把调查建议当命令直接照办。若方案仍需第三轮修复或触及四禁区，先按授权边界处理，不盲目派工。T01 仍未受理；PR #6 不合并；T02 未授权。
