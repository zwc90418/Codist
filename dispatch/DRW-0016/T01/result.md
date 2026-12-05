# DRW-0016 / T01 施工结果（AC cases 契约落地）

> 本轮只写 `src/codist/`、`tests/` 与 `dispatch/DRW-0016/T01/`；没碰 `prd/`、`arch/`、`docs/`、
> `drawings/`、`ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`；没 `git add`、没 `git commit`、
> 没改图纸、没自己判自己通过。

## 1 结论

T01 合同的两半都落地并实测：

- **收口按 case 逐条执行**（`codist.closure`）——setup 先跑一次且入收据，case 按声明顺序逐条跑并
  比对退出码；setup 非 0 一条 case 都不跑；未执行/结果缺失/退出码不符逐条点名；收据（`check --json`
  的 `evidence[]` 与投影 `evidence[]`）逐条带 `id`、实际/期望退出码与结论。
- **出图只做静态检查**（`codist.drawing_selfproof`）——不执行任何 case；新增“整张图的步骤并集是否
  覆盖每条 case”的判定，缺哪条点名哪个 `case_id`。
- **AC-139 的 c1…c5 与 AC-140 的 c1…c8 共 13 条方法全部变成真断言并变绿**：构造临时夹具 → 跑真实
  CLI 子进程 → 断言退出码与副作用（marker 文件、账本目录、逐字收据），无 `skip`、无空断言、无吞异常。

四条退出命令全部 exit 0（见 §4）：13/13 与 116/116 测试通过，图纸与 PRD 校验退出 0。

## 2 改了哪些文件、每处为什么

| 文件 | 改动 | 为什么 |
|---|---|---|
| `src/codist/closure.py` | `_l1_inputs` 对 `kind=cases` 带出 `setup`/`cases`；新增 `_run_cases`（setup 按序跑、全 0 才逐条跑 case，case **不走命令缓存**）；`_run_evidence` 接入；`_collect.counts` 加 `case_evidence`/`setup_evidence`；`_public` 输出 `evidence[]` 收据；`_print_text` 打印逐条结果 | REQ-116：setup 只跑一次且在所有 case 之前、结果入收据；case 按声明顺序逐条执行；一条 case 就是一次独立执行，不能被前面同命令的缓存顶替 |
| `src/codist/closure_model.py` | 新增纯函数 `case_results(ac, result)`（声明 + 执行事实 → 逐条收据与缺口）；`_ac_findings` 的 `cases` 分支；`evidence_entries` 的 `cases` 分支 | REQ-116：判定与执行分开（domain 纯函数不读盘/不取墙钟）；setup 失败即全部未执行；未执行/缺失/不符逐条点名；收据按声明顺序稳定输出 |
| `src/codist/drawing_selfproof.py` | 新增 `_ac_commands`（把 `verify.cmd` 或 `cases[*].cmd` 展开成命令清单）、`_case_covers`（`unittest` 父目标真的会跑其下用例，只认父包含子且选项相同）、`check_cases_static`（整图步骤并集覆盖每条 case）；`check_deliverable_trace` 对 cases 调它；command 型判定原样保留 | REQ-116 最后一句：认领 cases 验收时每个 case 必须有执行入口，少一条即缺覆盖并点名 `case_id`。出图只判静态关系、绝不执行 case；M6 图本身用 `unittest ...CasesContract`/`...CasesExecution` 类目标真实覆盖全部 case，T06 对 AC-134 的 traces 是收据回指（其 case 由 T03 的步骤覆盖），整图并集口径与图纸自述一致 |
| `src/codist/prd_checks.py` | 只补 fail-open 与旧注释：`verify.setup: null` 现在按 `E_AC_UNVERIFIABLE` 拒；`_CASE_KEYS`/`_check_cases` 的 docstring 去掉“case 里 setup 可选”的旧口径 | audit reviewer4 指出注释残留、reviewer5 实测 `setup:null` 静默通过；REQ-115 的“0 条以上命令”= `[]`，null 判不了类型必须 fail-closed。cases 形状判定的主体仍由督导实现，未重写 |
| `tests/test_audit_fixes.py` | `CasesContract`（5 条）与 `CasesExecution`（8 条）从 `_pending` 改成真实断言；新增夹具构造 helper | AC-139/AC-140 的 13 条 case 命令就是这个文件里的方法；方法体必须断言 criterion 描述的那件事 |
| `tests/test_prd_cases_contract.py` | 新增 `test_setup_null_is_rejected`（1 条回归） | 锁住上面那个 fail-open，防止 `setup:null` 再被静默放行 |

新增夹具（都在 `tests/fixtures/audit/`，属于测试面）：

