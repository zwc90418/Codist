**rev24 暂缓注册。T01 的 `worker_config` 登记证据成立。** 七项容量审批中，五项有图纸交付物依据，两项应从本次候选基线撤回。

- **P1 · `review_checks.py`，1831 → 2120。** DRW-0021/T02 明确要求复用 `review_checks.gates`，源码交付物是 `submit.py`。两张图均未把 `review_checks.py` 列为交付物，无法据此预批 289 行。[候选基线第 216 行](F:/codist/dispatch/C10-M7/ARCH-0001.rev24.baseline.json:216) · [T02 复用约束](F:/codist/drawings/DRW-0021.md:1123)
- **P1 · `drawing.py`，2059 → 2320。** 已逐项核对两张图的 T01–T06。图纸激活由 `activation.py` 及派工、账本接线交付，干跑由 `dry_run.py` 交付。没有任务交付 `drawing.py`，其 261 行增额缺少依据。[候选基线第 64 行](F:/codist/dispatch/C10-M7/ARCH-0001.rev24.baseline.json:64) · [T03 激活交付物](F:/codist/drawings/DRW-0021.md:1310) · [T04 干跑交付物](F:/codist/drawings/DRW-0021.md:1539)

**其余核验**

- **机器块。** 业务差异只有 `revision`、`worker_config.status` 和追加的一条 `current_state`。若按“只改三处”逐字判断，还有 `confirmation.at`、`capability_ref`、`reason` 三个签认字段更新，`by` 仍为 `supervisor`。组件、层、其他模块、`gaps`、`target_state`、`prd` 均逐字一致。块外只换了基线 marker。[rev24 签认](F:/codist/dispatch/C10-M7/ARCH-0001.rev24.draft.md:2663)
- **T01 证据。** 引用的第 32 行正是四类 worker 与写权映射 `_TYPE_MAP` 的定义，`type_map()` 直接从中取值。类型 md 有加载实现，doctor 也确实调用漂移检查。[类型映射](F:/codist/src/codist/worker_config.py:32) · [md 加载](F:/codist/src/codist/worker_config.py:72) · [doctor 接线](F:/codist/src/codist/doctor.py:778)
- **容量基线。** 46 个 row 的 `lines` 全部保留。按 JSON 值比较，唯一差异是七个新增 `approval`，上限均高于原值，逐项吻合 `changes` 和 `caps`。有交付物依据的五项为 `doctor`（0020/T01、0021/T06）、`ledger_shapes`（0020/T01、T03，0021/T03）、`dispatch`（0020/T02、T03，0021/T01、T03）、`ledger_core`（两图 T03）、`closure`（0021/T05）。[额度清单](F:/codist/dispatch/C10-M7/rev24-meta.json:5)
- **哈希与 grant。** marker 指向 rev24 正式快照路径，候选基线实际字节 SHA-256 为 `95f47449…1def6585`。按仓库规则排除 `confirmation` 后，机器块哈希为 `712f2bf9…78afd8df`。两者及父基线、draft 整文件哈希均与 meta 一致。meta 的 `reason` 也匹配当前七项变化。注册门仍要求有效账本 grant 精确绑定父哈希、目标路径、目标哈希和额度变化，未见用 `approval` 替代 grant 或修改实现判据。[授权匹配](F:/codist/src/codist/arch_ratchet.py:156) · [注册门](F:/codist/src/codist/arch_register.py:428)
- **工作区。** 另有四个已跟踪文件存在未暂存改动：`dispatch.py`、`doctor.py`、`ledger_shapes.py`、`test_worker_contract.py`。`worker_config.py`、夹具及派工材料等仍未跟踪。rev23 正式快照、图纸及 ratchet 注册代码未显示工作区改动。

注册前应撤回上述两项额度，重算 marker 和 meta，再由督导按修正后的五项 `changes` 单独写 grant。本次仅做只读核验，未跑套件。当前环境只读，复审结论未写入 `dispatch/C10-M7/codex-review-rev24.md`。

REVIEW: block