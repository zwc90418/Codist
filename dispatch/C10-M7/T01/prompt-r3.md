# C10-M7 · DRW-0020/T01 r3：修 astra r2 的 2 条 P1 + 1 条 P2

## 0. 上轮结论

`dispatch/C10-M7/T01/codex-review-r2.md`：P0 无，P1×2，P2×1，`REVIEW: block`。

- **P1-1**：`skill_drift` 在 `worker/` 或 PRD skill 缺失时直接返回 `[]`，把真实施工根缺配置的漂移放走了；旧夹具兼容不应靠全局放宽。
- **P1-2**：`Types.test_c3` / `PromptDocs` 的 `dispatch.requested` 新字段是测试辅助函数自己合并后直接 `ledger.append`，生产 `dispatch.request` 仍只写 `requested_payload(spec)`，没证明生产入口会写三轴/`worker_md`。
- **P2**：AC-172/c2 只证明旧记录还在，没有从第一次派发的内联字节重算哈希并与旧 payload 比对。

仅修这三点，不扩 T02 的全量三轴解析。

## 1. P1-1：`skill_drift` 的场景区分

在 `src/codist/worker_config.py`：

- 读 `<root>/skills/codist-prd/SKILL.md`；用现有 `_SKILL_TYPES` 判断它是否**声明了 worker 类型**。
- 若 `worker/` 目录不存在 **且** skill 文本没有 worker 类型声明：返回 `[]`（旧 skills 夹具/无 worker 能力项目，兼容）。
- 否则（至少一侧声明了 worker 配置）：
  - `worker/` 缺失 → 报 `worker/` 漂移；
  - PRD skill 缺失/不可读/格式坏 → 报该 skill 漂移；
  - 两处都在 → 仍按映射表/目录/skill 三方比对。
- 真实仓库四类 md + skill 齐全时不得报漂移；缺任一侧必须报 `E_DOCTOR_MISSING`。

在 `tests/test_worker_contract.py` 的 `Types` 增加：

- 用 `tests/fixtures/skills/complete` 的临时副本（该夹具已有完整 skills）补 `worker/` 四类 md 与 `skills/codist-prd/SKILL.md`，`doctor.check_skills` 无 `E_DOCTOR_MISSING`；
- 删 `worker/` → `E_DOCTOR_MISSING` 且 path 为 `worker/`；
- 恢复 `worker/`、删 PRD skill → `E_DOCTOR_MISSING` 且 path 指向该 skill。
夹具复制/删除都在 `TemporaryDirectory` 内，不改仓库夹具。

## 2. P1-2：生产 `dispatch.request` 写新字段

在 `src/codist/dispatch.py`：

- `requested_payload(spec, *, fields: Mapping[str, object] | None = None)`：先构造现有 base，再 `base.update(fields or {})`，最后计算 `fingerprint`；无 fields 时字节与现在完全一致。
- `request(ledger, spec, at, *, locked=False, fields=None)`：把 `fields` 传给 `requested_payload`。
- 只加可选参数，不改 `parse_spec`、不改 `once` 的默认路径；T02 再把解析出的三轴传进来。

在 `tests/test_worker_contract.py`：

- `PromptDocs._record_request` 改为调用 `dispatch.request(..., fields=fields)`，不再自己 `ledger.append` 合并。
- `Types.test_c3` 也用该生产入口，断言账本 `dispatch.requested` 含三轴。
- 增加一条：`fields=None` 时 `dispatch.requested` 的 payload 键集与旧形状完全相同；`fields` 含三轴/`worker_md` 时 `fingerprint` 覆盖这些字段（改一个轴，fingerprint 变）。

## 3. P2：AC-172/c2 旧字节绑定

`PromptDocs.test_c2` 补充：

- 第一次派发前保存 `raw_first = md bytes` 与 `first_hash`；
- 第二次派发后，从第一条事件的 `payload.prompt.path` 读回旧提示词文件，确认尾部仍是 `raw_first`，重算 sha256 等于 `first["payload"]["worker_md"]["sha256"]`，且不等于第二次的哈希；
- 把两次实测哈希写进 `receipt.md` 的 r3 段。

## 4. 验证

- `python -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs` → 0
- `python -m unittest tests.test_skills_inventory tests.test_m6_review` → 0
- 8 条 AC case 逐条 → 0
- 红探针在未实现隔离基线 → 1；实现工作区 → 0（保持 r1/r2 口径）
- 不跑全量；不跑 `arch check`（行数/模块登记由督导 rev24 处理）

证据落 `run/12-r3-*.out` 起。

## 5. 边界

- 不写 Git；不注册；不碰 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`docs/`。
- 只改 `worker_config.py`、`dispatch.py`、`tests/test_worker_contract.py`、T01 receipt；不改旧测试断言。
- 末尾 `STATUS: done|blocked`。
