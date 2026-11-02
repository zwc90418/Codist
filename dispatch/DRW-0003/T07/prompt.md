# 任务书：DRW-0003 / T07 —— 收口 e2e 与收据

> 你是施工 worker。只做 T07。合同：`drawings/DRW-0003.md` 机器块 `tasks[6]`（T07），只读。
> 这是本图最后一个任务：把 T01–T06 串成一条可复跑的链路，并写总收据。

## 必须读

1. `drawings/DRW-0003.md` 的 T07 全文。
2. `src/codist/closure.py`、`src/codist/closure_model.py`（T02）。
3. `tests/test_milestone_close.py`、`tests/test_closure_idempotent.py`（T02 的收据）。
4. `src/codist/ledger_store.py` 的 `recover` / `rotate`（e2e 里要用）。

## 交付

**D-01 `tests/test_contract_closure_e2e.py`**
在临时副本上跑完整链，**不碰本仓账本**。推荐做法：
1. 把仓库复制到临时目录（忽略 `.git`、`__pycache__`、`.lock`）；
2. 在副本里把 `ledger/current.jsonl` 截到 M1 的 `milestone.closed` 之前，跑 `codist.ledger recover`
   重建 HEAD（副本内）；
3. 删掉副本 `dispatch/M1/manual.jsonl` 里的一条 manual 记录 → `confirm --milestone M1` 退 2 且事件数不变；
4. 恢复那条记录 → `confirm` 退 0 并写一条 `milestone.closed`；再 `check` 退 0；再 `confirm` 幂等退 0、事件数不变。

如果副本方案有更好实现可以换，但四个阶段（有缺口不写 → 补齐写一次 → check 0 → 幂等）必须各有一条断言，
且断言副本账本的事件数，不断言真仓库。

**D-02 `dispatch/DRW-0003/receipt.md`**
总收据：六个 C 断言的结果、冻结门与消费者各一条、残留风险清单（尤其：M1 的 `ac_deferred` 两条、
`docs/closure/M1.json` 从文档级转为事件投影、`plan_model` 还看不见 task.*（G-12））。

## 证据

```powershell
cd <仓库根>; $env:PYTHONPATH="<仓库根>/src"
py -3.12 -m codist.closure check --milestone M1 --json
py -3.12 -m codist.closure confirm --milestone M1 --json
py -3.12 -m unittest tests.test_contract_closure_e2e
py -3.12 -m unittest discover -s tests -t .
```

C-01/C-02 在真仓库上跑：M1 已收口，check 退 0，confirm 幂等退 0、事件数不变。
C-03 是副本 e2e；C-04 是全量。

## 禁止

- 不在本仓账本上跑 e2e；不把临时 root 留在仓库里；不改 M1 的图纸/PRD/manual 记录。
- **不要改 `src/codist/**`**：T01–T06 的产物到此冻结；本任务只新增 e2e 测试与总收据。
- 不提交 Git；UTF-8 无 BOM。

## 收据

`dispatch/DRW-0003/receipt.md` 必须含：C-01…C-04 的命令→退出码→关键输出、真账本前后事件数、
副本 e2e 的四个阶段、五条残留风险、`propose(continue|fix-only)`。
