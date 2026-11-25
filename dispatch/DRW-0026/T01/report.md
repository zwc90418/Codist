STATUS: done

# DRW-0026 T01 交付报告：L3 历史查询（`ledger query` + `ledger view --tier 3`）

## ① 逐条 `steps[]` 执行结果

| `run.id` | Step | 命令 | 期望退出码 | 实测退出码 | 证据文件 |
|---|---|---|---|---|---|
| `C-01` | 1 (red) | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references` | 1 (`AssertionError`, 非 `ImportError`) | `1`（`AssertionError: 3 != 0 : E_USAGE: invalid choice: 'query'`） | `dispatch/DRW-0026/T01/run/01-red.out` |
| `C-02` | 2 (green) | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_query_filters_archive_receipt_references` | 0 | `0`（`Ran 1 test in 1.313s OK`） | `dispatch/DRW-0026/T01/run/02-c02.out` |
| `C-03` | 3 (W-01) | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_query_rejects_invalid_filters` | 0 | `0`（`Ran 1 test in 1.371s OK`） | `dispatch/DRW-0026/T01/run/03-c03.out` |
| `C-04` | 4 (W-02) | `py -X utf8 -m unittest tests.test_ledger_query.LedgerQuery.test_query_rejects_tampered_segment` | 0 | `0`（`Ran 1 test in 1.300s OK`） | `dispatch/DRW-0026/T01/run/04-c04.out` |
| `C-05` | 5 (回归) | `py -X utf8 -m unittest tests.test_ledger_view.LedgerView.test_rebuilds_l1_l2_byte_for_byte` | 0 | `0`（`Ran 1 test in 0.439s OK`） | `dispatch/DRW-0026/T01/run/05-c05.out` |

## ② 验收判据证据摘录

证据统一追加于 `dispatch/DRW-0026/T01/run/gates.log`：

- `tests.test_ledger_query`：**3/3 OK**（`Ran 3 tests in 3.983s OK`），涵盖：
  - `AC-195/c1`：`--task`（限定图与裸任务）、`--object`（含 `kind:id` / `kind/id@rev`）、`--type`、`--since-seq` 四项单独与组合过滤；紧凑事件摘要与归档收据路径引用（含 `receipt`、`review`、`excerpt.path`、`excerpt.envelope_path`、`prompt.path`、`package.path`、`package.artifact.path`、`report.path`）；`Path.open` 与 `builtins.open` 双监控证明归档正文文件零打开；`ledger view --tier 3` 与无过滤 `ledger query` 逐字节一致；删 `HEAD.json` 重算逐字节一致且零写盘；注入时钟截止过滤与并发追加不误报。
  - `W-01`：非法 `--since-seq`（0/负数/非数字/小数/空串/5000 位零与超长整数）、未知 `--type`、非法 `--task`/`--object` 全部报 `E_FIELD_OUT_OF_RANGE`（退出 3、stdout 0 字节、零写盘、不打开归档正文）。
  - `W-02`：归档段篡改、段尾完整行截断、落后 HEAD 同序号哈希冲突、当前段内容篡改在 `query` 与 `view --tier 3` 双入口均 fail-closed 报 `E_SEGMENT_TAMPERED`（退出 2、stdout 0 字节、零写盘）。
- `tests.test_ledger_view`：**27/27 OK**（`Ran 27 tests in 10.634s OK`）。
  - 按硬规矩 4 与图纸 §4 风险 2，仅升级 3 处旧越界探针（零删除断言，完整保留全部 L1/L2 隔离与 `--tier 4` 拒绝断言）：
    1. `tests/test_ledger_view.py:247`：`for tier in (3, 4):` → `for tier in (4, 5):`（保留 tier 4 拒绝并将越界探针升级为 5，L1/L2 不读 L3/L4 输入监控原样保留）。
    2. `tests/test_ledger_view.py:269`：`denied = self.cli("--tier", "3")` → `denied = self.cli("--tier", "5")`（升级 CLI 越界探针为 5）。
    3. `tests/test_ledger_view.py:279`：`self.assertIn(b"{1,2}", help_result.stdout)` → `self.assertIn(b"{1,2,3}", help_result.stdout)`（对齐 T01 开放 `--tier 3` 后的 `metavar`）。
- 能力库存对账（注：实际枚举函数在 `codist.checklist.enumerate_inventory`，非 `code_bundle`）：
  - `inventory 486` == `docs/capability-baseline.json` `ratchet.total 486`（双向差集均为 `[]`）；
  - 新增 5 条全部登记 `claimed_by: "REQ-169"`：`cli:codist.ledger#query`、`cli:codist.ledger#opt:--object`、`cli:codist.ledger#opt:--since-seq`、`cli:codist.ledger#opt:--task`、`cli:codist.ledger#opt:--type`；
  - 新 `items` 摘要：`f118d74c485845418407691feba63515ed7b903a9cb707f7e80bc4a407493640`。
