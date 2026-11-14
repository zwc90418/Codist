# DRW-0016 / T07 自评审 r4（只读，不跑测试套件）

只读评审者。r3 给出 `P0=0 P1=3 P2=2`，worker 已逐条修。请**只信源码与合同原文**，
重新核 r3 的五条与六问。**不要修改文件，不要运行测试套件**。

## r3 → 本轮修法

1. **P1 `.pending` 锁外写入 / 并发**：`command_argue` 现在**先取 `Ledger.locked()`**，
   在锁内做路径/链接检查、`verified_events()` 找幂等事件、`append(..., locked=True)`、
   用 `tempfile.mkstemp` 写临时文件并 `os.replace(temp, pending)`、
   再 `os.replace(pending, target)`。锁冲突时**不触碰任何共享文件**；并发 B 在 A 发布后
   才进入，且文件始终按账本已记录事件重写。
2. **P1 `.pending` 链接**：锁内对 `pending` 与 `target` 都做目录/链接/`st_nlink>1`
   检查；写入用独占临时文件 + `os.replace` 覆盖 `.pending` 名字（不跟随链接）。
3. **P1 重放未验哈希链**：新增 `_find_verified_event()`，在锁内用
   `ledger.verified_events()`（校验整条哈希链）按 `(fid, review_id)` 找事件；
   篡改 reason 保留旧 hash 会被 `E_SEGMENT_TAMPERED` 拒，文件不动。
4. **P2 argue 异常出口**：事务块补齐 `LedgerBusy` / `(LedgerError, EnvelopeError)` /
   `OSError` / `Exception` 四类出口；非账本异常统一 `_ledger_refusal` → `E_INTERNAL`/3，
   并带 `--json`。
5. **P2 清理抢首行**：`LedgerError`/`OSError`/`Exception` 分支都**先输出原始拒绝/内部错误**，
   再 `_discard(temp)`；清理失败只追加 `E_INTERNAL:` 诊断，返回原退出码。

测试新增（`tests/test_m6_review.py::ReviewEntry.test_c3`）：锁冲突不产生 `.pending`；
发布失败保留 `.pending`、旧反证不变；重试不重复追加且文件跟随账本已记录 reason；
普通异常带 `.code` 走 3；篡改账本 reason 保留旧 hash → 2 + `E_SEGMENT_TAMPERED`。

## 六问（同前）

1. 四个 case 逐条真判？skipTest/空断言/自我循环？
2. 能力表一处判定、越权写入拒、实际消费 `writes` / `ledger_event()`？
3. `run --type --artifact --root` / `tick --root` 符合 DRW-0019 §4.1；root 唯一读取基、
   缺省 `"."`；artifact 不从 root 解析；相对 root 可用？
4. 惰性接口缺失/签名/返回结构不符 → 2 并点名；无裸 ImportError/Traceback/静默放行？
5. 评审只读：run 只写 `<root>/reviews/`；链接/junction/硬链接不能逃逸；argue 并发/
   失败不覆盖既有反证，且事件与文件一致；request/tick/argue/waive 只经能力表落账？
6. 基线只追加 24 条、既有条目/顺序不变、`ratchet.total=390`、摘要与两个计数断言一致？

## 额外检查

- 退出码：拒绝 2 / 内部 3 / 账本锁 4 / 用法 2；首行统一 `E_<CODE>:`；`--json` 覆盖
  成功、拒绝、账本拒绝、内部故障与用法错误。
- payload 过既有 `ledger_shapes` / `ledger_core`；waive 要 operator 授权；tick 三段
  `retry_after`。
- 夹具只新增六个子目录；p2-debt 未动；未碰 `prd/ arch/ drawings/ ledger/ reviews/ skills/`；
  未引入 `ledger` / `codist.ledger` 依赖。

## 输出

```
P0=<n> P1=<n> P2=<n>
```
逐条 `[P0|P1|P2]` + `file:line` + 证据 + 影响 + 最小修法；r3 每条写“已核销/未核销”。
没有发现写 `P0=0 P1=0 P2=0`。
