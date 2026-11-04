P0=0 / P1=2 / P2=2

- **[P1] [src/codist/drawing_checks.py:619] 混合 handover 可绕过抢回检查** → 当前逻辑只要存在任意指向外图的条目就 `continue`。若同一模块同时保留旧的 `to_drawing=DRW-0008`，再追加一条 `to_drawing=DRW-0004`，后者按 `handover_map` 的“后写覆盖”规则才是生效属主，但检查仍返回 `[]`。  
  复现：构造 `current=[outbound, self_reclaim]`，调用 `_check_reclaim(...)`，结果为空。应先按模块取最后一条生效 handover，再判断是否需要 `operator.override`。

- **[P1] [src/codist/drawing.py:1097] [src/codist/drawing.py:1162] / 候选图:208,222 CLI 可由任意进程自声明角色写账本** → `close` 固定写 `actor.role=validator`，`reopen` 固定写 `actor.role=supervisor`；候选入口还声明 `auth: "none"`。`Ledger` 只检查传入字符串角色，不验证真实调用者。任何进程都能用任意 `--capability-ref`、`--approved-by operator` 写入事件。  
  复现路径：在副本中准备已注册 fixture，普通进程执行 `python -m codist.drawing reopen ... --approved-by operator --capability-ref arbitrary ...`，即可追加 `drawing.reopened`。应接入已认证的 actor/capability 上下文，不能由 CLI 参数或固定字符串授予权限。

- **[P2] 候选图:851,860 / `dispatch/DRW-0004/dry-run.md:93` 固定 fixture 会污染重复 e2e** → EP-06/EP-07 都写 `tests/fixtures/close-cycle` 同一账本；连续重复执行会累计 3 次 reopen 后失败。这是已知模板持久性问题。应每轮复制临时根，或轮末恢复 fixture。

- **[P2] [docs/DRAWING-CODES.md:234] 文档与实现口径不一致** → 文档称回收 handover 的 `capability_ref` 必须以 `operator` 开头；实现实际只要求非空，批准依据是独立的 `operator.override` 事件。应统一文档和代码口径。

1. **重开冻结**：`drawing_closed` 调用 `reopen_state`，重开发生在最近一次 close 之后时恢复写权；事件有 `seq` 时按最大 `seq`，乱序列表不会改变结果。仓库内未发现其他仍按“出现过 close 就永久冻结”的检查器。

2. **repair/fix-only**：`REQ-74/AC-93` 明确支持两类新增任务；`TASK_KINDS` 和 authority 检查已跟上。重开路径会拒绝新增 build/integration，并拒绝已受理任务的整体变更。旧的未受理任务删除本身不受 accepted 冻结约束，但改 task_id 会使原 accepted 任务缺失而拒绝。

3. **已受理不可改**：识别方式与 `plan_model.task_ids` 一致，包含 `object.id` 回退；收口产物缺失、哈希不匹配或未被 `drawing.validated` 证明时 fail-closed。当前比较完整任务对象，`steps.run` 和 `done_when.evidence` 也会被捕获。

4. **写权回收**：优先使用 close 事件快照；快照缺失时只从 hash 可核验的当前/历史正文恢复，恢复不了就拒绝；承接图必须已注册。单独删除旧 handover 不能绕过检查。上述混合 handover 情况仍存在 P1。

5. **close/reopen CLI**：事件字段、锁、状态门、幂等和预算检查均存在，预算在 append 前判断，重复相同授权不会新增事件。角色认证问题见 P1；`approved_by` 和 `capability_ref` 目前只是调用方提供的字符串。

6. **EP-01/06/07**：EP-01 已进入 `check --stage list` 业务路径；我只读复跑该命令得到 `pass / exit 0`。EP-06/07 的 invoke/e2e 命令签名一致，写入指定 fixture 根，不碰真实 `ledger/`；固定 fixture 是重复运行问题，不能算入口证据注水。静态检查未发现 `E_ENTRY_RELABELED`、`E_E2E_MISMATCH`、`E_INTEGRATION_NOT_LAST` 或 `E_WIRING_UNWALKED`。

7. **候选图**：候选 hash 为 `bb03c402…`，差异只新增 close/reopen 入口、接线和证据，未删 REQ-74/AC-93 traces、交付物或步骤，也未扩大 scope。`confirmation` 删除后 `stage=list` 可过；首次 full 注册仍需督导补当前 hash 签名。

8. **测试**：新增测试包含事件类型、payload、拒绝码、预算次数等实断言。我只运行了不写盘的冻结测试：5 tests / OK；没有运行会创建账本或 fixture 的测试。现有测试未覆盖混合 handover 绕过和 CLI 认证，因此不能据此宣称全量无缺口。

9. **边界**：当前 Git 状态未显示 `drawings/**`、`prd/**`、`reqdiscuss/**` 或真实 `ledger/` 改动；本评审未写文件、账本或 Git。`docs/DRAWING-CODES.md` 的新增内容属于本轮码登记，但包含上述口径不一致。

未发现 round1 已列 P0/P1 的原样回归；本轮仍有上述 2 个 P1 阻断项。