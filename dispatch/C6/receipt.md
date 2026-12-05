# C6 收据：源码越层增量门

## 判据与证据

| 判据 | 实现位置 | 可复核证据 |
|---|---|---|
| AST 递归扫描源码，按模块 ID 对照 ARCH 声明的层与 `depends_on`；同层放行 | `src/codist/arch_layers.py:183`、`:202` | `run/01-inventory.out` 逐条记录位置、目标层和允许层；`tests/test_arch_layer_imports.py:66` 覆盖导入形态。 |
| 未登记边拒绝；`due < revision` 拒绝；未过期不出 finding；导入消失仅告警 | `src/codist/arch_layers.py:220`、`:256` | `run/03-negatives.out`：ARCH 字节不变，仅改源码或例外；定位 `arch_schema → sibling` 和导入行。 |
| 基线每条必须有 owner、期限、理由；坏输入失败关闭 | `src/codist/arch_layers.py:227`；`arch/layers-allowlist.json:1` | `run/01-inventory.out` 与基线 49/49 一一匹配；`run/04-target-tests.out` 含坏基线、坏源码和到期边界。 |
| `@4` 的 check/register 共用门；保留原自报及其他门禁 | `src/codist/arch_register.py:219`；`src/codist/drawing_codes.py:685` | `run/02-arch-check.out`：退出 0，0 阻塞，0 条 `W_ARCH_LAYER_IMPORT_STALE`；`run/04-target-tests.out`：47 项通过，4 个新码全部进入 `KNOWN_REJECT_CODES`。 |

## 待办对照

| 范围 | 处置 |
|---|---|
| AC-104.4 / `G-ARCH-LAYER-SCAN` | 本轮关闭源码扫描缺口，`arch/ARCH-0001.md:2451` 只更新该条的现状与剩余目标。 |
| 存量依赖收敛 | 仍是 M3 期限的既有欠账，owner 为 `supervisor`；`M3` 在本基线按 ARCH rev20（含）到期，rev21 开始阻塞仍存在的越层边。 |
| AC-104.3 / `G-3`、其它既有缺口和 `DRW-0008` 迁移 | 本轮不做：只授权新增源码越层门，不改时钟规则、其它缺口、图纸或注册状态。 |

## 基线清单

49 条均为 `owner=supervisor`、`due=M3`。各行的理由 `R` 为「ARCH rev20 存量，G-ARCH-LAYER-SCAN 收敛项」。`arch_clock → drawing` 已不在实际源码中，未登记为例外；原 `G-LAYER-EDGE-3` 照授权保持不变。

