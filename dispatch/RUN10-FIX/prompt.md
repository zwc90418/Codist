# RUN10-FIX：教学门必须绑定真实冷启动记录

你是本仓施工 worker。本轮**只修教学门的证据绑定**：不跑实验、不改 PRD/ARCH/图纸、不写 Git。
修完写 `dispatch/RUN10-FIX/report.md` 与 `receipt.md`，停下等督导复审。

## 事实（可复核，不要凭记忆）

- M7 已收口（`milestone.closed` seq296）。收口用的 `docs/teaching/M7.json` 只有
  `rerun{run_id,wall_hits,baseline}`，没有运行记录绑定。
- 它引用的 `dispatch/C10-M7/RUN10.json` 的 `wall_hits_source` 指向“全量套件 3220 tests OK”，
  这不是冷启动；`E:\codist_run10`、`dispatch/RUN10`、`build10.py` 都不存在。
- `src/codist/teaching.py:125-138` 只校验 `run_id/wall_hits/baseline` 的类型，**从不读运行记录**，
  所以形状记录能过门。
- 操作员裁定：**先修门，再真跑 RUN10**；实验模型不变，修复仍用 `gpt-6.2-sol` / review `gpt-6.2-astra`。

## 目标

教学材料 `rerun` 必须绑定一份真实的 `codist/run-baseline@2` 运行记录（path + sha256），
记录自身必须自洽、evidence 必须可复算；只有计数没有记录的旧形状一律拒绝。

## 合同

### 1. 教学材料 `rerun` 的新形状

必填四个字段：

```json
"rerun": {
  "run_id": "RUN10",
  "wall_hits": 3,
  "baseline": true,
  "record": {"path": "dispatch/RUN10/run.json", "sha256": "<64 位小写 hex>"}
}
```

- `record` 必填；只接受 `{path, sha256}` 两个键，未知键拒绝。
- `path` 必须是**仓库根内相对路径**：不许绝对路径、盘符、反斜杠、`..` 段；解析后必须仍在 root 内且是文件。
- `sha256` 是记录文件**字节**的 sha256，必须 64 位小写 hex 并与重算一致。
- `wall_hits` 的定义改为 **“非零门禁调用数”**，必须等于记录里的 `gate_nonzero`。
- `run_id` 必须等于记录的 `run_id`。

### 2. 记录 schema：`codist/run-baseline@2`

记录是 JSON 对象，**顶层只允许以下字段**（未知字段拒绝）：

```json
{
  "schema": "codist/run-baseline@2",
  "run_id": "RUN10",
  "at": "2026-11-21T18:00:00+08:00",
  "sandbox": "codist_run10",
  "agent": {"model": "gpt-6.1-sol", "effort": "high"},
  "commit": "<40 位小写 hex>",
  "tool_src_tree_sha256": "<64 位小写 hex>",
  "plugin_tree_sha256": "<64 位小写 hex>",
  "prefix": {"from": "run5-04", "ledger_events": 4, "last_hash": "<64 位小写 hex>"},
  "gate_calls": 10,
  "gate_nonzero": 3,
  "first_round": {"total": 95, "codes": {"E_CHECKLIST_MISSING": 64}},
  "outcome": "registered",
  "drawing": {
    "id": "DRW-0001", "revision": 1, "hash": "<64 位小写 hex>",
    "tasks": 8, "steps": 64, "deliverables": 17, "acs": 13, "cases": 26,
    "entrypoints": 8, "wiring": 27
  },
  "review": {"rounds": 2, "p0": 0, "p1": 0, "p2": 4, "p3": 0},
  "evidence": [
    {"path": "dispatch/RUN10/run/gates.log", "sha256": "<64 位小写 hex>"},
    {"path": "dispatch/RUN10/worker-report.md", "sha256": "<64 位小写 hex>"}
  ]
}
```

字段规则：

- `at`：带时区的 ISO 时间；`now` 给出时，`at` 不得晚于 `now`。
- `sandbox`：只写沙箱**名字**（如 `codist_run10`），只允许 `[A-Za-z0-9._-]`，不得是路径。
- `agent.model` / `agent.effort`：非空字符串；记录实验实际用的模型与 effort。
- `commit`：40 位小写 hex。
- `tool_src_tree_sha256` / `plugin_tree_sha256`：64 位小写 hex。
- `prefix`：`from` 非空；`ledger_events` 为 ≥1 的整数；`last_hash` 64 位小写 hex。
- `gate_calls`：>0 的整数；`gate_nonzero`：0..`gate_calls` 的整数。
- `first_round`：`total` 为 ≥0 的整数；`codes` 是对象，键匹配 `^[EW]_[A-Z0-9_]+$`，值为 ≥0 整数；
  `sum(codes.values()) == total`。
- `outcome`：只能是 `registered` 或 `blocked`。
- `drawing`：
  - `outcome=registered` 时必填，且 `review` 也必填；
  - `outcome=blocked` 时允许 `null`，若给出则按下面的形状校验；
  - 对象只允许上述 10 个键；`id` 匹配 `^DRW-[0-9]{4}$`；`revision` ≥1；`hash` 64 位 hex；
    `tasks/steps/deliverables/acs/cases/entrypoints/wiring` 都是 ≥0 整数。
