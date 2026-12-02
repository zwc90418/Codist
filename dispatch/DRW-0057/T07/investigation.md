未写入 `dispatch/DRW-0057/T07/investigation.md`：本轮明确受“只读、不写盘”约束。以下为可直接落盘的完整裁定正文。

# AC-214 调查裁定

## 结论

1. `finding.adjudicated` 继续使用既有事件，不新开事件；`@2` 是 payload 内的显式 gate 分支。
2. `@2` 的机器必填面严格采用 PRD 原文：`schema`、`source`、`code`、`ruling`、`reason`、`artifact` 六个顶层键。
3. 操作员授权采用现有 `grant.recorded`，新增专用 `scope.kind="gate_adjudication@1"`；不把授权仅降级为字符串自证。
4. 新增纯 domain 模块 `src/codist/gate_adjudication.py`，目标不超过 360 行，ARCH 先登记 `planned`，落盘后再转 `existing`。
5. T07 的全部 AC-214 交付并入新的 repair 任务；不写 `task.skipped{kind:superseded}`，T07 保持未终态，不伪造完成。
6. 两处存量红分开派 `fix-only` 任务，不并入 AC-214，也不由督导直接手改代码。

## 1. `finding.adjudicated@2` 最终契约

### PRD 原文依据

- REQ-188：`prd/PRD-0001.md:2323-2330`
- AC-214：`prd/PRD-0001.md:6527-6556`

REQ-188 的权威表述是：

> 裁决沿用账本 `finding.adjudicated`，gate 来源走独立 `@2` 形状，v1 评审裁决仍按原字段解释。只对绑定制品哈希生效，注册、关图、收口共用纯函数且单列而不删原 finding；不可裁决闭集、`gate_wrong` 待办与 `review_wrong` 校准按 AC-214。

AC-214 明确要求：

> `schema=finding.adjudicated@2` 的 gate 分支，必填 `source=gate`、`code`、`ruling`、`reason`、`artifact{kind,id,rev,hash}`；不伪造 `fid`、不新开事件。

### `@2` 必填键

```json
{
  "schema": "finding.adjudicated@2",
  "source": "gate",
  "code": "E_ARCH_RATCHET_GROWTH",
  "ruling": "gate_wrong",
  "reason": "当前门禁基于已确认的历史额度误报，本次裁决只对该制品哈希生效",
  "artifact": {
    "kind": "drawing",
    "id": "DRW-0057",
    "rev": 9,
    "hash": "<64位小写sha256>"
  }
}
```

语义如下：

- `schema`：固定为 `finding.adjudicated@2`，用于与既有 v1 分流。
- `source`：固定为 `gate`；v1 评审裁决仍缺省或使用 `review` 语义。
- `code`：原始机器门禁码，必须逐字保留，不允许用文案、别名或伪造 `fid` 替代。
- `ruling`：只允许 `gate_wrong` 或 `review_wrong`。
  - `gate_wrong`：机器门禁误报；该 finding 可在当前同哈希消费路径中解除，但必须生成门禁待办。
  - `review_wrong`：评审结论误判；只进入 rubric 校准，不得解除机器 gate finding。
- `reason`：操作员裁决理由，非空字符串；不能替代 `code`。
- `artifact`：裁决绑定的唯一制品。
  - `kind`：制品种类。
  - `id`：制品标识。
  - `rev`：制品 revision，正整数。
  - `hash`：制品正文哈希，64 位小写十六进制。
  - `artifact.hash` 是制品哈希，不是 proof 文件哈希。

`@2` 不得包含 `fid` 或 `verdict`。这两个字段只属于旧 v1 评审裁决。

### 可选键

`@2` payload 不增加新的可选业务键。这样才能保持 AC-214 的六键最小面，并避免把授权、原 finding 或报告投影重新变成第二份事件契约。

既有 v1 分支保留当前可选键：

- `review_id`
- `adjudicator`
- `report_sha256`

这些键只在 v1 评审分支解释，不能使 gate `@2` 获得 v1 语义。

### 原 finding 原文保存方式

