# 任务书：DRW-0003 / T03 —— 码面判定：收口拒绝面不新增码

> 你是施工 worker。只做 T03。合同：`drawings/DRW-0003.md` 机器块 `tasks[2]`（T03），只读。
> 这是一个“证明不新增码也够用”的任务，主体是文档收据，不是新代码。

## 必须读

1. `drawings/DRW-0003.md` 的 T03。
2. `src/codist/closure.py`（T02 刚交付）里所有拒绝路径。
3. `src/codist/ledger_codes.py`、`src/codist/drawing_codes.py` 的既有码；`docs/DRAWING-CODES.md` 的归属。
4. `tests/test_drawing_codes_have_fix.py`。

## 交付

**D-01 `dispatch/DRW-0003/codes.md`**
逐条列收口会拒绝的六种情形，各指到一个**既有**码，并写清 message 怎么区分：
1. 里程碑还没收口就 confirm；
2. 里程碑已收口（冻结）后再 confirm 不同证据；
3. 里程碑不存在；
4. 输入缺失（plan/PRD/账本读不到）；
5. 证据复跑失败（退出码不符/命令失败）；
6. 重复收口（同 digest）——这不是错误，是幂等成功。

结论写死：**本图不新增任何错误码**；理由与代价（码表文档 `docs/DRAWING-CODES.md` 的属主是已收口的
`DRW-0002/T01`；新码要同时改码表、文档、收据三处）。

**D-02 `tests/test_drawing_codes_have_fix.py` 不改**：跑一遍复跑收据，证明码表与文档仍互相投影；
`drawing_codes` 本任务一个字不改。若发现收口实际用了未登记码，停下 `propose(fix-only)`。

## 证据

```powershell
cd <仓库根>; $env:PYTHONPATH="<仓库根>/src"
py -3.12 -m unittest tests.test_drawing_codes_have_fix
```

## 禁止

- 不改 `src/codist/drawing_codes.py`、`docs/DRAWING-CODES.md`、`src/codist/closure.py`。
- 不新增错误码；不提交 Git；UTF-8 无 BOM。

## 收据 `dispatch/DRW-0003/T03/receipt.md`

六种情形的表（码 / message / 触发命令）、C-01 退出码、`propose(continue|fix-only)`。
