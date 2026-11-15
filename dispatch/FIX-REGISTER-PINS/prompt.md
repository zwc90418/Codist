# 统一注册门的 `@2` 判定（arch / milestones / drawing 还认不出，且「先评审后注册」被死锁）

你是本仓施工 worker。只做这一件事：让 `arch` / `milestones` / `drawing` 三处注册门接受 `codist/review@2` 报告，并解开「要评审先注册、要注册先评审」的死锁。**不要问我问题**（见硬规矩 6）。

## 已复现的事实（2026-11-16 01:40，可复核）

1. `py -m codist.arch register arch/ARCH-0001.md`（真实 `reviews/ARCH-0001.rev18.review.json`，`conclusion=pass`，`input.artifact.sha256` 与 `arch/ARCH-0001.md` 字节一致）被拒：
   ```
   E_REVIEW_RECORD_INCOMPLETE /artifact: artifact 必须恰好是 ['hash','id','kind','rev']
   E_REVIEW_RECORD_INCOMPLETE /: 评审记录缺 ['scope']
   ```
   根因：`src/codist/arch_register.py:233`（`_placeholder_findings`）走 `review_placeholder.require_record`，只认 legacy 记录/占位。
2. 同样的调用面还有 `src/codist/milestones.py:591`（`_review_gate`）与 `src/codist/drawing_arch_pin.py:547`。
3. PRD 那处已修好（commit `4bd3c89`）：`src/codist/prd.py:419-546` 的 `_review_gate` / `_review_artifact` / `_review_checks_gate` 把 `@2` 报告交给 `review_checks.gates`。**这是要抽成共享模块的样板**，不是要复制一份。
4. **第二道结构性问题**（只修第 1 条还不够）：`review_checks._check_claimed_binding` 对 `kind != "prd"` 会调
   `review_store.registered_upstream_pins(root, kind, id, rev)` 取"必需上游 pin"；该函数只读**已注册快照**。
   于是新版本（ARCH rev18、MILESTONES rev23、任何新图纸）在注册前永远拿不到必需 pin：
   ```
   E_FIELD_MISSING /input/pins: 读不出 arch ARCH-0001 rev18 的必需上游 pin
   （arch ARCH-0001 rev18 没有注册记录（已注册 [3..17]）：先注册该版本再评审）
   ```
   PRD 不受影响，因为 `kind == "prd"` 直接跳过必需 pin。实测：`review_checks.bind_inputs` 对已注册的 PRD rev32 也会判 `E_REVIEW_RECORD_STALE`（它拿 `prd/PRD-0001.rev32.json` 封套字节比 `prd/PRD-0001.md`），所以**不能**靠 `bind_inputs` 这条路解决注册门，注册门看的是 `_check_claimed_binding`。
5. `_check_claimed_binding` 还要求 `artifact.scope` 非空（`{anchors,req_refs,ac_refs,tasks}` 至少一项非空），并且 `_check_coverage(scope, report.coverage)` 逐项零缺。

## 要做的改动（一处判定，四处接线）

### A. 新模块 `src/codist/review_record_gate.py`

单一入口：

```python
def gate(root, *, kind, artifact_id, revision, path=None, snapshot=None,
         pins=None, scope=None, now=None) -> list[dict]:
```

- 读 `reviews/<id>.rev<rev>.review.json`：
  - `schema == "codist/review@2"` → 造独立 artifact `{kind,id,rev,label,path,sha256,bytes_len,scope}`（`sha256`/`bytes_len` 取 `snapshot`，无快照才读 `path`，读不到就 fail-closed），调
    `review_checks.gates(root, report=..., artifact=..., required_pins=pins, now=now)["registration"]`：
    `verdict in review_schema.PASSING_CONCLUSIONS` → `[]`；否则原样返回该 gate 的 findings（把 `fix` 字段丢掉，与现有调用面形状一致）。
  - 其它（legacy 记录 / `.placeholder.json` / 都没有）→ 原样 `review_placeholder.require_record(...)`，历史行为一字不变。
- 名字/签名之外的实现自由度归你，但**判定只有 `review_checks.gates` 一处**：不许在新模块里写第二张 P0–P3 表、第二种 stale 判定。

### B. `review_checks.gates` 接受显式必需 pin

加关键字参数 `required_pins: Any = None`，透传到 `_check_claimed_binding`：
- 给了（list）→ 用它逐条走 `_required_pin_missing`，**不再**调 `registered_upstream_pins`；
- 没给 → 保持现状（已注册版本读快照）。
这就是解开死锁的那一刀：pin 的事实来源是**本次要注册的机器块自己声明的上游**，不是还没写出来的快照。

### C. 三处接线（pins 与 scope 都由被注册机器块算，不猜、不读快照）

- `arch_register.py`：`pins=[{kind:"prd", id:block["prd"]["id"], rev:..., hash:...}]`；
  `scope.req_refs` = 本版 `components` 全部 `req_refs` 并集 **减去** 上一已注册 revision（读 `arch/ARCH-0001.rev<prev>.md` 并解析；读不到就 fail-closed）的并集；`anchors`/`ac_refs`/`tasks` = `[]`。`path`/`snapshot` 用注册入口锁内首次读入的那份。