- `review`：
  - `outcome=registered` 时必填；只允许 `rounds/p0/p1/p2/p3` 五个键；
  - `rounds` ≥1；`p0`、`p1` 必须为 0；`p2`、`p3` ≥0。
- `evidence`：至少 2 条，路径互不相同；每条只允许 `{path, sha256}`；路径规则同 `record.path`
  （仓库根内相对、存在、是文件），sha256 必须与文件字节重算一致。
- 嵌套对象（`agent`、`prefix`、`first_round`、`drawing`、`review`、`evidence[]`）都按上面列出的键**收窄**，
  多一个键即拒。

### 3. 校验与错误码

沿用现有 `E_FIELD_MISSING` / `E_FIELD_OUT_OF_RANGE`，**不新增拒绝码、不改 `code_registry`**。

- 材料问题路径用 `/rerun/record`、`/rerun/record/path`、`/rerun/record/sha256`、`/rerun/wall_hits`。
- 记录内部问题路径用 `/rerun/record/<字段>`（如 `/rerun/record/schema`、`/rerun/record/evidence/0/sha256`）。
- 记录文件不存在 / 读不了 / JSON 坏 / schema 不符：`E_FIELD_OUT_OF_RANGE`。
- `record` 键缺失：`E_FIELD_MISSING`。
- `milestone < M7`：保持现状，直接返回空。
- 现有 `baseline` / `previous_run` / `previous_hits` 规则保持不变；M7 仍必须 `baseline=true`，
  M8 起必须 `baseline=false` 且带 `previous_run`/`previous_hits`。记录里**不**放 baseline / previous 字段。

### 4. 边界（重要）

- **不要改** `docs/teaching/M7.json` 与 `dispatch/C10-M7/RUN10.json`：它们等真跑 RUN10 后由督导处理。
  本轮改完后，真实根 `closure check --milestone M7` 会因旧材料缺 `record` 而红，这是**预期**，
  在报告里如实写，不要为了变绿去改真实材料或放宽门。
- `src/codist/closure.py` 不需要改；教学门仍由 `teaching.closure_gaps` 投影。
- 不要动 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`skills/`、`worker/`。
- 不写 Git；不跑全量 `discover`（督导跑）；不嵌套 codex；不写 review 产物。

## 要改的文件（只许这些）

1. `src/codist/teaching.py`
2. `tests/test_worker_contract.py`（`Teaching` 类与必要的 import）
3. `tests/fixtures/worker/teaching/**`（材料、记录、evidence 夹具）
4. `docs/WORKER.md`（`## Teaching` 段）
5. `docs/DISPATCH-TEMPLATE.md`（“里程碑收口”那一条）
6. `dispatch/RUN10-FIX/**`（题、证据、报告、收据）

## 测试要求

- 更新 `Teaching.setUp`：把夹具里的 `dispatch/RUN10/**` 复制进临时 root，材料里的 `record.sha256`
  必须对应夹具记录字节。
- `test_c3` 的 `rerun` 断言改成新形状。
- 新增 `Teaching.test_c5`（或等价命名），至少覆盖：
  1. 合法记录通过；
  2. `record` 缺失 / 多键 / 绝对路径 / 盘符 / 反斜杠 / `..` / 文件不存在 / JSON 坏 / sha 不符；
  3. schema 错、`run_id` 不符、`wall_hits != gate_nonzero`、`gate_nonzero > gate_calls`；
  4. `at` 无时区 / 晚于 now；
  5. `first_round` 求和不等于 total、非法码名；
  6. `outcome=registered` 但缺 `drawing`/`review`，或 `p1>0`；
  7. `evidence` 少于 2 条、路径不存在、sha 不符、重复路径；
  8. 未知的顶层/嵌套键被拒。
- 目标命令与证据（写进 `dispatch/RUN10-FIX/run/NN-*.out`）：
  - `py -m unittest tests.test_worker_contract.Teaching -v`
  - `py -m unittest tests.test_worker_contract -v`（如果太慢，至少 Teaching + 文件内相关类，并在报告说明）

## 文档要求

- `docs/WORKER.md` 的 Teaching 段补：`rerun.record` 必须绑定 `codist/run-baseline@2`；
  `wall_hits` 是非零门禁调用数；记录与 evidence 的 sha256 可复算；旧两字段形状拒绝。
- `docs/DISPATCH-TEMPLATE.md` 的“里程碑收口”条补一句同样口径。
- 不改标题层级（`##`/`###` 数量会进 `Docs` 测试）。

## 报告与收据

- `dispatch/RUN10-FIX/report.md`：首行 `STATUS: done`；≤1 屏；写清
  改了哪些文件、门现在拒绝什么/接受什么、测试命令与结果、**预期中的真实根 M7 红灯**、未证明事项。
- `dispatch/RUN10-FIX/receipt.md`：逐条命令 + 退出码 + 摘要；夹具记录与 evidence 的 sha256 值。
- 不再跑别的轮次，不发起评审；写完就停。
