# 自评审题目 r1：统一注册门的 `@2` 判定（FIX-REGISTER-PINS）

你是独立评审者。**只读、不跑测试套件**（本仓工作树处于验收前状态：`arch/ARCH-0001.md`
已是 rev18 但 rev18 未注册、`reviews/P2-DEBT.json` 有 4 条未清 P2、`docs/PROGRESS.md`
落后于 PRD rev32，跑全量会得到与本次改动无关的红）。不要 Git、不要改文件。只按下面的
合同评这一轮改动，输出 P0/P1/P2（P3 可选），每条给 `file:line`、证据、可执行修法。

## 本轮任务合同（摘自派工 prompt）

1. 让 `arch` / `milestones` / `drawing` 三处注册门接受 `codist/review@2` 报告，并解开
   「要评审先注册、要注册先评审」死锁。PRD 注册门已有同类修复（commit `4bd3c89`），
   本轮要把 `_review_gate` / `_review_artifact` / `_review_checks_gate` 抽成**共享模块**，
   不是复制第二份判定。
2. 判定只能有一处：`review_checks.gates`。不许在新的共享模块里写第二张 P0–P3 表、
   第二种 stale 判定。
3. `review_checks.gates` 新增 `required_pins: Any = None`：
   - 给了 list → 逐条走 `_required_pin_missing`，**不再**调
     `review_store.registered_upstream_pins`（它只读已注册快照，新版本注册前不存在）；
   - 没给 → 保持旧行为。
4. 三处接线的 pins / scope 都由**本次要注册的机器块**算：
   - ARCH：pin = `block["prd"]`；scope.req_refs = 本版 components 的 req_refs 并集
     **减去上一已注册 revision** 的并集（读 `arch/<id>.rev<prev>.md`，读不到 fail-closed）；
   - 里程碑：pins = `block["prd"]` + `block["arch"]`；scope.req_refs = 计划里所有
     里程碑 req_refs 的并集；
   - 图纸：pins = 顶层 `prd` + `architecture.arch`（沿用文件现有字段名
     `{arch_id,revision,hash}`）；scope = 任务 `traces` 的 req_refs/ac_refs + task_id 列表；
   - PRD：改调共享模块，`tests/test_prd_register_review_gate.py` t1–t7 断言不变。
5. legacy（`.placeholder.json` / `@1` 记录）必须原样走
   `review_placeholder.require_record`，历史行为不变；不许删 legacy 兼容或放宽判定。
6. 测试：`tests/test_review_record_gate.py` 覆盖 t1–t12（arch 死锁修复、P1 拒绝、
   stale sha、缺/错 pin、空 scope、milestones 放行与 arch hash 不符、drawing 放行与缺
   ARCH pin、legacy 不回归且不调 gates、@2 路径 gates 恰好一次）。t11 由既有
   `test_prd_register_review_gate` 覆盖，不复制断言。

## 改动清单（请逐处读）

- 新增 `src/codist/review_record_gate.py`：唯一入口
  `gate(root, *, kind, artifact_id, revision, digest=None, path=None, snapshot=None,
  pins=None, scope=None, now=None, legacy_fix="")`。`@2` 造独立 artifact 后调
  `review_checks.gates(...)["registration"]`；其它走 `require_record`。
  `pins`/`scope` 可传零参函数，只在 `@2` 路径求值（legacy 不因新读盘判红）。
- `src/codist/review_checks.py`：
  - `gates(..., required_pins=None)` 透传；
  - `_check_claimed_binding(..., required_pins=None)`：显式 list 优先，未给保持
    `registered_upstream_pins`；
  - `binding_report`：里程碑“本次要确认的 rev 还没有 `milestones.confirmed`”时跳过
    计划绑定（事件在门之后才写，结构上无法核对）；已注册版本行为不变。
- `src/codist/arch_register.py`：`load` 拆出 `load_text`（注册入口只读一次盘，
  同一份 bytes 既校验又交门）；`_placeholder_findings` 改调共享门；新增
  `_upstream_pins` / `_review_scope`（上一版差集）。
- `src/codist/milestones.py`：`_review_gate` 改调共享门，新增 `_upstream_pins` /
  `_review_scope`；`confirm` 把同一次读入的草案 bytes 传入；打印 findings 时容忍
  没有 `fix` 字段（`@2` gate findings 不带宽泛 fix）。
