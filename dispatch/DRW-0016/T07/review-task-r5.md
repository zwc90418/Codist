# DRW-0016 / T07 自评审 r5（只读，不跑测试套件）

只读评审者。r4 给出 `P0=0 P1=1 P2=1`，worker 已修。请只信源码与合同原文，重核 r4
两条与六问。**不要修改文件，不要运行测试套件。**

## r4 → 本轮修法

1. **P1 幂等键/路径别名**：`review.py` 新增 `ARGUE_SLUG` / `_slug_problem` /
   `_canonical_slug` / `WINDOWS_RESERVED`。
   - `review_id` 与 `fid` 必须是单个 ASCII 安全文件名：`[A-Za-z0-9][A-Za-z0-9._-]{0,127}`；
     拒 `/`、`\`、`:`、空白、`.`/`..` 段、尾点/尾空格、Windows 设备名（CON/PRN/AUX/NUL/COM1..9/LPT1..9）。
   - 反证路径与 `.pending` 用 `casefold()` 后的稳定 slug：`RV` 与 `rv`、`F-01` 与 `f-01`
     落同一份文件；`_find_verified_event` 也按 casefold 比较 payload 的 `(fid, review_id)`，
     因此大小写变体不会追加第二条事件。`RV/.` 在碰路径前退 2。
2. **P2 并发测试**：`tests/test_m6_review.py::ReviewEntry.test_c3` 现在用**独立进程**
   （`subprocess.Popen` + `Ledger.locked()`）持真实账本锁，主进程 `argue` 必须退 4，
   且不修改预先写入的 A 恢复材料 `.pending` 与旧反证；释放锁后重试成功、只剩一条事件、
   文件跟随账本已记录 reason。另有发布失败保留 `.pending`、篡改哈希链拒绝等断言。

## 请核

- r4 两条逐条：别名/大小写/尾点/设备名是否都在碰盘前被拒；`_canonical_slug` 是否
  真正用于路径与幂等比较；独立进程锁测试是否真的持锁（不是 mock）、B 是否不改 A 的
  `.pending`、重试是否只一条事件。
- 六问（同前）：四个 case 真判；能力表一处判定/越权拒；run/tick §4.1 形状与 root/artifact
  语义；惰性接口缺失/签名/返回结构 → 2 点名；评审只读（run 只写 reviews/、链接/硬链接/
  并发不逃逸、事件与文件一致）；基线只追加 24 条、390、摘要与计数一致。
- 退出码/首行/`--json`；payload 过既有账本形状；夹具边界；未引入 `ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r4 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