- `milestones.py`：`pins` = `block["prd"]` 与 `block["arch"]` 两条；`scope.req_refs` = 计划里所有里程碑 `req_refs` 的并集（`E_MS_REQ_ORPHAN` 保证它是 PRD 全集）；`ac_refs`/`anchors`/`tasks` = `[]`。
- `drawing_arch_pin.py`：`pins` = 图纸机器块里的 PRD pin 与 ARCH pin（字段名按该文件现有读取逻辑，别发明）；`scope` = 该图 `traces` 的 `req_refs`/`ac_refs` 与任务 id 列表。
- `prd.py`：改为调用共享模块（行为不变，`tests/test_prd_register_review_gate.py` 的 t1–t7 断言一字不改，必须继续全绿）。

### D. 不许做的事

- 不许改 `review_store.registered_upstream_pins` 的语义，也不许在它里面"读不到就编 pin"。
- 不许用 `--no-placeholder` 或任何跳门开关做验证。
- 不许改 `arch/ARCH-0001.md`、`reviews/ARCH-0001.rev18.review.json`、`docs/MILESTONES.draft.md`、`drawings/`（它们是我的验收对象）。

## 测试（必须真跑；放 `tests/test_review_record_gate.py`）

临时根 + 假账本/假注册表，不碰真实 `ledger/`、`prd/REGISTRY.json`、`arch/REGISTRY.json`、`reviews/`。

- t1 arch：`@2` `conclusion=pass`、rev18 **尚未注册**、pin 指向已注册 PRD → `arch register` 成功、账本恰好多一条 `arch.registered`。（这条是死锁修复的核心证据）
- t2 arch：`@2` 带未闭环 P1 → 拒绝，码来自 `gates`（不是 `E_REVIEW_RECORD_INCOMPLETE`），无事件。
- t3 arch：`@2` 的 `input.artifact.sha256` 与文件字节不符 → 拒绝（`E_REVIEW_RECORD_STALE` 或 gate 等价码），无事件。
- t4 arch：报告缺 `prd` pin（或 hash 与已注册 PRD 不符）→ 拒绝，且拒绝码来自 pin 判定。
- t5 arch：`artifact.scope` 为空（req_refs 空）→ 拒绝（`/artifact/scope`）。
- t6 milestones：同 t1 形状（新 rev 未注册 + `@2` pass → 放行）；t7 milestones：pin 的 arch hash 不符 → 拒绝。
- t8 drawing：同 t1 形状（新 rev 未注册 + `@2` pass → 放行）；t9 drawing：缺 ARCH pin → 拒绝。
- t10 legacy 不回归：只有 `.placeholder.json` → 放行；legacy `@1` 记录 → 放行；并证明这两条**没有**调 `review_checks.gates`（monkeypatch 计数）。
- t11 prd 不回归：`tests/test_prd_register_review_gate.py` t1–t7 原断言全绿（可另跑，不必复制）。
- t12 单一判定：`@2` 路径下 `review_checks.gates` 恰好被调用一次。

## 验收命令

```bat
set PYTHONPATH=src
py -m unittest tests.test_review_record_gate
py -m unittest tests.test_prd_register_review_gate tests.test_prd_register tests.test_prd_register_baseline
py -m unittest tests.test_artifact_review tests.test_review_placeholder tests.test_prd_review_waiver tests.test_review_record
py -m unittest tests.test_milestone_arch_gate tests.test_milestones tests.test_milestones_confirm
py -m unittest discover -s tests -t .
py -m codist.doctor --skills
```

全量套件的失败逐条归因（`src/` 可能还有我从别处带进来的改动；如实写）。真实仓库的 `arch register` / `milestones confirm` / 图纸注册由我跑，你不要跑。

## 硬规矩

1. 只写：`src/codist/review_record_gate.py`（新）、`src/codist/prd.py`、`src/codist/arch_register.py`、`src/codist/milestones.py`、`src/codist/drawing_arch_pin.py`、`src/codist/review_checks.py`、`tests/test_review_record_gate.py`（新）、`dispatch/FIX-REGISTER-PINS/**`。不 Git、不动账本/注册表/制品。
2. 不伪造证据：不把没跑的写成已跑；`gates.log` 只许命令追加，人工补记带 `ANNOTATION` 且不写精确时刻。
3. 报告只在评审产物落盘后写（`report.md` 首行 `STATUS: done`）；否则只写 `blocked.md`。
4. 不许为过门删断言、放宽既有判定、删 legacy 兼容。
5. 改动面要小：能不改 `drawing_arch_pin` 就不改；必须先读该文件里 pin 的真实字段名。
6. **不许用 `ask_user_question` 或任何需要人回答的工具**：卡住就写 `blocked.md`（`STATUS: blocked` + 卡在哪条规则），然后停。这一轮是我在夜间无人值守跑的。

## 自评审（必须）

题目 `dispatch/FIX-REGISTER-PINS/review-task-r1.md`，只读、不跑测试套件：

```bat
Get-Content dispatch/FIX-REGISTER-PINS/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/FIX-REGISTER-PINS/codex-r1.md -
```

P0/P1/P2 修完再复审（`codex-r2.md`），直到归零。

## 回执

`report.md` 写：改了哪几行（file:line）、t1–t12 结果、定向用例结果、全量套件 tests/失败数与逐条归因、评审计数与落盘文件对应、`required_pins` 如何解开死锁（贴关键 diff）、明确没碰的目录与「没 Git」。