- `tests.test_plan_segments.PlanSegmentsTest.test_current_segment_references_have_explicit_repository_allowlist`：**OK**（`tests/test_ledger_query.py` 与 `src/codist/ledger_query.py` 均无违规直读字面量）。
- `dispatch/M9/gates.py --milestone M8 --no-suite`（13 门禁）：
  - 本任务口径 10 项全绿：`02-prd`、`03-sources`、`04-claims`、`06-milestones`、`07b-impact-cone`、`08-doctor`、`10-plan`、`11-portability`、`11b-ledger`、`12-review-debt` 均为 `exit=0`。
  - 3 项非 T01 缺陷阻断（详见 §⑥ 遗留项）：
    - `09-closure`（`exit=2`）：因 `arch/ARCH-0001.md` 中 `ledger_query` 仍为 `planned`（worker 禁改 `arch/**`），报 `E_ARCH_MODULE_UNMAPPED: src/codist/ledger_query.py 未映射为 existing`，待督导按 ARCH rev42 说明转正。
    - `05-arch`（`exit=2`）：首轮实测 `exit=0`（仅预期告警 `W_ARCH_PLANNED_MATERIALIZED`）；末轮外部并行改动令 `src/codist/doctor.py` 从 1065 增至 1066 触发 `E_ARCH_RATCHET_GROWTH`（T01 未触碰 `doctor.py`）。
    - `07-impact`（`exit=2`）：末轮外部并行注册 `DRW-0028` 触发 `E_IMPACT_PRD_FLOOR`（`supervisor_brief` / `supervisor_preview` / `worker` / `DRW-0028`，与 T01 无关）。

## ③ 行数实测

| 文件 | 实测行数 | 上限 / 约束 | 状态 |
|---|---|---|---|
| `src/codist/ledger_query.py` | **392** | ≤400（ARCH rev42 planned） | 通过 |
| `src/codist/ledger_view.py` | **384** | ≤400 且净增 ≤0（原 400 行，净减 16 行） | 通过 |
| `src/codist/ledger.py` | **143** | ≤400（显式逐个 `add_argument`，无循环折叠） | 通过 |
| `tests/test_ledger_query.py` | **575** | 测试文件（离线夹具 + 监控） | 通过 |

只读依赖零改动确认：`src/codist/ledger_store.py`（未改）、`src/codist/ledger_shapes.py`（未改）。

## ④ `git status --porcelain`（本任务改动文件）

```text
 M docs/capability-baseline.json
 M src/codist/ledger.py
 M src/codist/ledger_view.py
 M tests/test_ledger_view.py
?? dispatch/DRW-0026/T01/
?? src/codist/ledger_query.py
?? tests/test_ledger_query.py
```

未写 Git，未触碰任何禁写集路径（`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、`dispatch/**/dry-run.md`、`reviews/**/*.placeholder.json`）。

## ⑤ 自评审结论（`scripts/review.py`，模型 `gpt-6.2-astra`）

共执行 3 轮只读自评审（上限 3 轮），P0/P1 全部清零：

| 轮次 | 产物 | Verdict | P0 | P1 | P2 | P3 | Advisory | 处置 |
|---|---|---|---|---|---|---|---|---|
| r1 | `dispatch/DRW-0026/T01/review-r1.md` | `fail` | 0 | 1 | 5 | 0 | 1 | F01–F06 + A01 全部修复 |
| r2 | `dispatch/DRW-0026/T01/review-r2.md` | `fail` | 0 | 1 | 3 | 0 | 0 | F07/F08/F09/F03 全部修复 |
| r3 | `dispatch/DRW-0026/T01/review-r3.md` | `fail`（仅剩 2 条 P2） | **0** | **0** | **2** | 0 | 1 | P0/P1=0 收敛；剩余 2 条 P2 移交督导登记 |

## ⑥ 遗留项（移交督导）

1. **能力棘轮冻结测试同步**（不在 T01 写集内，督导跑全量套件前需同步）：
   - `tests/test_code_capability_trace.py:51`：`FROZEN_BASELINE_DIGEST` 更新为 `f118d74c485845418407691feba63515ed7b903a9cb707f7e80bc4a407493640`；
   - `tests/test_capability_claim_binding.py:61-62`：基线与库存计数常量 `481` → `486`（REQ-169 新增 5 项）。
2. **ARCH `ledger_query` 转正**：`src/codist/ledger_query.py` 已落盘，`09-closure --milestone M8` 报 `E_ARCH_MODULE_UNMAPPED` 属 `planned → existing` 转正前预期行为，待督导按 ARCH 升版流程转正。
3. **r3 残余 2 条 P2（建议归 T02/T03 或 P2 评审债，owner=supervisor, due=M9）**：
   - **F08 (P2)**：并发写者在 `ledger_store._scan()` 枚举段名后恰好触发自动轮转（`ledger_store.py:133/335`，T01 禁改 `ledger_store.py`）时，只读扫描可能因段清单变化报错；可在 T02/T03 视需要在只读加载侧检测段名清单变化后做有界重试。
   - **F03 (P2)**：同一 `proposal_id` 先出现合法归属后又出现冲突坐标申请时，当前保留旧映射；可在 T02 顺手将同 `proposal_id` 冲突证据置为 `(None, None)`，并补强 A01 测试（在扫描取得 N 条尚未返回时触发并发追加）。
4. **外部并行改动提醒**：`src/codist/doctor.py`（1065→1066 行）与 `DRW-0028` 影响面导致本工作区共享状态下 `05-arch` 与 `07-impact` 报错，非 T01 引入。
