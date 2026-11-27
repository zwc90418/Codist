# C10-ARCH23 worker R1：ratchet 基线锚定（实现 + 测试，不注册、不写真实账本）

## 0. 任务

仓库根 `F:\codist`。修 `D-C8-RATCHET-BASELINE`：`arch/ratchet.json` 可在同一次改动里自抬
`lines`/自造 `capability_ref`，绕过增长门。**先读** `dispatch/C10-ARCH23/astra-plan.md`
（271 行，已通过独立调查；本任务按它实现，另有两处本仓适配的偏差见 §2）。

硬规矩：
- 不写 Git；不跑整仓 `discover`；不嵌套 `codex exec`（被拒写 `blocked.md` 后停）。
- **不要改 `arch/`、`ledger/`、`docs/`、`prd/`、`drawings/`、`reviews/`** 下的任何文件；
  不注册 ARCH、不 append 真实账本事件。bootstrap 与 rev23 由督导做。
- 测试全部在 `tempfile.TemporaryDirectory()` 里建临时根（可用 `tests` 现有夹具/`Ledger` API）。
- 保持现有 `arch/ratchet.json` 46 条与 5 条 approval 的行为：当前 `arch check` 的 4 条
  `W_ARCH_RATCHET_APPROVED` 必须逐字保留。

## 1. 目标（照 astra 方案 §1–§7）

- 不升 `codist/arch@5`、不改 ledger 事件 schema。
- ARCH 散文区加单行 marker：
  `<!-- codist-ratchet-baseline@1 path=<repo-relative> sha256=<64 lowercase hex> -->`
  注册后由 `arch.registered.snapshot.sha256` 钉住；`arch check`/`arch register` 只信**已注册 ARCH 快照**，
  不信工作区草稿。
- 固定基线快照放 `arch/ratchet-baselines/ARCH-0001.rev<N>.json`（本任务只读/校验，不创建）。
- 基线变化必须绑定现有 `grant.recorded` 事件：
  `reason` 是规范化 JSON（`kind/format/path/parent_sha256/sha256/changes[]`），
  `object={kind:arch,id:ARCH-0001,revision:<目标 rev>}`，`authorization`/`expires_at` 可核。
  `changes[]` 按 path 排序、`from/to` 与父/子基线额度一致。
- 拒绝：无 marker/重复 marker/路径越界/非小写 64 hash/文件缺失/hash 不符/无 grant/错 revision/
  错 path/过期/未授权 changes/同 revision 换内容/父子竞争。
- 首次建锚（bootstrap）：当前最新已注册 ARCH（rev22）没有 marker 时，**旧读路径不变**，
  直到 rev23 注册带 marker；不能把“缺锚”当合法增长。

## 2. 本仓适配（与 astra 方案的两处偏差）

1. **新增 `src/codist/ratchet_inputs.py`（component=`spec-arch`、layer=`io`、status=`existing`）**：
   只放文件 I/O（读 `arch/ratchet-baselines/*.json` 字节、读 ARCH md 文本/hash、列目录），
   供 `arch_ratchet` 使用。原因：rev23 只改散文时 `_review_scope` 为空，按现有注册门无法注册；
   增加一个 io 模块会合法触发 `REQ-94` 评审范围（与 rev22 同类）。**不要把这个模块塞进别处。**
2. `arch_ratchet.py` 保持全部判定逻辑（目标 180–300 行，不得超 400 行）；
   `arch_register.py` 只加一处调用，不得让该文件超过 493 行（当前 477）；
   `arch_schema.py`、`ledger_shapes.py`、`ledger_core.py` 不改。

## 3. 要实现的接口（建议，命名可微调）

- `arch_ratchet.parse_marker(text) -> dict | None`（含错误口径）
- `arch_ratchet.load_registered_anchor(root, events)`：从 verified `arch.registered` 找最新
  ARCH 已注册快照，读正文 marker，返回 `(revision, path, sha256)`；缺/坏 → 明确 findings。
- `arch_ratchet.check_registration(root, block, events) -> list[finding]`：
  `arch register` 前校验候选 marker、固定 baseline 字节、grant；失败不写快照。
- `arch_ratchet.check_repository(root, current_rev)`：`arch check` 用；有 marker 时按锚校验，
  无 marker 时保持旧行为。
- `ratchet_inputs.py`：`read_baseline_bytes(path) -> bytes`、`read_text(path) -> str`、
  `hash_bytes(raw) -> str`（纯 I/O/哈希；不解析业务）。

## 4. 测试（新增/修改，全部临时根）

至少覆盖 astra 方案 §6 的表：
- 无 grant 抬 `lines`（400→401）→ 拒；
- 伪造/错 revision/错 path/错 hash/过期/别的清单的 `capability_ref` → 拒；
- 删基线文件再同名重建 401 行 → 拒；
- 同时改 ratchet + 工作区 ARCH + marker，但已注册锚未变 → 拒；
- 合法 bootstrap（46 条 + 5 approval）→ 通过，4 条 warning 逐字不变；
- 合法 growth（grant 绑父/子 hash、revision、changes）→ 只放行 changes 内额度；
- 同 revision/同内容重放 → `already:true`，不重写；同 revision 不同内容 → 拒；
- 并发父版推进/账本锁 → 至多一个成功；
- marker 缺失/重复/越界/坏 hash/baseline 文件被改 → 拒。
测试放 `tests/test_arch_review.py`、`tests/test_arch_register.py`、
`tests/test_arch_snapshot.py`、`tests/test_arch_v4_gates.py`、
`tests/test_arch_schema_versions.py`（按现有风格追加；可新建 `tests/test_arch_ratchet_anchor.py`）。

## 5. 证据（`dispatch/C10-ARCH23/run/NN-*.out`）

- 改动前：`{python} -m unittest tests.test_arch_review tests.test_arch_register tests.test_arch_snapshot tests.test_arch_v4_gates tests.test_arch_schema_versions tests.test_arch_progression -v`
- 改动后同一组 + 新增测试 → OK；
- `{python} -m codist.arch check arch/ARCH-0001.md`（当前 rev22 无 marker，必须仍退 0，4 条 warning）；
- 行数：`arch_ratchet.py`、`arch_register.py`、`ratchet_inputs.py`（`arch_register` 必须 ≤493）；
- `git status --short` + `git diff --stat`（只应有本任务文件）。

## 6. 交付

- `dispatch/C10-ARCH23/report-r1.md`：改动、接口、拒绝用例、证据表、行数、未决、
  `STATUS: done|blocked`。
- 自评审：写 `review-task-r1.md` 并尝试外层命令（预期失败），写 `blocked.md` 后停；复审由督导发。
- 若实现必须改 `arch_register.py` 超 493 行或必须改 ledger schema，**停下**写进 report 的“未决”，
  不要自行扩权。
