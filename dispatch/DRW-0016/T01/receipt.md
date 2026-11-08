# DRW-0016 / T01 收据（cases 契约与逐条执行）

> 本文件是 `drawings/DRW-0016.md` T01 D-07 要求的收据；完整说明与改动理由见同目录
> `result.md`。所有命令都在 `F:\codist`、`PYTHONPATH=src` 下实跑，时间为
> 2026-11-08（Asia/Shanghai）。

## 1 逐条命令与退出码

| # | 命令 | 退出码 | 摘要 |
|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_audit_fixes.CasesContract tests.test_audit_fixes.CasesExecution -v` | 0 | Ran 13 tests, OK（AC-139 c1–c5、AC-140 c1–c8） |
| C-02 | `py -3 -m unittest tests.test_prd_cases_contract tests.test_prd_checks tests.test_prd_consistency` | 0 | Ran 116 tests, OK |
| C-03 | `py -3 -m codist.drawing check drawings/DRW-0016.md --stage list` | 0 | `pass` |
| C-04 | `py -3 -m codist.prd check prd/PRD-0001.md` | 0 | 10 条既有 `E_AC_UNREACHABLE` warn，无 block |
| D-06 | `py -3 -m codist.drawing check tests/fixtures/audit/cases-static/DRW-0001.md --stage list` | 0 | `pass`（出图未执行任何 case） |
| W-01 | `py -3 -m codist.drawing check tests/fixtures/audit/cases-unbound/DRW-0001.md --stage list` | 2 | 4 条 `E_AC_NOT_EXECUTED`，点名 c2/c3/c4/c5 |
| W-06/09 | `py -3 -m codist.prd check tests/fixtures/audit/cases-unbound/PRD-0001.md --stage list` | 2 | `E_AC_CASE_UNBOUND`，点名 c2 |

## 2 setup 的每条命令与结果（夹具实测，见 result.md §3/§4.1）

成功形态（`CasesExecution.c6/c8`）：

```
setup[1] {python} -c open('setup.log','a').write('s1') → actual 0 → 通过
setup[2] {python} -c open('setup.log','a').write('s2') → actual 0 → 通过
case  c1 {python} -c open('run.log','a').write('c1')   → actual 0 / expect 0 → 通过
执行顺序（副作用文件）：setup → c1 → c2，setup 只出现 1 次
```

失败形态（`CasesExecution.c5`）：

```
setup[1] {python} -c exit(1) → actual 1 / expect 0 → 不通过
case  c1 → executed:false, actual_exit:null（一条 case 都不跑）
工作树里 run.log 不存在 → 副作用证明 case 确实没执行
```

## 3 两次收口收据的逐字节对照（时间字段除外）

同一夹具（声明顺序 c2 → c1）连续跑两次 `py -3 -m codist.closure check --milestone M1 --root <tmp> --json`：

```
run1 exit: 0
run2 exit: 0
stdout 逐字节相同: True
evidence_digest: 83f9501462bb23a593df099465891b6cb343e93a4d596bf7d79493cf0fa9828d
content_digest:  ac92443840dce1b3dfbbfc11a5290c314e9732f957bf5a475ff1c211759601c3
收据顺序: ["AC-01/c2", "AC-01/c1"] == 声明顺序
```

复跑脚本：`dispatch/DRW-0016/T01/demo_receipt.py`；原始输出：`demo_receipt.out.txt`。

## 4 未执行必须点名的实测

```
失败变体 exit: 2
gap: E_MILESTONE_NOT_READY AC-01/c2 | case c2 实际退出 3，期望 0；AC-01 不通过
gap: E_MILESTONE_NOT_READY AC-01/c3 | case c3 未执行或结果缺失（无退出码）；AC-01 不通过，不得默认算过
case 副作用（不应有账本）: False
```
