# DRW-0021/T01 · REQ-145 / AC-170

T01 r2 已解决 worker 提交收据的摘要冲突。AC-170/c1–c4、AC-173/c1–c5 和指定回归全部通过。

## r1 命令与退出码

命令从仓库根运行，使用 Python 3.12.14 和 `PYTHONPATH=src`。每份日志首行保留完整命令。

| 验证 | 退出码 | 证据 |
|---|---:|---|
| C-01 · `python -m unittest tests.test_worker_contract.Channels` | 1（预期） | [red 原始断言](run/C-01.out)，含 `AssertionError` 和诊断 `dispatch.once must probe serially and select the third group after two failures`。仅将本机路径相对化。 |
| C-02 · 同一命令 | 0 | [6 tests OK](run/C-02.out) |
| AC-170/c1–c4 · 逐条运行 `Channels.test_c1` 至 `Channels.test_c4` | 0、0、0、0 | [c1](run/AC-170-c1.out) · [c2](run/AC-170-c2.out) · [c3](run/AC-170-c3.out) · [c4](run/AC-170-c4.out) |
| 指定的 9 个 worker 类和 3 个模块 | 0 | [238 tests OK](run/regression.out) |
| `PYTHONPATH=src;.` 后运行 `python dispatch/DRW-0021/T01/run/channel_facts.py` | 0 | [账本事件与收据判定](run/channel-facts.json) |
| `codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C . -o dispatch/DRW-0021/T01/run/self-review.md -` | 1 | `failed to initialize in-process app-server client`，系统错误 5（拒绝访问）。未生成评审结论。 |

## 实际通道与探针

- Worker 从 `worker/<type>.json` 读取整组。类型配置缺席时读 `worker/default.json`。整数 `priority` 从小到大，同优先级按声明顺序。省略全部 `priority` 时按声明顺序。
- `channel_probe.probe_serial` 同时服务 worker 配置和评审的 `reviewers.json`。评审适配 `provider→vendor` 和 `kind→channel`，保留原传输与退避。接缝用例监测同一函数被调用两次，并断言两侧实际 `group_id` 相同。
- 前两组失败，第三组 `offline/third/high/local` 通过。runner 收到第三组，第四组未探测。探针与排队用时 120 秒，started→ended 用时 1 秒。
- `group_id` `40fd6dccac87874a046006fc15209040896c48fc3cd6bd7820583bb3e24e6744`
- `config_digest` `2ca5c331ef67c6f19eff23fcd2553b5c153a05c79d04bc4b0dc0882be010a157`
- `prompt_sha256` `e4e41db825fdeef4522d89da36bdf737518d583ddc9d9961f0c1c293f6ed0e43`
- `channel_probe.py` SHA-256 `71ac99edc74bc955cbefd6dda13c0031c913c96b59c09ca23c16d1a3e5efe0be`

全失败场景用全局默认配置。事件依次为 `dispatch.requested`、`dispatch.deferred`。没有 runner 调用、启动/结束事件或运行摘录，单轮用时为 0。`reason` 为 `no_channel`，`tried_groups` 顺序如下。

1. `fb8dac7e5ca628b4782f199616341e3d6e1b2a9c098ef6f1b043fddf48b8b0fa`
2. `8138db2d782934c7d52eeda771a413a2853220f520ee414f430692a415269eb6`
3. `40fd6dccac87874a046006fc15209040896c48fc3cd6bd7820583bb3e24e6744`
4. `f4eea5568fbdc0790c10f32010546c62674517fc6d95ec1d961d1fe17e45b1f3`

## r1 阻塞与未证明项

