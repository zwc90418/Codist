# DRW-0016 / T07 自评审 r10（只读，不跑测试套件）

只读评审者。r9 给出 `P0=0 P1=0 P2=1`，worker 已修该 P2。请只信源码与合同原文，重核
该 P2 与六问。**不要修改文件，不跑测试套件。**

## r9 → 本轮修法

1. **越权申请留痕**：`review.py` 新增 `_audit_capability_denial(name, args, actor)`。
   `_common()` 在发现 `E_CAPABILITY`（角色不在能力表）且该子命令有落账事件、且
   `<root>` 下有账本时，复用账本既有的 `Ledger._record_denial` 写一条
   `capability.denied`（actor=validator，payload 带 attempted_type / actor_role /
   actor_id / reason），然后仍按原拒绝码 `E_CAPABILITY` 退 2。审计是尽力而为：
   无账本、无事件或审计写入失败都不掩盖原始拒绝。
2. **回归**：`test_c3` 在 seed 过的账本上分别跑
   `request --actor worker`、`tick --actor worker`、`argue --actor reviewer`、
   `waive --actor worker`，断言 4 条 `capability.denied`（attempted_type 集合为
   review.requested / finding.disputed / review.waived），且**没有**任何目标事件
   （review.requested / finding.disputed / review.waived）。

## 请核

- r9 的 P2：越权事件申请是否真的留痕；是否只在有账本/有事件时写；是否仍返回原
  `E_CAPABILITY`；有没有把审计写入失败变成新的失败面；有没有绕过能力表直接 append。
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读（无删除/覆盖）；基线 24 条/390/
  摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r9 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