- `src/codist/drawing_arch_pin.py`：`check_impact_gate` 的评审占位段改调共享门；
  新增 `_review_pins` / `_review_scope`（任务 traces）。
- `src/codist/prd.py`：`_review_gate` 改调共享门；删掉本轮被共享模块取代的
  `_review_artifact` / `_review_checks_gate`。
- 新增 `tests/test_review_record_gate.py`。

## 重点怀疑面（请逐条判）

1. **单一判定**：`@2` 路径是否真的只经 `review_checks.gates`？有没有在新模块/接线里
   另写 severity、stale、coverage 或“pass 就放行”的第二份条件？
2. **死锁**：新版本未注册时，必需 pin 是否完全来自本次机器块？有没有任何路径仍然
   回落到 `registered_upstream_pins` 或已注册快照，从而把死锁留在某一种 kind？
3. **legacy 不回归**：占位/`@1` 记录是否仍逐字走 `require_record`？`@2` 才求值的
   scope/pins 函数会不会在 legacy 路径被意外调用（ARCH 读上一版快照）？
4. **fail-closed**：`snapshot` 读不到 / 根外 path / 上一版 ARCH 快照读不到 / 显式
   pin 形状坏 / scope 为空，是否都拒绝而不是跳过或当空集合？
5. **放行面**：`verdict in PASSING_CONCLUSIONS` 是否足够？`pass-with-notes` 的债务/
   P2 路径有没有被绕过？显式 `required_pins` 是否会让“报告删掉某条必填 pin”反而通过？
6. **里程碑计划绑定**：`binding_report` 对“未注册 rev 跳过”是否只影响注册前置态，
   会不会放过已注册版本被改计划正文的 stale？`now` / owner / due 是否仍生效？
7. **PRD 行为不变**：`test_prd_register_review_gate` t1–t7 是否仍应全绿？`now` 仍取
   `confirmation.at`？根外 target 仍拒？`snapshot` 仍是锁内首次读入字节？
8. **测试质量**：t1–t12 是否真的断言账本副作用/拒绝码/无事件，而不是只断言返回非空？
   t10 是否真的证明 legacy 不调 gates？t5 的“空 scope”是否由机器块差集真实产生？
9. **范围**：有没有改到 `arch/ARCH-0001.md`、`reviews/ARCH-0001.rev18.review.json`、
   `docs/MILESTONES.draft.md`、`drawings/`、账本、注册表？有没有 Git 操作？

## 已知的四点实现取舍（请判是否可接受，不要只复述）

1. `gate` 比派工签名多一个 `digest` 关键字：legacy 分支的
   `review_placeholder.require_record` 必须有本次制品的注册 hash 才能核“占位/记录
   指向的是不是这一版”；没有它 legacy 行为无法保持不变。四处在调用点都传入。
2. `gate` 多一个 `legacy_fix`：里程碑门历来给每条 legacy 拒绝附 `fix:` 行；只装饰
   legacy 分支，`@2` findings 保持 gate 原样（派工要求“把 fix 丢掉”）。
3. `binding_report` 对里程碑未注册 rev 跳过计划绑定：`milestones.confirmed` 在门之后
   才写，跳过是注册前置态的唯一自洽解；已注册 rev 仍走原 `review_store.binding`。
4. `tests/test_audit_fixes.py::test_c6_pass_with_notes_registrable` 的夹具是一份
   **假** `codist/review@2`（顶层 `artifact`/`issues`/`review_id`/`round`/`scope`，
   `input` 只有 `combined_sha256`/`materials`，`stage="S3"`、coverage 用
   `reqs`/`acs`）：旧 arch 门把它当 legacy 记录读才通过。本轮按合同把 `@2` 交给
   `review_checks.gates` 后它被正确拒绝；该测试夹具需要迁移成真实 `@2` 报告
   （本轮硬规矩 1 不允许改 `tests/test_audit_fixes.py`）。

## 输出格式

```
P0（阻断）| P1（必须修）| P2（应修）| P3（可选）
- file:line — 问题一句话
  evidence: 具体代码/行为/反例
  fix: 可执行下一步
```

最后给一句总判：`pass` / `pass-with-notes` / `fail`，以及 P0/P1/P2 计数。