- `arch_impact → arch_snapshot`：`arch_impact.py:31 target=io | allowed=['domain']`；R。
- `arch_impact → ledger_store`：`arch_impact.py:1484`、`arch_impact.py:1677 target=io | allowed=['domain']`；R。
- `arch_register → arch_clock`：`arch_register.py:22 target=io | allowed=['domain']`；R。
- `arch_register → arch_evidence`：`arch_register.py:22 target=io | allowed=['domain']`；R。
- `arch_register → arch_snapshot`：`arch_register.py:23 target=io | allowed=['domain']`；R。
- `arch_register → ledger_store`：`arch_register.py:26 target=io | allowed=['domain']`；R。
- `arch_register → review_store`：`arch_register.py:331 target=io | allowed=['domain']`；R。
- `checklist → drawing_registry`：`checklist.py:608 target=io | allowed=[]`；R。
- `claims_check → claims_store`：`claims_check.py:13 target=io | allowed=['domain']`；R。
- `closure → __main__`：`closure.py:326 target=cli | allowed=['domain']`；R。
- `closure → ledger_store`：`closure.py:25 target=io | allowed=['domain']`；R。
- `dispatch → ledger_store`：`dispatch.py:25 target=io | allowed=['domain']`；R。
- `drawing_arch_pin → arch_impact`：`drawing_arch_pin.py:27 target=service | allowed=['domain']`；R。
- `drawing_arch_pin → review_record_gate`：`drawing_arch_pin.py:578`、`drawing_arch_pin.py:601 target=service | allowed=['domain']`；R。
- `drawing_audit → drawing`：`drawing_audit.py:33 target=cli | allowed=['domain']`；R。
- `drawing_audit → drawing_registry`：`drawing_audit.py:47 target=io | allowed=['domain']`；R。
- `drawing_audit → ledger_store`：`drawing_audit.py:49 target=io | allowed=['domain']`；R。
- `drawing_audit → prd_registry`：`drawing_audit.py:50 target=io | allowed=['domain']`；R。
- `drawing_checks → arch_snapshot`：`drawing_checks.py:25 target=io | allowed=['domain']`；R。
- `drawing_checks → code_registry`：`drawing_checks.py:27 target=cli | allowed=['domain']`；R。
- `drawing_checks → drawing_arch_pin`：`drawing_checks.py:29 target=io | allowed=['domain']`；R。
- `drawing_prd → prd`：`drawing_prd.py:17 target=cli | allowed=['domain']`；R。
- `drawing_prd → prd_registry`：`drawing_prd.py:18 target=io | allowed=['domain']`；R。
- `drawing_relations → drawing_registry`：`drawing_relations.py:28 target=io | allowed=[]`；R。
- `drawing_relations → ledger_store`：`drawing_relations.py:30 target=io | allowed=[]`；R。
- `drawing_task → run_debt`：`drawing_task.py:24 target=io | allowed=[]`；R。
- `evaluate → ledger_store`：`evaluate.py:135 target=io | allowed=['domain']`；R。
- `evaluate → prd_registry`：`evaluate.py:151`、`evaluate.py:168 target=io | allowed=['domain']`；R。
- `milestones → arch_snapshot`：`milestones.py:39 target=io | allowed=['domain']`；R。
- `milestones → ledger_store`：`milestones.py:42`、`milestones.py:389 target=io | allowed=['domain']`；R。
- `ownership → drawing_registry`：`ownership.py:36 target=io | allowed=['domain']`；R。
- `ownership → ledger_store`：`ownership.py:32 target=io | allowed=['domain']`；R。
- `plan_model → ledger_store`：`plan_model.py:13 target=io | allowed=[]`；R。
- `prd_revision → drawing_arch_pin`：`prd_revision.py:38 target=io | allowed=['domain']`；R。
- `prd_revision → drawing_registry`：`prd_revision.py:43 target=io | allowed=['domain']`；R。
- `prd_revision → ledger_store`：`prd_revision.py:45 target=io | allowed=['domain']`；R。
- `prd_revision → prd_registry`：`prd_revision.py:47 target=io | allowed=['domain']`；R。
- `prd_revision → review_store`：`prd_revision.py:1096`、`prd_revision.py:1200 target=io | allowed=['domain']`；R。
- `review_channel → code_registry`：`review_channel.py:74 target=cli | allowed=['domain']`；R。
- `review_checks → drawing_registry`：`review_checks.py:34 target=io | allowed=['domain']`；R。
- `review_checks → ledger_store`：`review_checks.py:39 target=io | allowed=['domain']`；R。
- `review_checks → review_store`：`review_checks.py:34 target=io | allowed=['domain']`；R。
- `review_debt → ledger_store`：`review_debt.py:325`、`review_debt.py:479`、`review_debt.py:1430`、`review_debt.py:1453 target=io | allowed=['domain']`；R。
- `review_model → ledger_store`：`review_model.py:29 target=io | allowed=[]`；R。
- `review_model → milestones`：`review_model.py:30 target=service | allowed=[]`；R。
- `review_model → review_store`：`review_model.py:28 target=io | allowed=[]`；R。
- `review_placeholder → note`：`review_placeholder.py:44 target=io | allowed=['domain']`；R。
- `review_store → milestones`：`review_store.py:847 target=service | allowed=['domain']`；R。
- `sources_model → claims_check`：`sources_model.py:19 target=service | allowed=[]`；R。

## 收口（2026-11-19，第 9 轮复评通过）

- **结论**：`dispatch/C6/review-r9.md` = P0=0 / P1=0 / 复杂度 P2=0，"能作为 AC-104.4 的机器门提交"。
  9 轮 worker 与 9 轮 astra 复评的逐轮记录在 `dispatch/C6/{prompt,report,review}-r*.md`，
  `run/03-negatives.out` 的历史前缀逐字节保留（第 1–82 行，SHA-256 见 report-r9）。
- **判据三句话**：① 按导入所在最内层类做私有名改写（`__x` → `_C__x`）；② 用文件索引区分普通包与命名空间包，
  各自的「自带属性」集合不同；③ 其余按 AST 绑定证据解析，同名子模块与包属性都能成立时报 INPUT（不猜）。
- **保守误拒（接受）**：`del` 后整包 opaque；未执行函数体里的 `Call`；`except ... as` 已清除名；
  `import pkg.mod as name`。都是 fail-closed 方向。
- **静态边界（不覆盖，交 R3/R15 人工与运行时验证）**：运算符/描述符重载产生的隐式写入；C 扩展或导入钩子改包属性；
  别的包改写 `sys.modules`；`exec`/`eval` 动态绑定；子模块被导入时反写父包；需要知道「哪条导入何时执行」的
  时序问题（间接链、函数内延迟导入、循环导入、并发）。ARCH rev21 更新 `G-ARCH-LAYER-SCAN` 时把这两段写进正稿。