原 finding 原文不放进 `@2` 事件 payload；由四个消费入口的统一纯函数输出投影字段：

```json
{
  "kind": "gate_adjudication",
  "ruling": "gate_wrong",
  "code": "E_ARCH_RATCHET_GROWTH",
  "artifact": { "...": "..." },
  "finding": {
    "...": "当前消费入口产生的原 finding 原文"
  }
}
```

键名固定为 `finding`。要求：

- `finding` 使用当前消费入口产生的原始 finding 对象，不重新拼接文案。
- 报告中单列 `finding`，不得删除或覆盖原 finding。
- `@2` 事件只记录裁决事实；投影中的 `finding` 由同一 tick 的当前 finding 输入产生。
- 如果当前 finding 无法重算，必须阻断，不能用事件内自填文案冒充原 finding。

### 四处冲突的唯一解

#### `closure_debt.py:298-303`

现状只做：

- 检查 `schema`
- `_gate_binding`
- 检查 `source=gate`
- 检查 `ruling=gate_wrong`

唯一修改：

- 删除这里的独立裁决判断。
- 改为调用 `gate_adjudication.decide(...)`。
- `decide` 统一检查 artifact、code、grant、哈希和不可裁决闭集。
- `_gate_binding` 不再使用 proof 文件哈希作为制品哈希。
- proof 文件哈希只用于证明凭证文件本身未被改写。
- 通过后的结果在 `_disposition` 返回 `kind="gate_adjudication"` 投影，并带 `finding=dict(row)`。

当前 `closure_debt.py:301` 把 `evidence["sha256"]` 传给 `_gate_binding`，这是同哈希语义错误：proof 哈希不能等同于制品哈希。应改为用当前债行的 `artifact.hash`，并由 domain 函数再次核对当前制品正文哈希。

#### `ledger_core.py:427`

当前除了 `drawing.activated` 与 `evidence.waived` 外统一返回 `E_SEGMENT_TAMPERED`。

唯一修改：

```python
code = (
    "E_LEDGER_SCHEMA"
    if event_type in ("drawing.activated", "evidence.waived", "finding.adjudicated")
    else "E_SEGMENT_TAMPERED"
)
```

理由：已登记的 `finding.adjudicated@2` 形状错误属于 payload schema 错误，不是账本哈希链损坏。

#### `tests/test_event_payload_shapes.py:390`

同步把 `finding.adjudicated` 加入 `E_LEDGER_SCHEMA` 例外集合。该测试不能继续把已登记的 `@2` malformed payload 判作 `E_SEGMENT_TAMPERED`。

#### `tests/test_m10_debt.py:381-390`

当前用六个 `@2` 字段直接写 invalid payload，却仍断言缺 `fid`/`verdict`。这是旧 v1 断言。

唯一修改：

- 将测试名改为 `test_malformed_gate_adjudication_fails_real_reader`。
- 保留六键 payload，但删除其中一个 `@2` 必填键，例如 `artifact`。
- 断言真实读者报告 `closure_debt` 阻断。
- 断言拒绝码为 `E_LEDGER_SCHEMA`。
- 不再断言缺 `fid` 或 `verdict`。

#### `review_debt.py:1336`

不改生产逻辑。当前 `_ledger_fids` 只读取 `payload.fid`，无 `fid` 的 `@2` 不会进入旧评审索引，已经满足 AC-214/c5。

新增正例只需证明：

- v1 事件仍进入 `adjudicated_ids`。
- `@2` 事件没有 `fid`，不污染旧 `fid` 集合。

## 2. 操作员授权绑定

### 裁定

新增：

```json
"scope": {
  "kind": "gate_adjudication@1",
  "artifact": "drawing/DRW-0057@9:<64位制品哈希>",
  "code": "E_ARCH_RATCHET_GROWTH"
}
```

授权仍通过现有 `grant.recorded.authorization` 保存操作员的 `capability_ref` 字符串。

### 原因

只校验 `capability_ref` 字符串不够：

- 无法证明授权对象是当前制品。
- 无法证明授权针对当前 gate code。
- 通用授权可能被跨对象、跨 code 复用。
- 会把能力清单降级为文案匹配。

