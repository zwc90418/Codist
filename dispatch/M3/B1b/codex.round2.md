P0=4 / P1=4 / P2=0

[P0] `src/codist/drawing.py:1176`、`dispatch/M3/B1b/DRW-0012.candidate.md:175`：候选声明的 `drawing amend` 入口不存在，CLI 只有 `check/audit/close/reopen`；EP-01/EP-05 与 T04/T02 的核心路径不可执行 → 实现 amend 子命令及 `--of` 精确上一版、repair/scope 分流和差集门，并补真实入口测试。

[P0] `src/codist/drawing_schema.py:19,239`、`src/codist/drawing.py:889`、`src/codist/ledger_core.py:248`、候选 `:741,750,1058`：`scope_change` 不在顶层允许键，`drawing.validated` payload 也固定为六键，无法记录 `added_refs/removed_refs` 或 `reason:repair`；任何补写都会被 schema 拒绝 → 统一定义 scope/current scope/validated audit payload 契约，并对缺字段、旧任务认领和 repair reason 加机器拒绝测试。

[P0] `src/codist/drawing_graph.py:34-89`、候选 `:884-933`：依赖图只建立本图 `task_id` 索引，`DRW-xxxx/Txx` 会被当作普通未知本地任务；没有跨图目标解析、全局环或依赖排序 → 接入已注册图/任务解析、跨图环检测、稳定拓扑排序及未知图/未知任务拒绝。

[P0] `src/codist/ledger_core.py:52-89`、`src/codist/plan_model.py:59-77`、候选 `:1178-1205`：事件闭集没有 `task.resumed`，`task.skipped` payload 也没有形状校验，fold 不区分 superseded/deferred；候选声称的授权留痕、不可复活和 resume 语义均未实现 → 增加事件类型、能力表、payload 闭集及状态 fold，并校验 skipped 依赖。

[P1] `src/codist/drawing_codes.py:11-38`、`docs/TODO.md:29`、候选 `:599-609`：五个新 block 码仍未登记，`docs/DRAWING-CODES.md` 也没有对应条目；现有 `E_SCOPE_FROZEN` 路径甚至可能因码表缺失而失败 → 同批加入常量、分组、owner、fix、文档和测试。

[P1] `src/codist/drawing.py:903-944`、候选 `:1064,1152`：提交顺序是先 append `drawing.validated`，再写 artifact、REGISTRY；后两步故障会留下孤立事件，不能满足“三处都不写” → 采用可回滚/预写校验的提交协议，并用事件、产物、REGISTRY 三点故障注入验证。

[P1] 候选 `:758,767,1204,1214,1333,1367,1517`：声明的 `test_scope_change_log.py`、`test_multi_drawing.py`、`test_skip_resume.py`、`test_change_dependency_e2e.py`、夹具和 T06 receipt 均不存在；`drawing_arch.py:204-216` 只检查 wiring 命令形状，不执行负例 → 交付这些测试/夹具/收据，并让每个 wiring 负例实际命中指定拒绝码。

[P1] 候选 `:22,26`、`docs/TODO.md:30`、`prd/PRD-0001.md:562-569`：REQ-39/AC-55 被写成“M2 负责”，但 M2 预算图和 `BLOCK_AMEND_BUDGET` 仍未落地；amend 的预算边界没有真实承接物 → 实现预算门，或把该子句明确延期到已注册图纸并写 owner、到期和验收依据。

阻断：上述 4 条 P0、4 条 P1 尚未处置。