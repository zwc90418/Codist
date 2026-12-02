# 独立复审：DRW-0055 / T01 / revision 1

你是只读复审者。不要改任何文件、不要跑完整测试套件。只读源码、测试与回执。

## 任务

M8 修复图，REQ-167 / AC-193：让 `codist.review run` 在**没有 `reviewers.json`** 的仓库里也能对**非 code 类型**（`prd`/`arch`/`drawing`/`milestones`）跑起来。图纸 `drawings/DRW-0055.md`（C-01..C-05、D-01..D-05）。原始规格 `dispatch/M10/backlog-P-spec.md`。

授权边界（`operator@2026-12-01T02:27+08:00:m8-override-drw0055`）：影响面**仅评审通道的类型路由，不改既有行为**；`review_channel.py` 必须**净增 0**（ARCH rev56 固定锚 1402）。

## 两轮交付

- r1（`report.md`）：功能实现对了，但 `tests.test_worker_contract.Channels.test_review_and_worker_share_probe` 变红——严格校验跑到了旧探针入口，等于**让 code 路径变严**。worker 提议补夹具，被我驳回（那是拿测试迁就未申报的行为变更）。
- r2（`report-r2.md`）：把严格校验收回到 r1 之前，声称 code 路径逐字等价。我的复跑：`tests.test_worker_contract` **182 项 OK（1 skip）且未改任何测试文件**；`tests.test_agents_config + test_review_channel + test_review_run_path = 54 项 OK`；`drawing check --stage list` pass；行数 `review_channel 1402/1402`、`agents_config 383/400`。

## 你要判的五件事

1. **code 路径真的逐字等价吗**：`review_channel.py` 里 `legacy` 判据、旧文件严格校验的位置与触发条件，改动前后对 `type=code` 是否完全一致（校验点、错误码、调用顺序、是否新增读盘）？不要只看"182 项绿"，要指出**为什么**它必然绿（哪一行把 code 排除在新校验之外）。
2. **非 code 路径**：无旧文件时是否确实走 `agents.json` 的 `review.<type>`，按优先级串行探针、首个成功即停、`config_sha256`/`probe_sha256`/`actual_group` 绑定正确？缺该类型组时是否 `E_FIELD_MISSING` 且在**探针前**拒绝、fix 文案点名 `review.<type>` 与 `.codist/agents.json`？**不得**回落到 code 组。
3. **旧布局两态**：有 `reviewers.json` 时任意类型是否仍走旧文件、旧配置字节与哈希不变、坏旧配置仍拒绝且不静默降级？`reuse`（`review-reuse.json`）是否**仍只对 code 生效**（非 code 不读盘、不产出复用证明、不受缺失/漂移影响）？
4. **有没有降级或删断言**：C-01..C-05 的断言里有没有把"必须拒绝"改成"允许"、有没有删既有回归、错误码有没有被换成一个更宽松的码。
5. **容量与写集**：`review_channel.py` 是否真 1402（净增 0，不是靠压缩别处再膨胀）、`agents_config.py` 是否 ≤400；有没有写禁写文件（`reviewers.json`、`.codist/agents.json`、`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`）。

## 输出

结论先行：**accept / accept-with-notes / reject**；五件事逐条 `pass|fail` + 文件:行 + 反例；列 P0/P1/P2，没有就写"P0/P1/P2 全清零"。不要修改任何文件。