新增 `scope.kind` 的代价小于把授权逻辑散落在 `closure_debt`、注册、关图和收口四处。`ledger_shapes.GRANT_SCOPE_FIELDS` 当前在 `src/codist/ledger_shapes.py:394-402`，新增一项：

```python
"gate_adjudication@1": Shape(
    _requires(artifact=str, code=str),
)
```

domain 层按以下条件匹配有效授权：

1. `grant.recorded` 的 `object.kind/id/revision` 与 `artifact.kind/id/rev` 一致。
2. `scope.kind == "gate_adjudication@1"`。
3. `scope.artifact == artifact_ref(artifact)`。
4. `scope.code == payload["code"]`。
5. 授权未过期、未撤销。
6. 当前对象只有一个有效匹配授权；零个或多个都拒绝。

不增加 `authorization_seq` 或 `capability_ref` 到 `@2` payload，避免扩大 PRD 明确的六键面。授权事实保留在 `grant.recorded`，事件通过对象、制品和 code 唯一绑定。

## 3. 最小真实消费接线

新增模块：

```text
src/codist/gate_adjudication.py
```

职责：

- `@2` 形状分流后的 domain 判定。
- 不可裁决闭集判定。
- grant 投影与授权匹配。
- 当前制品哈希绑定。
- `gate_wrong` / `review_wrong` 投影。
- 原 finding 保存为投影字段 `finding`。
- 门禁待办和第三次升级简报的纯计算。

该模块不得读文件、写账本、读墙钟或直接调用 CLI。

建议公共函数：

```python
decide(...)
fold_findings(...)
gate_wrong_todos(...)
brief_escalations(...)
```

### 四个真实入口

| 入口 | 落点函数 | 增量上限 | 目标行数 |
|---|---|---:|---:|
| 注册 | `src/codist/drawing.py:312` `check_file`，正式注册分支在 `:1650-1654` | +24 | 1700 |
| 关图 | `src/codist/drawing.py:1194` `close_drawing`，锁内复核区 `:1218-1224` | 计入上项 +24 | 1700 |
| 收口 | `src/codist/closure.py:1099` `_collect_fixed`，`findings` 形成后、`apply_milestone_waivers` 前 | +18 | 1515 |
| 收口投影 | `src/codist/closure_model.py:883` `summary_entries` / `:919` `decision_summary` | +20 | 950 |
| 升级简报 | `src/codist/supervisor_brief.py:171` `extract_context`，`render_brief` 使用投影 | +20 | 420 |
| 债务消费 | `src/codist/closure_debt.py:278` `_disposition` | +20 | 450 |

注册与关图必须分别调用同一 domain 函数，不能只在 `closure_debt` 做假消费。收口必须在 `_collect_fixed` 的真实 findings 汇总后调用，摘要只负责展示 domain 返回的 `finding`/`todo`/`calibration` 投影。

### ratchet 分配

以下 `from` 使用本轮 `codist.arch headroom` 实测值，不使用旧事件中的历史 `from`：

| 文件 | 实测 from | 目标 to | 增量 | 上限计算 |
|---|---:|---:|---:|---:|
| `ledger_shapes.py` | 597 | 640 | +43 | `max(597,400)+200=797` |
| `closure.py` | 1497 | 1515 | +18 | `max(1497,400)+200=1697` |
| `drawing.py` | 1676 | 1700 | +24 | `max(1676,400)+200=1876` |
| `closure_model.py` | 930 | 950 | +20 | `max(930,400)+200=1130` |
| `closure_debt.py` | 430 | 450 | +20 | `max(430,400)+200=630` |
| `supervisor_brief.py` | 400 | 420 | +20 | `max(400,400)+200=600` |

每笔 `ratchet.allocated` 均使用：

```json
{
  "grant_seq": 1466,
  "limit": 400,
  "milestone": "M10A",
  "from": "<上表实测 from>",
  "measured_from": "<同一实测 from>",
  "to": "<上表目标 to>"
}
```

