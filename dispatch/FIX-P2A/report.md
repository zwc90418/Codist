STATUS: done

# P2 清账 A 回执：AC-152 五条真落地 + 已收口图不追溯

- 任务：`dispatch/FIX-P2A/prompt.md`（D②：AC-152 含 code 类型；已收口图不追溯现在补）
- 评审：`dispatch/FIX-P2A/codex-r1.md`、`codex-r2.md`、`codex-r3.md`
- 证据：`run/01-ac152.out` … `run/07-review-check-five.out`、`run/gates.log`

## 结论

三项都落地并过了复核：

1. **A（code 成为第五个合法评审类型）**：`TYPES` 五类、`TYPE_CHOICES` 保留 `custom`
   字段位、`ARTIFACT_KINDS` 加 `code`；`code` 与四类制品走同一份 `codist/review@2`
   契约，`review check`/`review run` 都按 @2 校验。`custom` 仍在运行时明确拒绝。
2. **B（AC-152 c1–c5 真测试）**：新建 `tests/test_worker_contract.py::ReviewEntry`，
   方法名逐字为 `test_c1`…`test_c5`，五条全部通过；旧 `tests/test_m6_review.py::ReviewEntry`
   保留并按五类更新了两处旧断言（见「旧断言改动」）。
3. **C（已收口图不追溯）**：`py -m codist.prd_revision scan --root .` exit 0；6 张收口图
   进入 `historical`，`findings`/`gaps`/`stale_drawings` 均为空；未收口 / 收口哈希对不上 /
   pin 被改写仍 exit 2（`tests/test_prd_revision_closed.py` 6 条）。

## 关键实现（file:line）

| 改动 | 位置 |
|---|---|
| type 闭集五类 | `src/codist/review_schema.py:48`（`TYPES`） |
| `custom` 字段位保留、运行时拒 | `src/codist/review_schema.py:50-53`、`:179`（`check_type`） |
| `ARTIFACT_KINDS` 加 `code` | `src/codist/review_schema.py:329` |
| code artifact 语义 | `src/codist/review_schema.py:338`（`CODE_ARTIFACT_NOTE`） |
| code 三轴（无注册版本轴） | `src/codist/review_model.py:47,101,184,204` |
| `review check` 校验 @2 报告/.review.json | `src/codist/review.py:1016,1037,1058,1097` |
| `waive --type code` 明确拒（无注册版本可豁免） | `src/codist/review.py:1550` |
| 已收口判据（drawing.closed / milestone.closed + 注册 pin） | `src/codist/prd_revision.py:244,256,268,297,340,365` |
| `scan_report` 与 `--json` | `src/codist/prd_revision.py:480,1511` |
| 人读 historical 段 | `src/codist/prd_revision.py:1472` |
| AC-152 c1–c5 | `tests/test_worker_contract.py:117-364` |
| 已收口/未收口夹具 | `tests/test_prd_revision_closed.py:92-163` |

## AC-152 实测（`run/01-ac152.out`，exit 0）

| case | 实测 |
|---|---|
| c1 | `check/run --type custom` 都 exit 2，首行 `E_FIELD_OUT_OF_RANGE`，含「不支持」；`custom` 仍在 `TYPE_CHOICES`、不在 `TYPES` |
| c2 | 五类 `check_type` 放行；五类最小合法 `@2` 过 `validate_report`；五类 `review check` 对 @2 report/record 放行；缺 `mode` 的 code report、`type="custom"`、`type=""` 都被 check 拒（未知值与 custom 走同一 `is_supported_type` 分支） |
| c3 | 七个子命令 `check_write_target(*, "artifact")` 全部 `E_CAPABILITY`；CLI `run --report <artifact>` exit 2 且制品字节不变 |
| c4 | `skills/codist-flow/SKILL.md` 的 `codist.review` 命令逐条过真实 parser 与 `doctor._command_problem`；七个子命令全被列出 |
| c5 | 完整 code `@2` 通过；缺 `mode`/`stage`/`coverage`/`pins` 各自被 `validate_report` 与 `review check` 拒；`review run --type code` 落盘的报告仍是 @2 |

## scan 的 6 张图处置（`run/03-scan-real.out`，exit 0）

| 图 | rev | 钉 PRD | 收口事实 | 处理 |
|---|---|---|---|---|
| DRW-0001 | 28 | rev17 | M1 `milestone.closed` | historical |
| DRW-0002 | 25 | rev17 | M1 `milestone.closed` | historical |
| DRW-0011 | 1 | rev17 | M3 `milestone.closed` | historical |
| DRW-0015 | 2 | rev22 | M5 `milestone.closed` | historical |
| DRW-0016 | 4 | rev31 | M6 `milestone.closed` | historical |
| DRW-0019 | 4 | rev31 | M6 `milestone.closed` | historical |

`run/03b-scan-real-json.out`：`findings=0`、`gaps=0`、`stale_drawings=0`、`historical=6`
（图 id 正好是上面 6 张）；`--json` 的 `historical` 每条都带
`closure` / `prd` / `drawing_hash` / `changed_refs`。

**取舍（必须写清）**：题面说「账本里有对应 `drawing.closed`」，但本仓真实账本
`Ledger('.').verified_events()` 里 `drawing.closed` 是 **0 条**（`run/03c-closure-facts.out`），
这 6 张图的收口事实是所属里程碑的 `milestone.closed`，与 `drawing._milestone_frozen`
的「里程碑收口即冻结本图」同一口径。实现因此认两种收口事实：
显式 `drawing.closed` 精确命中 `(id,rev,drawing_hash)`（有回归夹具，
`tests/test_prd_revision_closed.py:121`），或图所属 `milestone.closed`（真实仓库走的路径）。
两种路径都额外要求 `drawing.validated` 精确命中当前块、且 `prd` pin 与注册时逐项相等；
缺任一条都照旧报 `E_PRD_HASH_MISMATCH`（`tests/test_prd_revision_closed.py:132,144`）。