| 路径 | 作用 | 实测 |
|---|---|---|
| `cases-static/DRW-0001.md`（T01 D-06） | scope 内 AC 全为 `cases` 形态（AC-139/AC-140），任务步骤以类目标覆盖全部 13 条 case | `drawing check ... --stage list` → `pass`，exit 0，**未执行任何 case** |
| `cases-unbound/DRW-0001.md` | W-01 的负例：任务只执行 AC-139 的 c1 | `drawing check ... --stage list` → exit 2，逐条报 `E_AC_NOT_EXECUTED` 并点名 c2/c3/c4/c5 |
| `cases-unbound/PRD-0001.md` | W-06/W-09 的负例：criterion 只点名 c1 | `prd check ... --stage list` → exit 2，`E_AC_CASE_UNBOUND` 点名 c2 |

## 3 关键判定口径（便于评审逐条对照）

- **setup**：每条命令期望恒为 0；第一条非 0 就停（后续 setup 与全部 case 都不跑），失败 setup 进收据，
  另外一条缺口点名全部未执行的 case。`setup: []` 与无 `setup` 等价；`setup: null` 由 PRD 契约门拒。
- **case 收据条目**：`{"kind":"case","id":"AC-01/c1","cmd":...,"expect_exit":0,"actual_exit":0,
  "executed":true,"ok":true}`（setup 的 id 形如 `AC-01/setup#1`）。`executed` 只认“有真实退出码”：
  自指跳过/超时/空命令的 `actual_exit` 是 `null`，记 `executed:false` 并报“未执行”。
- **fail-closed**：任何未延期 case 未执行/缺失/不符 → 该 AC 缺口 → `check` 退 2；不因多数通过而放行；
  失败 `subject` 就是 `AC-xx/cN`，detail 里再写一遍 case 编号。
- **确定性**：收据按 `cases[]` 声明顺序输出（测试故意声明 c2→c1 证明不是字典序）；同一夹具两次
  `check --json` 的 stdout 逐字节相同（check 输出不含时间字段）；`evidence_digest` 由排序后的投影计算。
- **整条认领**：覆盖按整张图的步骤并集判（一条 case 只要某条步骤真的会跑到它），缺哪条点名哪个
  `case_id` 并写进认领任务的 path；`unittest` 类目标覆盖其下方法算真实执行，反方向不认。

## 4 四条退出命令的真实输出

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest tests.test_audit_fixes.CasesContract tests.test_audit_fixes.CasesExecution -v
```

```
test_c1_valid_cases_accepted (tests.test_audit_fixes.CasesContract.test_c1_valid_cases_accepted) ... ok
test_c2_missing_case_id_rejected (tests.test_audit_fixes.CasesContract.test_c2_missing_case_id_rejected) ... ok
test_c3_duplicate_id_rejected (tests.test_audit_fixes.CasesContract.test_c3_duplicate_id_rejected) ... ok
test_c4_nonportable_cmd_rejected (tests.test_audit_fixes.CasesContract.test_c4_nonportable_cmd_rejected) ... ok
test_c5_setup_must_be_verify_level (tests.test_audit_fixes.CasesContract.test_c5_setup_must_be_verify_level) ... ok
test_c1_all_cases_pass (tests.test_audit_fixes.CasesExecution.test_c1_all_cases_pass) ... ok
test_c2_unexecuted_case_rejected (tests.test_audit_fixes.CasesExecution.test_c2_unexecuted_case_rejected) ... ok
test_c3_mismatched_exit_rejected (tests.test_audit_fixes.CasesExecution.test_c3_mismatched_exit_rejected) ... ok
test_c4_receipt_deterministic (tests.test_audit_fixes.CasesExecution.test_c4_receipt_deterministic) ... ok
test_c5_setup_failure_blocks_cases (tests.test_audit_fixes.CasesExecution.test_c5_setup_failure_blocks_cases) ... ok
test_c6_setup_result_in_receipt (tests.test_audit_fixes.CasesExecution.test_c6_setup_result_in_receipt) ... ok
test_c7_partial_case_coverage_rejected (tests.test_audit_fixes.CasesExecution.test_c7_partial_case_coverage_rejected) ... ok
test_c8_setup_once_before_cases (tests.test_audit_fixes.CasesExecution.test_c8_setup_once_before_cases) ... ok

----------------------------------------------------------------------
Ran 13 tests in 3.455s

OK
```

```
py -3 -m unittest tests.test_prd_cases_contract tests.test_prd_checks tests.test_prd_consistency
```

```
....................................................................................................................
----------------------------------------------------------------------
Ran 116 tests in 0.156s

