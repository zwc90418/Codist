# DRW-0016 / T07 自评审 r11（只读，不跑测试套件）

只读评审者。r10 给出 `P0=0 P1=0 P2=1`，worker 已修该 P2。请只信源码与合同原文，
重核该 P2 与六问。**不要修改文件，不跑测试套件。**

## r10 → 本轮修法

1. **审计失败不掩盖原拒绝**：`_audit_capability_denial()` 现在把**整段**（取事件、
   `_ledger_exists`、构造 identity、`_record_denial`）放进同一个 `try/except Exception`；
   存在性检查抛 `PermissionError`、审计写入抛异常都只跳过审计，原 `E_CAPABILITY` /
   exit 2 / stderr 首行 / `--json` 输出保持不变。
2. **回归**：`test_c3` 新增两次断言：
   - `mock.patch.object(review, "_ledger_exists", side_effect=PermissionError)` 下跑
     `request --actor worker --json`，仍退 2、首行 `E_CAPABILITY:`、stdout 是合法 JSON 数组；
   - `mock.patch.object(Ledger, "_record_denial", side_effect=RuntimeError)` 下同样断言。

## 请核

- r10 的 P2：审计前置检查/写入异常是否都已被吞掉且不改变原拒绝；`--json` 是否仍输出；
  是否存在新的裸异常路径。
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读（无删除/覆盖）；基线 24 条/390/
  摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r10 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
