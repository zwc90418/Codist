# DRW-0065 第二十二轮 Carbon 行号补充视图与审计修复

你是 code worker，模型固定 `gpt-6.2-sol`，reasoning effort `high`。本班职责：修复 agy Carbon 对 r21 独立审计发现的 3 项 P1 与 1 项 P2，保持原始材料字节、分块 stdin、零工具、structured_output、全部语义门和证据强度不降。不派工、不验收、不签字、不注册、不激活、不写 Git、不运行真实模型。

## 真实 Carbon 审计证据

- 原始 attempt：`.tmp/drw0065-r21-carbon-audit-0de72ad0957a44a6a3f92f39d0afca19/`。
- 新宿主真实运行 686.375 秒，4 条消息、13 份材料、零工具；监督宿主已用原 input/stream/terminal/answer 离线重放通过。
- 审计结论 fail：F-01/F-02/F-03 为 P1，F-04 为 P2。不得把审计通过或自行豁免。

### F-01（P1）：零工具原字节分块下精确行号易漂移

`check_item_evidence` 要求 214 REQ 与 240 AC 都给出同时覆盖本项 `req_id`/`statement` 或 `ac_id`/`criterion`、且不跨邻项标记的精确 1 起算行号区间。原字节分块没有行号，模型手数数千行 JSON 易偏移，导致 1800 秒实跑确定性失败；首钉也有尾行越界风险。

修复要求：

- 不得修改或替换批准材料原字节，不得降低定义区间、非模板理由、六问引用、零发现和首钉覆盖门。
- 在共享 Carbon 宿主增加确定性补充视图生成器：至少提供 `host/material-line-counts.json`（每份批准材料 bytes_len、line_count、sha256）与 `host/prd-definition-lines.json`（PRD 路径、sha256、全部 REQ/AC 的 1 起算定义起止行）。行号算法必须与 `check_item_evidence`/`checked_review_coverage` 使用的 `raw.splitlines()` 完全一致。
- 补充视图由宿主从当前批准原字节确定性生成，作为 `carbon.build_input` 的 supplements 传入同一 stdin；replay 必须重新生成并逐字节核对。补充视图不属于 `materials_read`。
- PRD baseline 与首钉都把补充视图传入 build_input/replay，并在最终指令中明确要求使用这些精确行号，不得手数或猜测。首钉的三个干跑补充文件继续保留原字节和摘要。
- binding 继续记录 supplemental_coverage；测试覆盖行号视图确定性、原字节不变、补充视图替换拒绝、prompt/replay 一致、454 条定义映射完整。

### F-02（P1）：干跑提示词残留 r20

更新 `.tmp/build_drw0065_dry_run_prompt.py` 第 33–35 行及必要位置，改为 r21/r22 真实契约：Carbon 1800 秒、input.ndjson 160,000 字节分块 stdin、唯一 init 且每条 stdin 消息对应唯一 SUCCESS result、terminal.jsonl 与最终 structured_output、全程零工具、确定性行号补充视图、当前作者日志数。官方 neon 干跑仍为 3600 秒与 8192 helper，不得混淆。

### F-03（P1）：上游证据生成器残留 r20

更新 `.tmp/build_drw0065_upstream_evidence.py`：

- `first_pin_review.prompt` 如实描述分块 stdin 与密封原件重放，不再声称 LF prompt 文件密封。
- `raw_evidence` 列出 r21/r22 的八件 attempt 原件（input.ndjson、stream.jsonl、cli.log、stderr.log、execution.json、terminal.jsonl、answer.json、report.json），说明零工具、逐消息/最终 request_hash、structured_output 与补充视图绑定。
- 更新被截断或过期的源码摘录区间，使其指向当前真实实现。
- 保留作者链、bootstrap、impact、官方报告检查等现有事实。

### F-04（P2）：候选正文旧口径

更新 `drawings/DRW-0065.md`：

- §2 的十三份作者日志改为本班完成后的真实数量，并加入第二十二轮日志。
- §3 第 42–43 行旧摘要中“TEMP 提示词密封、900 秒、十二份”等当前口径改为 r21/r22 真实协议；历史轮次应明确标为历史，不得继续描述当前实现。
- §5 第 72 行“十二份有序原始作者日志”改为当前真实数量。
- 机器块 forbidden 加入本班日志，重算正文 drawing_hash、全文 SHA、forbidden 数量。

## 当前基线

- r21 候选 68,428 字节，SHA-256 `9dfd8550899c404c0864798d8421edb1494e04323a11f1736e81ce5820d9c615`，`drawing_hash=b33f3cedb248250356b71954020f956f7586ec3b9e09a5567804d1067dd991f8`。
- 77 个批准材料路径唯一，缺件仍为合法化报告与 binding；118 条 forbidden；十三份作者日志。
- 真实 override、PRD baseline、上游证据/干跑提示词构建、官方干跑、首钉、注册、impact r2、bootstrap、督导派工和 Git 写入均未执行。
- 不得回退 r18/r19/r21 已闭合的证据门、F-02、receipt 单次读取、Windows 清理和批准 bootstrap。

## 作者链与测试

- 本班修改候选，必须把 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-line-map-r22.log` 作为第十四份作者日志加入 `AUTHOR_LOGS` 末尾、图级 forbidden、评审绑定和注册封装。
- 更新作者夹具为十四份互异 workspace-write 会话，注册封装测试逐个覆盖。
- 离线测试覆盖：行号补充视图、原字节/顺序/哈希不变、补充视图重放、454 条定义映射、prompt 指令、干跑/上游证据无 r20 残留、候选当前口径一致、多 result/text_delta/finish、零工具、structured_output、1800 秒 Job、零写入和注册重放。
- 运行五套现有测试及新增测试全量 `-v`、Python AST、候选解析、正文/机器 drawing_hash 一致、forbidden 唯一、十四份真实日志会话互异且命中 forbidden、材料路径唯一、批准 bootstrap 哈希不变、`codist.rules check`。
- 同步 `dispatch/M10/REMEDIATION-V3/status.md`，写 `dispatch/M10/REMEDIATION-V3/drw0065-carbon-line-map-r22.md`，列审计证据、修复、测试、候选/材料摘要和未执行项。

## 硬边界

- 不修改批准 bootstrap 字节；SHA-256 必须仍为 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c`。
- 不手改账本、注册表、历史评审报告；不伪造 Carbon 评审、binding 或结论。
- 不降低 P0/P1/P2、证据强度、修复范围、任务边界或验收标准。
- 除行号补充视图、审计修复、必要提示词/材料同步和第十四份作者日志自纳入外，不扩大 scope。
