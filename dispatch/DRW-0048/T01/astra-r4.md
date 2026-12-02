P0: 0  
P1: 0  
P2: 0  
P3: 0

## r3 四条复验

1. **P1-1：修死。** `src/codist/arch_ratchet.py:151` 对封套 `rev` 和 payload `revision` 分别要求 `type(...) is int`，再比较版本值。`tests/test_m10_grant.py:245` 不是把手造字典直接送进判据：两例都追加到临时账本，经 `verified_events()` 读回并核对类型；同一份 `revision: 1` payload，封套 `rev: true` 得 `False`，整数 `rev: 1` 得 `True`。
2. **P1-2：修死。** `src/codist/grant.py:71` 用 `record.seq < revoke.seq` 和 `record.at <= revoke.at` 筛旧候选；传入的是撤销事件自己的时刻，查询 `now` 只决定事件是否可见。`tests/test_m10_grant.py:86` 对 `grant_id` 和仅 `capability_ref` 命中两条路径都验了：在 `R.at` 和 `B.at`，A 的 `revoked_by_seq` 始终是 R，分配始终为 `False`；B 从不可见变为可用，未新增歧义或冲突。
3. **P1-3：修死。** 对照 `539d95c7`，`src/codist/arch_ratchet.py:181` 对旧格式保留逐候选判据：任一精确引用或 `cause_seq` 命中即可否决该候选；新十进制格式只匹配自身 seq。`tests/test_m10_grant.py:286` 先证明 B 能注册，再追加“精确指 A、cause 指 B”的撤销。此后旧门以 `E_ARCH_RATCHET_GROWTH` 拒绝 B；`list` 只标 A 已撤；`allocation_valid` 对 A 为 `False`、对 B 为 `True`。三个读侧都有断言。
4. **P1-4：修死。** `src/codist/arch_ratchet.py:199` 的注册路径直接检查候选，不调用新投影，也没有捕获 `GrantError` 后清空索引的兜底。`tests/test_m10_grant.py:299` 先证明另一对象的异常十进制撤销确实让 `list` 报 `E_GRANT_HISTORY`，而同一账本上 ARCH 注册仍通过；只有随后加入直接指向该 ARCH 授权的合法十进制撤销，注册才报 `E_ARCH_RATCHET_GROWTH`。

## 其余

- **P2：修死。** `tests/test_m10_grant.py:258` 用合法 `arch/ARCH-0001`、未过期、未撤销的授权作反例：只把 scope 换成 `fastlane@1` 即得 `False`，同条件的 headroom 对照得 `True`。不依赖旧 PRD 样本触发拒绝。
- **W-10 双证据：成立。** `tests/test_m10_grant.py:217` 在同一夹具先证分配有效、注册可过；撤销后分别断言分配返回 `False`、旧注册门抛 `E_ARCH_RATCHET_GROWTH`，且另一笔授权仍有效。没有把注册错误归给布尔函数。
- **真实历史 389/1136：无改判。** `ledger/current.jsonl:389` 的精确引用和 cause 都指 388，故 388 被否决；387 虽共用授权串，却不被这条撤销否决。后者不等于 387 可注册：其封套用 `revision` 而非旧门要求的 `rev`。`ledger/current.jsonl:1136` 的两个精确引用都指 1135，无需 cause 即否决 1135。
- **回归诚实性：未发现删除或放宽。** run4 的 15 个用例名全部保留，run5 新增 4 个。C-02 仍以同一分配、同一 `NOW` 重读真实账本；C-06 仍检查精确 seq 和同串另一笔不被撤；C-04 仍检查具体错误码；歧义修复仍断言剩一笔退出 `1`、全部解决退出 `0`。修前收据记录 4 个失败、1 个错误，能区分旧实现；修后合跑收据为 56/56（19＋18＋19）。见 `dispatch/DRW-0048/T01/run/run5-red-counterexamples.out:74`、`dispatch/DRW-0048/T01/run/run5-14-combined-q5.out:62`。本次仅静态核验，未跑测试、未改文件、未写 Git。

## Findings

- 无。

## 结论

pass