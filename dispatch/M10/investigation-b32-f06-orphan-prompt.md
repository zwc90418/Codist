# B32 F-06 最后定向调查：孤立签名基线与累计证据识别

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-b32-f06-orphan.md`。中文，结论先行，附 file:line；可仅在仓外临时目录动态复现。

## 背景

- astra r5 确认两行对称守卫关闭此前 27 格表内反例，但发现表外 P1：缺授权、内存无标记、`mreg-*` 丢失时，`load_persisted_baseline` 返回 `None`，即使同身份签名 `bl-*` 仍含累计标记，也会进入普通 delta 并覆盖累计 bundle/diff。
- F-04/F-05 与风险 6.1/6.2/6.3 维持关闭；T02 五文件与累计 bundle/diff 冻结。
- 此前矩阵调查把 `mreg-*` 缺失统一归为 `P0b 普通未注册`，定义过宽；本次须修正证据模型，不能再用同一真值表自证。

## 必读

- `dispatch/M10/toolfix-b32/astra-r5.md`
- `dispatch/M10/investigation-b32-f06-matrix.md`
- `dispatch/M10/toolfix-b32/implementation-r4.md`
- `src/codist/supervisor_bundle.py`
- `src/codist/supervisor_bundle_state.py`
- `tests/test_supervisor_bundle.py`
- `tests/test_supervisor_bundle_state.py`（注册记录丢失、冷恢复用例）

## 调查任务

1. 动态复现 astra r5 的孤立 `bl-*` P1，并审计还有哪些**仍保存在仓外签名状态或账本中的累计证据**可在 `ca-*`/内存标记/`mreg-*` 缺失时识别原累计派工：至少检查 `bl-*`、`md-*`、`mr-*`、`m-*`、`pub-*`、`cs-*` 与 ledger dispatch 事实。
2. 明确有界故障模型：非恶意单点丢失/回滚必须 fail-closed；若要求同时删除所有累计证据仍能识别，说明为什么现有格式不可能，并给出可接受边界，不得夸大保证。
3. 比较最小方案：
   - A：缺授权普通回退时，若 `load_persisted_baseline` 为 `None`，直接验签同身份 `bl-*`；含累计标记键即拒绝。
   - B：A 加上 `md/mr/m` 或 ledger 的 managed 状态判定，覆盖更多孤立证据。
   - C：其它更优方案。
   评估误伤普通未注册派工、`baseline_doc=None` 公开契约、异身份/损坏签名、行数 ≤400 与 state 文件冻结。
4. 给出精确最小改法、错误码/路径与判序；必须保留正常普通派工与无 persisted baseline 测试路径。
5. 给出测试矩阵，至少包含：`mreg-*` 丢失但 `bl-*` 带同值/异值/null 标记；真正未注册普通实例；普通已注册派工；异身份或损坏孤立 `bl-*`；原有 22+7 回归不削弱。
6. 明确 go/no-go：该修复后是否可送 astra r6 并视为最后收敛点；若仍有未知反例，直接列出，不得再给无条件 GO。

## 输出格式

- `结论`
- `动态复现与证据审计`
- `有界故障模型`
- `方案对比与推荐`
- `最小修复设计`
- `测试矩阵与写集`
- `go/no-go 与残余风险`