OK
```

```
py -3 -m codist.drawing check drawings/DRW-0016.md --stage list
```

```
pass
```

```
py -3 -m codist.prd check prd/PRD-0001.md
```

```
[10 条 E_AC_UNREACHABLE warn，均为既有（AC-13/16/18/21/23/24/26/28/41/73）]
```

（PRD 侧 10 条全是 `severity: warn`，退出 0；与施工前逐字相同，未新增/未消除。）

### 4.1 两次收口收据逐字对照（T01 收据演示，见 `demo_receipt.py` / `demo_receipt.out.txt`）

```
run1 exit: 0
run2 exit: 0
stdout 逐字节相同: True
evidence_digest: 83f9501462bb23a593df099465891b6cb343e93a4d596bf7d79493cf0fa9828d
content_digest: ac92443840dce1b3dfbbfc11a5290c314e9732f957bf5a475ff1c211759601c3
receipt: {"ac": "AC-01", "actual_exit": 0, "cmd": "{python} -c open('run.log','a').write('c2')", "executed": true, "expect_exit": 0, "id": "AC-01/c2", "kind": "case", "ok": true, "output_sha256": "20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8", "scope": "ac"}
receipt: {"ac": "AC-01", "actual_exit": 0, "cmd": "{python} -c open('run.log','a').write('c1')", "executed": true, "expect_exit": 0, "id": "AC-01/c1", "kind": "case", "ok": true, "output_sha256": "20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8", "scope": "ac"}
声明顺序 == 收据顺序: True
case 副作用 run.log: c2c1c2c1
失败变体 exit: 2
gap: E_MILESTONE_NOT_READY AC-01/c2 | case c2 实际退出 3，期望 0；AC-01 不通过
gap: E_MILESTONE_NOT_READY AC-01/c3 | case c3 未执行或结果缺失（无退出码）；AC-01 不通过，不得默认算过
case 副作用（不应有账本）: False
```

（`run.log` 是两次 check 各跑一遍的叠加，正好证明 case 每次收口都真执行、不跨轮缓存。）

## 5 夹具实测（T01 D-06 与 W-01/W-06/W-09 负例）

```
py -3 -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list
→ pass（exit 0）
py -3 -m codist.drawing check tests/fixtures/audit/cases-unbound/DRW-0001.md --stage list
→ exit 2，4 条 E_AC_NOT_EXECUTED（c2/c3/c4/c5 逐条点名）
py -3 -m codist.prd check tests/fixtures/audit/cases-unbound/PRD-0001.md --stage list
→ exit 2，1 条 E_AC_CASE_UNBOUND（点名 c2）
```

## 6 回归面（实际跑过）

```
py -3 -m unittest tests.test_deliverable_trace tests.test_drawing_selfproof \
  tests.test_drawing_audit tests.test_entrypoint_reference tests.test_artifact_closure \
  tests.test_m2_closure tests.test_milestone_close tests.test_contract_closure_e2e \
  tests.test_closure_idempotent tests.test_strict_gate tests.test_drawing_contract \
  tests.test_ownership
→ Ran 287 tests ... OK
```

## 7 还没做 / 留给督导与后续任务

1. **`codist.closure check --milestone M6`（T01 步骤 C-01）现在不会退 0**：它要跑的 9 条 AC 里
   AC-132…AC-138 的方法还是 `NotImplementedError`，那是 T02…T06 的活。本轮的 case 级执行器已用
   `CasesExecution` 的临时夹具逐条证明（全过/未执行/不符/setup 阻断/两次收据/顺序）。
2. **图纸声明的 `prd_schema#check_cases_contract` 符号没有新建**：cases 形状判定由督导写在
   `prd_checks._check_cases`（本任务书第 4 条明确“已经由督导实现”），我没有另写一套，也没有把
   domain 的 `prd_schema` 反向依赖 `prd_checks`。`drawing_selfproof#check_cases_static` 与
   `closure_model#case_results` 两个符号本轮真的落地了。若督导要求 `prd_schema` 也有同名符号，
   需要先定“共用哪一份判据”，那是结构决策，不在 worker 自裁范围。
3. **`tests/fixtures/audit/cases-unbound/` 不在任何任务的 `declarations.created` 里**（图纸缺口，
   见 `notes.md` §4.3）：它是 W-01/W-06/W-09 三条负例命令的输入，本轮补齐以让这些负例可跑；
   图纸若升版应把它登记到某个 `created`。
4. **`reviews/PRD-0001.rev28.review.json`、`reviews/DRW-0016.rev1.*` 等上游前置记录不归我写**
   （worker 写就是代签）；本轮没有为了让门变绿去写 `reviews/**`。
5. **`verify.setup` 的其余边界**（如 `setup` 里重复命令、超长命令）未加判定：REQ-115 只要求
   “0 条以上可移植命令”，重复不是契约错，收据里会逐条出现（执行两次），没有另造码。