`review_debt.py` 保持 1985 行，不申请额度；其 v1 读取逻辑不需要改。

新模块目标为 360 行，硬上限 400 行。它不复用现有超额文件额度；ARCH 先登记 `planned`，落盘后由督导执行 `arch register` 转 `existing`。

## 4. amend 与任务裁定

### ARCH 前置

在任何 worker 写新模块前，督导先完成：

1. ARCH 增加 `gate_adjudication`：
   - `component: gates`
   - `layer: domain`
   - `status: planned`
2. 在 ARCH 的 M10 target module 列表登记同一模块。
3. 通过 `arch check`，确认不是 `E_ARCH_MODULE_UNMAPPED`。
4. worker 落盘后，再执行 planned→existing 的 ARCH 注册流程。

worker 不写 `arch/ARCH-0001.md`。

### 新任务 T14

```text
task_id: T14
kind: repair
title: AC-214 同哈希门禁裁决契约与真实消费接线
depends_on: ["T06"]
traces:
  req_refs: ["REQ-188"]
  ac_refs: ["AC-214"]
```

写集：

```text
src/codist/gate_adjudication.py
src/codist/ledger_shapes.py
src/codist/ledger_core.py
src/codist/drawing.py
src/codist/closure.py
src/codist/closure_model.py
src/codist/closure_debt.py
src/codist/supervisor_brief.py
tests/test_m10_adjudication.py
tests/test_event_payload_shapes.py
tests/test_m10_debt.py
```

T14 整体继承 T07 的 D-27 至 D-30 和 C-26 至 C-30，不再把 T07 的空写集当作施工合同。

T07 处理规则：

- 不写 `task.skipped`。
- 不写 `kind=superseded`。
- 不写伪造的 `task.completed`。
- T07 保持当前未终态。
- T14 成为 AC-214 的实际施工与验收任务。
- 已完成的后继任务不回填、不重写、不制造替代链。

### 新任务 T15

```text
task_id: T15
kind: fix-only
title: 修复评审债清单基线红
depends_on: ["T06"]
```

写集仅：

```text
tests/support.py:64-<EXPECTED_DEBT_OUTSTANDING 末行>
```

施工要求：

- 不改 `reviews/REVIEW-DEBT.json`。
- 不把期望值改成 `>=`、子集或运行时自推导。
- 以 `review_debt.rows(ROOT)` 的当前真实枚举为依据，把 `EXPECTED_DEBT_TOTAL` 从 76 同步为 81。
- 同步 `EXPECTED_DEBT_OUTSTANDING` 的真实有序未清列表。
- 只解决 `81 != 76`，不顺手改评审债语义。

### 新任务 T16

```text
task_id: T16
kind: fix-only
title: 补齐 current.jsonl 引用登记
depends_on: ["T06"]
```

写集仅：

```text
tests/test_plan_segments.py:24-89
```

施工要求：

- 不改生产代码。
- 对 43 处、分布 11 个文件的引用逐一分类。
- 仅把合法的显示文案、临时根夹具或直接访问登记到：
  - `DIRECT_ACCESS_ALLOWLIST`
  - `DISPLAY_REFERENCES`
- 不用通配符放行。
- 不删除测试中的保护断言。
- 不改 `current.jsonl` 本身。

T15 与 T16 不能合并，因为它们的变更理由不同：一个是评审债基线，一个是账本段访问登记。

## 5. 两处存量红的处置归属

| 红项 | 处置任务 | 唯一写集 | 不允许督导手改 |
|---|---|---|---|
| `REVIEW-DEBT.json` 81 行、期望 76 | T15 | `tests/support.py` | 不改债表、不删债、不改生产逻辑 |
| `current.jsonl` 未登记引用 | T16 | `tests/test_plan_segments.py` | 不改 11 个生产/测试引用文件 |

两个任务都必须有：

- `prompt.md`
- 证据命令
- worker 自评审
- 评审落盘后的 `report.md`
- 只改声明写集

督导只负责派工和验收，不直接修改 `tests/support.py` 或 `tests/test_plan_segments.py`。

