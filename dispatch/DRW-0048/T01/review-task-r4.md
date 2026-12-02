# DRW-0048/T01 run5 只读评审（gpt-6.2-astra）

你是独立只读评审。对象：`DRW-0048` **rev3** / T01（REQ-201 / AC-227，含 REQ-184 最窄接缝），run5 草稿。
**不跑测试套件、不改任何文件、不写 Git**；只读代码与证据，输出 P0/P1/P2/P3 计数与逐条 finding。

## 事实

- 你在 `astra-r3.md` 里给了 4 条 P1 + 1 条 P2；独立调查 `investigation-r1.md` 把它们判为 A / B / A / A，并给出了契约。
- 图纸已升 **rev3**（`drawing_hash fbfb0ce2…`，`drawing.validated` seq 1316、`task.activated` seq 1317、`drawing.activated` seq 1318）：`D-04.shape` 收窄、`steps[n=2]/[n=6]` 写死「十进制→精确引用→cause→旧串唯一命中」与 `record.seq < revoke.seq` + `record.at <= revoke.at` 双界、`W-10.negative.error_code` 改为 `E_ARCH_RATCHET_GROWTH`。`tasks[*].expected` 被 `E_REVISION_DROPS_ACCEPTED` 冻结、一字未动（这是有意的，不是漏改）。
- run5 草稿：`dispatch/DRW-0048/T01/draft.md` 的「run5 按调查裁定收口」一节；`STATUS: draft`，无 `report.md`。
- 证据：`dispatch/DRW-0048/T01/run/run5-*.out`。
- 写集仍四文件。督导实测（直跑）：`tests.test_m10_grant` **19/19**、`tests.test_event_payload_shapes` 18/18、`tests.test_arch_ratchet_anchor` 19/19 全绿；正本/`confirmation`/账本 1316 三处 `drawing_hash` 一致（`fbfb0ce2…`）。

## r3 四条 P1 的复验（逐条给「修死 / 未修死 / 修出新问题」）

1. **P1-1 严格版本**：`arch_ratchet.py` 是否改成显式 `type(rev) is int` + 封套/payload 版本一致（不再靠字典宽松相等）？`rev: true` / `revision: 1` 是否**经真实临时账本追加并读回**后断言为 `False`，整数 `1` 对照为 `True`？
2. **P1-2 候选时点固定**：旧串候选是否真的按 `record.seq < revoke.seq` **且** `record.at <= revoke.at` 固定？`now` 是否只控可见性？A / 未来 B / 落在两者之间的旧撤销 R 这个夹具下，`R.at` 与 `B.at` 两次查询是否都只撤 A、B 不会让 A 复活、也不会把 R 变成歧义？
3. **P1-3 旧门隔离**：`_authorize` 是否回到 `git show 539d95c7:src/codist/arch_ratchet.py` 的**逐候选判据**、只额外承认十进制 `grant_id`？矛盾历史（`grant_id=grant.recorded#A` + `cause_seq=B`）下，旧门是否**拒绝注册 B**，而 `list`/`allocation_valid` 只把 A 标成已撤（三处都要有断言）？
4. **P1-4 无关异常**：是否去掉了「捕获 `GrantError` 就清空索引」的兜底？「有效 ARCH 授权 + 另一对象的异常十进制撤销」是否注册通过、不报 `E_ARCH_RATCHET_GROWTH`；正对照「合法十进制撤销直达该 ARCH 授权」是否被拒？拒绝是否**不是**靠吞 `E_GRANT_HISTORY`？

## 其余必读

- P2 复验：是否补了「合法 `arch/ARCH-0001` + 未过期 + 未撤销 + **仅 scope 错**」的独立反例（现有 `tests/test_m10_grant.py:153` 的样本同时是 `prd/PRD-0002`）。
- W-10 双证据：`allocation_valid` 返回 `False`、同一夹具旧门抛 `E_ARCH_RATCHET_GROWTH`，两者都在，且没有伪布尔函数抛注册错误。
- **真实历史回归（请静态推演，不要跑）**：`ledger/current.jsonl` 只有两条旧式撤销——`389 → 388`（`grant_id=grant.recorded#388`、`cause_seq=388`，同串被 387/388 共用）与 `1136 → 1135`（`grant_id` 与 `capability_ref` 都是 `grant.recorded#1135`、`cause_seq=null`）。按 run5 的旧门，这两条历史是否仍得出与改动前相同的裁定（388 被拒、387 不被同串否决；1135 被拒）？有没有被新逻辑改判？
- 回归诚实性：19 条是否有删除/放宽既有断言（尤其 C-02 真实读侧、C-06 精确 seq、C-04 `E_FIELD_OUT_OF_RANGE`、歧义修复退出码）；新增断言是否能区分正确与错误实现（不是恒真）。

## 输出格式

```
P0: n
P1: n
P2: n
P3: n

## r3 四条复验
1. P1-1：
2. P1-2：
3. P1-3：
4. P1-4：

## 其余
- P2：
- W-10 双证据：
- 真实历史 389/1136：
- 回归诚实性：

## Findings
- [P?] `file:line` — 问题、证据、建议修法
...

## 结论
pass / fail
```

P0=不可复现/假绿；P1=真缺陷或验收不成立；P2=漂移/缺证据；P3=文字。只读，不跑套件。
