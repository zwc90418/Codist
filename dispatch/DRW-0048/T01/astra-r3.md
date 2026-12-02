P0: 0  
P1: 4  
P2: 1  
P3: 0

## 逐条裁定

1. **P1-1 对象钉死：未修完整。** 两层的 `kind/id` 都已钉到 `arch / ARCH-0001`。`tests/test_m10_grant.py:195` 的 PRD、其他 ARCH、drawing 各自在 `subTest` 内调用真实读侧并独立 `assertFalse`，不是打包断言。但封套 `rev` 只做 Python 值相等比较，未严格保证整数版本自洽。旧门 19/19 也不能证明共享投影没有改变注册行为。
2. **P1-2 时点投影：已修，限 r2 指定的两个读侧。** `list` 和 `allocation_valid` 都调用 `project_grants(events, now)`。`src/codist/grant.py:77` 用 `datetime.fromisoformat` 解析带偏移时间，Python 3.12 能正确比较 `Z` 与 `+08:00`；`tests/test_m10_grant.py:201` 对授权和撤销各测了前一微秒及等值，两侧均有断言，但时间样本用的是 `+08:00`。旧注册门在 `src/codist/arch_ratchet.py:183` **有意传 `None`**：同一 `now` 下，未来授权可让旧门先放行，未来撤销也可让旧门先拒绝。这是保留原有全量读取语义，不是两个新读侧又分叉。
3. **P1-3 单目标解析：修出新问题。** `revoke` 写前检查、`list` 和 `allocation_valid` 都经同一投影；新写入只认十进制 seq。旧精确引用优先于 `cause_seq`，与 r2 所见 `list` 一致；同一快照内，歧义不会自动撤掉任何候选。但乱序时间戳可让同一旧撤销随查询时间改变解释；把新解析接到旧注册门也改变了它对历史记录的裁定。
4. **P1-4 冲突收敛：已修。** 对投影已经识别出的候选，`src/codist/grant.py:174` 逐笔排除已撤销项；只要还剩一笔，就仍进 `conflicts`，不会只留历史提示。`tests/test_m10_grant.py:332` 在真实临时账本上，经生产 CLI 的 `main(argv)` 执行修复命令，实断言剩一笔退出 `1`、全撤退出 `0`、冲突清空、独立授权仍有效。这是进程内 CLI，不是 mock，也不是子进程测试。
5. **回归与诚实性：修出一处证据缺口，未见伪造。** run3 的 10 个用例名都保留在 run4 的 15 个中。C-02 仍在同一 `NOW`、同一分配上真实撤销并重读；W-10 仍断言旧门抛 `E_ARCH_RATCHET_GROWTH`；C-06 的唯一命中和歧义、C-04 的 `E_FIELD_OUT_OF_RANGE` 及不落盘断言均在。没有为迁就 W-10 改码或伪造该码。新增对象约束却使一个既有反例无法独立证明 scope 检查，见最后一条 finding。r2 的“四条路径”文字已修；图纸属主的 W-10 P2 不计入本轮。

## Findings

- [P1] `src/codist/arch_ratchet.py:146` — 封套 `rev: true` 与 payload `revision: 1` 在 Python 字典比较中相等。账本严格校验 payload 的整数版本，但 `src/codist/ledger_core.py:961` 对封套对象只检查 `kind`，所以这并非只能用未验证事件构造的情况。应在 `_active_grant` 显式检查封套 `rev` 是严格整数，并补一条经真实账本读回的反例。
- [P1] `src/codist/grant.py:97` — 旧授权串的候选集取决于**查询时刻**，不是**撤销发生时刻**。例如按 seq 先记录 A、再记录未来生效的同串 B，随后追加一条时间介于两者之间的旧撤销：在撤销时刻只命中 A；到 B 生效时重放，同一撤销变成歧义，A 未经重新授权就恢复有效。`src/codist/ledger_store.py:337` 不要求 `at` 随 seq 单调。应按撤销自身的 `at` 和此前的 seq 固定旧串候选，并断言时钟跨过 B 后 A 不会复活。
- [P1] `src/codist/arch_ratchet.py:183` — 旧注册门不只是新增了十进制撤销识别。对旧精确引用指 A、`cause_seq` 指 B 的历史记录，变更前的注册门会拒绝继续使用 B；现在共享解析只撤 A，若 B 满足注册的其余条件，就能重新放行。`tests/test_m10_grant.py:224` 只检查新分配门和列表，不检查注册门。应保留新读侧的单目标规则，同时让旧注册门对这类矛盾历史保持拒绝，或由图纸属主明确批准语义迁移并补注册回归。
- [P1] `src/codist/arch_ratchet.py:184` — 一条**与当前架构授权无关**的历史异常会清空整份注册授权索引。例如其他对象的十进制撤销带旧式 `capability_ref`：账本形状允许字符串，`src/codist/grant.py:68` 却会抛 `E_GRANT_HISTORY`；这里捕获后把全部授权置空，最终误报 `E_ARCH_RATCHET_GROWTH`。应区分历史损坏与目标缺授权，不要吞错后当作空账本；补“有效 ARCH 授权与无关异常撤销并存”的旧门用例。
- [P2] `tests/test_m10_grant.py:153` — 用来证明非 headroom scope 无效的 `unexpired` 同时是 `prd / PRD-0002`。对象钉死后，即使删掉生产代码的 scope 检查，这条断言仍绿。应增加合法 `arch / ARCH-0001`、未过期、未撤销、**仅 scope 错误**的反例。这里缺的是证据，不是说生产代码已经漏判 scope。

## 结论

**fail**。15/15、18/18、19/19 回执与督导实测一致，但没有覆盖上述反例。本次仅静态核对代码、差异与既有证据；未运行测试、未改文件、未写 Git。