## 6. 施工顺序与验收映射

### 施工顺序

1. 督导先按现有 M2 缺口清单、设计复核未完成项和交接状态复核本轮缺口。
2. 预登记 ARCH `gate_adjudication` 为 `planned`。
3. 准备 DRW-0057 rev10 候选稿，加入 T14、T15、T16。
4. 用 `drawing amend --reason repair --of 9 --apply` 注册 amend；候选稿先进入正本。
5. 使用当前实际时间补齐：
   - `task.activated`
   - `drawing.activated`
6. 只派 T14/T15/T16；不派原 T07 继续写旧写集。
7. T14 完成后执行 planned→existing 的 ARCH 注册。
8. T15、T16 分别清理两处存量红。
9. 执行 C-26 至 C-30。
10. 执行注册、关图、收口真实入口正例。
11. 最后由督导按报告和证据验收，不代 worker 修改。

### C-26 至 C-30

| 用例 | 证明命令 | 必须证明 |
|---|---|---|
| C-26 | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_adjudication_unblocks_same_hash` | grant、`@2`、同制品同哈希同码解除；原 finding 仍在 `finding` 字段 |
| C-27 | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_adjudication_bound_to_hash` | 制品改一个字节后所有消费路径失效，报告 `E_FIELD_MISSING`，原债保留 |
| C-28 | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_unadjudicable_codes_rejected` | 完整性、CAS、哈希绑定、认证、capability、REQ-178 四禁区全部拒绝 |
| C-29 | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_gate_wrong_creates_todo` | 每笔 `gate_wrong` 有 owner/due；同码第三次升级；`review_wrong` 只进校准；回放幂等 |
| C-30 | `py -X utf8 -m unittest tests.test_m10_adjudication.Adjudication.test_legacy_events_still_valid` | v1 `fid/verdict/reason`、评审消费、`ledger verify --full` 全部不变；`@2` 无 fid 不污染旧索引 |

### 三处真实消费路径

注册正例必须调用真实入口：

```text
py -X utf8 -m codist.drawing register drawings/DRW-0057.md --stage full --root .
```

关图正例必须调用真实入口：

```text
py -X utf8 -m codist.drawing close drawings/DRW-0057.md \
  --reason "<reason>" \
  --capability-ref "<operator-ref>" \
  --root .
```

收口正例必须调用真实入口：

```text
py -X utf8 -m codist.closure check --milestone M10A --root . --now <带时区实际时间>
py -X utf8 -m codist.closure confirm --milestone M10A --root . --now <带时区实际时间>
```

C-26 必须在同一个隔离夹具中分别确认注册、关图、收口三个真实入口都通过 `gate_adjudication`，不能只调用 `_disposition` 或债务测试夹具代证。

## 7. 三个最高风险和早期信号

### 风险一：把 proof 哈希误当制品哈希

早期信号：

- C-27 改制品正文一个字节仍然放行。
- `payload.artifact.hash == evidence["sha256"]`。
- `closure_debt.py` 仍把 `evidence["sha256"]` 传入 `_gate_binding`。

处置：proof 哈希只验证 proof 文件；制品哈希必须来自当前注册制品并在 domain 内重算。

### 风险二：授权仍是字符串自证或误匹配通用 grant

早期信号：

- 没有 `scope.kind="gate_adjudication@1"` 也能放行。
- 同一个 grant 可用于不同 code 或不同 revision。
- 两条有效授权同时存在时仍静默选第一条。

处置：严格匹配对象、artifact ref、code、有效期和撤销状态；零条或多条都拒绝。

### 风险三：T07 被错误写成 superseded

早期信号：

- amend 后出现 `task.skipped.kind=superseded`。
- `drawing check` 报 `E_DEPEND_SKIPPED`。
- `superseded_by` 最终指回 T07 或形成自环。
- 新任务只改了 `depends_on`，却没有承接 C-26 至 C-30 的完整 traces 和写集。

处置：T07 不写 skip、不写假完成；T14 明确承接完整 AC-214 交付，T15/T16 独立承接两处存量红。