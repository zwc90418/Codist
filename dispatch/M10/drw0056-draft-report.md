# DRW-0056 候选回执

**结论：候选及 12 条验收命令已写齐，架构检查 exit 0；图纸只读门禁 exit 2，仅余两项外部前置，未注册。** M10A 尚未收口，且 DRW-0056 rev1 没有评审记录或占位。下步由督导先确认 M10A 收口、按现行规则取得该候选的独立评审记录，再复跑只读门，最后按授权签名并正式注册。本班未消除或绕过任一门禁。

## 任务与取舍

| 任务 | AC / case | 明确不做及理由 |
| --- | --- | --- |
| T01 共享只读传输 | AC-233/c1–c4 的传输层：真实只读执行、仅探针和空答拒绝、回退记录 7/0、耗尽保留空退出码。 | 不在 T01 宣布四类注册已通过；文档执行在 T02，四类端到端在 T03。不改 code 三栏、适配器和既有 rubric。 |
| T02 文档执行与证据 | AC-234/c1–c4：本地范围和漏答、拒坏证据、delta 继承和等价 pin、分片全量重建与 64 KB。 | 不信模型 coverage、不截断大 PRD、不发布正式报告；最终消费及发布权留 T03。职责为 feature；机器块用现行 `codist/drawing@7` 接受的 `build`，该版本不接受 `feature`。 |
| T03 正式接线与退役 | AC-233/c1–c4 的 CLI→注册门；AC-235/c1–c4 的独立性、消费端复核、受信生效点和失败尝试隔离。 | 不改顶层 `exits[]` 的业务出口，不手造 `reviewers.json`，不追溯改写、不留只探针放行回退。 |

R-1～R-4 的执行面由三任务承接；R-5 评估器集成不影响本次注册，留原待办。既有 M6/M8 需求及授权流程不重开。12 个方法名、命令与期望退出码已由只读脚本逐条与 PRD rev52 交叉核对，写集与交付物也逐任务一致，脚本 exit 0。未运行尚待施工实现的行为测试。

## 实测门禁

- `py -X utf8 -m codist.drawing check drawings/DRW-0056.candidate.md --root . --stage list` → **exit 2**。最后只报 `E_MILESTONE_NOT_READY`（M10B 前置 M10A 未收口）和 `E_PLACEHOLDER_MISSING`（DRW-0056 rev1 无评审记录或占位）。
- `py -X utf8 -m codist.drawing check drawings/DRW-0056.candidate.md --root .` → **未执行，无退出码**。该命令默认 `full`，要求签名，成功会写注册产物和账本；与本班禁止注册、禁止写账本的约束冲突。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **exit 0**；输出 `arch.line_limit: 400`，仅有候选写入前也出现的 `W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated`。验证时以临时 Python 3.12 虚拟环境供 `py` 选择，并从工作树 `src` 加载模块，未改仓库配置。

## 行数、退役与未动项

- Python `splitlines()` 与 PowerShell `Get-Content.Count` 交叉复量：`src/codist/review.py` 2090 行（`arch/ratchet.json:146` 锚点 2090），T01 不改正文、T03 替换旧分支，全程净增 ≤0；`src/codist/review_channel.py` 1402 行（`arch/ratchet.json:150` 锚点 1402），迁出共享循环后净减 25–50 行，即 1352–1377 行。其他既有文件均不越原锚。
- `doc_review.py` 只承载文档执行、验证及收据，估算 200–320 行；`review_transport.py` 估算 70–100 行。两者都以生效通用行限 400 为硬顶，不新增越线或调整锚点；实际行数待施工复量。两模块先由督导走既有 provisional 机制，不直接改当前 ARCH。
- 回填与退役见 `drawings/DRW-0056.candidate.md:23`：只探针降为诊断；实现落地、登记并验收后切换，生效后缺证重审，生效前历史不回填。
- 本班仅新增候选与本回执。不改 `src/`、`tests/`、PRD、ARCH、评审材料、账本、`drawings/REGISTRY.json` 或任何已注册图纸；关键受保护文件的前后 SHA-256 一致。未启动评审、未签名、未注册。
