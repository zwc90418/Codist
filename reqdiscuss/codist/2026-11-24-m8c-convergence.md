# M8C 收敛：agy 通道适配器、注册前隔离与无假阳性诊断（2026-11-24）

来源：`docs/M8C-CONVERGENCE-DESIGN.md` 的 T01–T05 方案与 RUN11 冷启动实测暴露的 5 类缺陷；操作员 2026-11-24 批准该设计，并按"零冲击锥"口径要求只新增条目、不改 M1–M8 已收口条款。本文件是 `prd/PRD-0001.md` rev38 的输入源：每个 `##` 小节是一个锚点（`codist/2026-11-24-m8c-convergence#NN`），正式 REQ 编号在 PRD 升版时统一编排。

## agy 生产通道适配器（`REQ-170`）

- 生产 Worker 通道 `agy` 必须把提示词以单个 `--print=<prompt>` 参数传入，长度上限 30000 字符；不得裸写 `--print` 后跟提示词，否则提示词会吞掉后续 flag。
- 只读极性必须使 `--mode plan --sandbox`；写极性必须使 `--mode accept-edits --dangerously-skip-permissions --add-dir <root>`；`--sandbox` 只许出现在只读极性，两种极性的权限不得混用。
- 退出码为 0 但终态记录显示工具权限被自动拒绝（`auto-denied` 或 `required the "command" permission`）时必须判为通道失败并落失败终态；不得把"退出 0 但没干活"当完工。
- 终态记录必须同时兼容 `{"event":"result",...}` 与 `{"type":"result",...}` 两种形状；`is_error` 为真、`denied_actions` 非空或 `status != "SUCCESS"` 一律判失败。
- 拼接后的命令行超过 65534 字节时必须在启动前拒绝并给出可执行修复提示，不得截断提示词硬跑。

## 图纸注册前隔离、干跑时序与 ADR 编号等价（`REQ-171`）

- 托管 worker 的受保护禁止写集必须包含 `dispatch/**/dry-run.md` 与 `reviews/**/*.placeholder.json`；命中即留 `BLOCK_WORKER_DENYLIST` 并拒绝该轮。
- 首次注册的干跑记录必须带完整 64 位 `drawing_hash:` 行与带时区的 `at:` 行，且 `at` 不得晚于注册时刻；缺失、截断或时序倒置一律 block。
- `ADR` 编号必须两位与三位等价（`ADR-17` ≡ `ADR-017`），同版本内不因编号写法报 `E_ARCH_STALE`；只有 `ARCH` 升版才要求重新钉版。
- 读取 `impact@2` 历史基准回退 `.rev<N>.json` 时必须从 `tasks[].traces` 恢复 `req_refs`/`ac_refs` 并集；任一类型异常或并集为空一律 fail-closed，不得拼半个 scope。
- 首次注册必须把注册时读到的原始字节逐字节归档到 `drawings/archive/<id>.rev<rev>.md`，已存在不得重写。

## 明确不做（`out_of_scope`，不是需求）

- 不为干跑新增账本事件类型、CLI 顶层入口或签名表：现成 `dry_run.py` + `worker._protected` + 64 位头校验已经闭环。
- 不引入"允许写集"：历史实证显示它会大面积阻塞合法拆文件、补夹具与修关联测试，只维护禁止写集。
- 不放宽 `teaching@1` 里 `registered` 必须 `p0/p1 = 0` 的门槛：那等于给"先带病注册、事后补审"开合法后门。
- 不单设 `M8C` 里程碑：两条需求并入 `M9` 收口，里程碑归属由 `docs/plan.milestones.json` 承担，不是 PRD 条目。