- `worker_receipt.check_receipt` 要求 `config_digest` 同时等于 `dispatch.requested` 的摘要和 `hash(group_id, prompt_sha256, worker_md_sha256)`。实际 `group_id` 到 requested 落账后的探针才确定。录入实际字段时，现有提交校验返回 `E_RECEIPT_CONFIG_MISMATCH: config.config_digest`。下一步由 T02 与 DRW-0020 收据属主明确请求计划摘要和启动实际组绑定的字段，再用 c1 的真实事件验证提交。
- 当前只证明离线传输和所选 runner 参数。worker 真实传输由受信任的调用方注入，缺失时配置化派工走 deferred。没有通道配置的旧调用沿用既有行为。worker 对 `deferred.at` 的退避 fold 及跨轮累计预算未在本轮证明。
- 只读评审进程在本地权限边界初始化失败。需要在可启动评审客户端的环境复跑上述命令并保存结论。

## r2 摘要绑定

`dispatch.requested.config_digest` 记录探针前的配置集。`Channels.test_c1` 用离线探针选中第三组，从临时账本读回真实事件，以 `started` 中的实际组和提示词哈希生成收据。在两个摘要不同的情况下，提交校验退出 0。T04 同时验证实际组不符时拒绝，以及缺少实际组时继续校验 `requested` 摘要。

| 检查 | 结果 | 证据 |
|---|---|---|
| 两个接缝用例，修复前 | 退出 1，两例均报 `E_RECEIPT_CONFIG_MISMATCH` | [红例](run/drw-0021-r2-config-seam-red.out) |
| `Channels` 全类 | 退出 0，6 项 | [通道](run/drw-0021-r2-config-seam-channels.out) |
| AC-170/c1–c4 | 逐条退出 0 | [c1](run/drw-0021-r2-config-seam-ac-170-c1.out) · [c2](run/drw-0021-r2-config-seam-ac-170-c2.out) · [c3](run/drw-0021-r2-config-seam-ac-170-c3.out) · [c4](run/drw-0021-r2-config-seam-ac-170-c4.out) |
| `Receipt`、AC-173/c1–c5 | 全类 12 项通过，AC 逐条退出 0 | [T04 回执](../../C10-M7/T04/receipt.md#drw-0021t01-r2-摘要接缝) |
| 指定回归 | 退出 0，227 项 | [回归](run/drw-0021-r2-config-seam-regression.out) |

本状态对应 r2 的摘要接缝和定向验收。r1 的独立只读评审仍待督导补齐。

## r3 默认探针与缺配置拒绝

- `once` 从配置读取优先级并使用共享的默认传输。内置 `local` 可用，未接入适配器的通道报告 `transport_unavailable`，探针继续检查下一组。评审的离线夹具声明仍优先使用。
- 默认入口用例从 `dispatch.json` 运行，使用内置探针和命令 runner。优先级前两组 `codex`、`dsh` 不可用，第三组 `local` 成为实际组。用例对照 `started.group_id`、`started.config_digest`、`requested.config_digest` 和子进程实际收到的通道组环境变量。账本事件依次为 `requested`、`started`、`ended`。
- 有 `worker_type` 时，类型配置和 `worker/default.json` 均缺失即以已登记的 `E_FIELD_MISSING` 拒绝。拒绝用例核对账本为空且 runner 未调用。省略 `worker_type` 的旧调用沿用旧事件形状并跳过探针。
- AC-170/c3 错序拒绝码按 W-01 使用 `E_FIELD_OUT_OF_RANGE`。

| 检查 | 退出码 | 证据 |
|---|---:|---|
| r3 修复前探针 | 1（预期） | [红例](run/r3-red.out) |
| `Channels`（9 项） | 0 | [通道](run/r3-channels.out) |
| AC-170/c1–c4 | 0、0、0、0 | [c1](run/r3-ac-170-c1.out) · [c2](run/r3-ac-170-c2.out) · [c3](run/r3-ac-170-c3.out) · [c4](run/r3-ac-170-c4.out) |
| `Receipt`（12 项） | 0 | [收据](run/r3-receipt.out) |
| 指定回归（227 项） | 0 | [回归](run/r3-regression.out) |

STATUS: done