## 测试计数

- `run/04-unittest-all.out`：**Ran 2953 tests，failures=1，errors=0**。
- 唯一红的是题面点名的已知债
  `tests.test_t12fix2_write_isolation.MilestoneCheckOnCopyTest.test_m6_check_adds_no_prd_resigned_to_copy_ledger`；
  它的失败输出仍是 `reviews/P2-DEBT.json` 里未关闭的 P2 债（含本轮修的
  `GAP-AC152-C5`、`GAP-PRD-STALE-CLOSED`）触发的 `E_MILESTONE_NOT_READY`。按硬规矩 6，
  `reviews/P2-DEBT.json` 由督导改，worker 不碰；督导关债后该条应转绿。
- 改动前基线 `run/00-baseline-unittest-all.out`：2941 tests，同一条也是唯一红 —— 不是本轮引入。
- 新增：AC-152 5 条、收口 6 条、`waive code` 1 条；旧测试没有删除。

## 评审轮次（与落盘文件逐条对应）

| 轮 | 文件 | P0 | P1 | P2 | P3 | 处置 |
|---|---|---|---|---|---|---|
| r1 | `dispatch/FIX-P2A/codex-r1.md` | 0 | 1 | 1 | 1 | P1：`review check` 未校验 @2；P2：`waive --type code` KeyError；P3：三轴表仍把 code 列预留。全部修 |
| r2 | `dispatch/FIX-P2A/codex-r2.md` | 0 | 0 | 1 | 0 | P2：非法 type（`custom`/空/未知）被类型过滤跳过。修：只有合法且不同的 type 才过滤，并补两条 CLI 回归 |
| r3 | `dispatch/FIX-P2A/codex-r3.md` | 0 | 0 | 0 | 1 | P3（不阻塞）：`run/07` 只有注释没有 gate 行；已记录，本轮不改证据文件 |

最终 **P0/P1/P2 = 0/0/0**；r3 的 P3=1 按题面「P3 记录」保留。

## 旧断言改动（硬规矩 3：不把 red 改 green，只把四类口径改成五类）

- `tests/test_m6_review.py`：`test_c1` 把 `check_type("code")` 从「必须拒」改成「必须放行」；
  `test_c2` 的 `contract_types` 从四类改五类。旧 `ReviewEntry` 没有删除、没有 skip。
- `tests/test_contract_e2e.py`：EP-02 的期望从 exit 2 / 首行 `E_PRD_HASH_MISMATCH`
  改为 exit 0 / 首行 `pass` + 6 图 historical —— 这正是题面事实 5（DRW-0002 EP-02
  `expect_exit: 0`）与 C 的目标行为，不是放宽断言。
- `tests/test_capability_claim_binding.py` / `tests/test_code_capability_trace.py` /
  `docs/capability-baseline.json`：新增 `cli:codist.prd_revision#opt:--json` 能力必须进
  REQ-63 冻结基线（`claimed_by: AC-54`），否则棘轮会正确地判它未认领；总数 390→391、
  冻结摘要同步更新。
- `tests/review/main/probe.py`：历史 red 探针里的 type 列表改五类，仍以 `self.fail`
  收口（它本来就是「实现前缺口收据」，不是回归断言）。

## 证据命令（`run/gates.log` 逐条带 `out=` 与 sha256）

| # | 命令 | exit | 文件 |
|---|---|---|---|
| 01 | `py -m unittest tests.test_worker_contract.ReviewEntry -v` | 0 | `run/01-ac152.out` |
| 02 | `py -m unittest tests.test_prd_revision_closed -v` | 0 | `run/02-stale-exit.out` |
| 03 | `py -m codist.prd_revision scan --root .` | 0 | `run/03-scan-real.out` |
| 03b | `py -m codist.prd_revision scan --root . --json` | 0 | `run/03b-scan-real-json.out` |
| 04 | `py -m unittest discover -s tests -t .` | 1（唯一已知债） | `run/04-unittest-all.out` |
| 05 | `py -m codist.prd check`（题面原样） | 2（用法错误：缺 `file`） | `run/05-prd-check.out` |
| 05b | `py -m codist.prd check prd/PRD-0001.md` | 0 | `run/05b-prd-check-prd.out` |
| 06 | `py -m codist.ledger verify --full` | 0 | `run/06-ledger.out` |
| 辅助 | 根目录五类 `review check` | 全 0 | `run/07-review-check-five.out` |
| 辅助 | 账本收口事实计数 | 0 | `run/03c-closure-facts.out` |

说明：题面的 `py -m codist.prd check` 缺 `file` 位置参数，按原样执行是用法错误（exit 2），
所以另跑 `05b` 作为真实 PRD 门（exit 0）。这条在 `gates.log` 有 `ANNOTATION`。

## 范围与禁令

- 没改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`；没改任何已注册产物。
- 没改 `reviews/P2-DEBT.json`（债由督导关）。
- **没 Git**（没有 commit / add / reset / checkout / clean）。
- 评审者 r2 自述误跑过一次只读 `git status`；那是评审进程的行为，不是本 worker 的写操作。
- 证据没有伪造：所有 `run/*.out` 都是本轮命令的真实重定向，`gates.log` 的 sha256
  与文件一致（复核见 `run/gates.log`）。
