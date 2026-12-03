# 独立调查：DRW-0056/T02 的签发判据是否可收敛（astra-r47 给了 10 条 P1）

只读调查。可读文件、可跑只读命令（`python -c` 读/调用纯函数）、可用内存构造调用；
**不得修改任何源文件/测试/图纸/账本**，唯一允许写的文件是本报告。

## 事实（连续四轮评审，P1 数不降反升）

| 轮次 | 评审 | P0 | P1 | P2 |
|---|---|---:|---:|---:|
| R44 | `astra-r44.md` | 0 | 5 | 1 |
| R44f | `astra-r44f.md` | 0 | 3 | 1 |
| R45 | `astra-r45.md` | 0 | 4 | 3 |
| R47 | `astra-r47.md` | 0 | **10** | 1 |

每轮都修掉了上一轮的具体反例（零片证据、布尔展示行、前版取 rev2、三条负例、历史里程碑重复派生、
`StoreError` 路径、一行多语句 —— 这些复审都已**确认关闭**）。但新一轮又找出 10 条新反例，
共同形态是：**“签发器没有把某个派生字段/跨文档字段核到自相矛盾”**，例如

1. 跨版 ARCH 的对称差 scope 让未变项（`REQ-01`）根本不进继承循环 → 收据里没有“继承自 rev1”的记录（`doc_facts.py:345`、`review_checks.py:1705`、`tests:7538`）。
2. 无版本跨图选版只看投影成员资格，不查已验事件 → 声明 rev1 却被选成 rev2（`doc_receipt_binding.py:137`、`doc_snapshot.py:134`）。
3. `read_prior_bytes` 对 `bytearray` 复制两次，哈希与返回值可能不是同一份字节（`review_checks.py:897`）。
4. 历史 delta 的 `prior_source.artifact_rev` 自引用（等于本版）能先签发，版本检查排在读 `.raw` 之后（`doc_receipt_binding.py:364`、`review_checks.py:1609/1650`）。
5. 单片覆盖整件时 `content_shards[0].sha256` 不等于制品 SHA 仍可签发；`start_line=7,end_line=1` 也可签发（`doc_receipt_binding.py:100/374`）。
6. 证据分片只核了部分字段：`index` 改成 9、证据 `bytes_len=0`、主报告 `covered_count=99` 都能签发（`doc_review.py:128/260`、`doc_receipt_binding.py:167`）。
7. 答卷/证明没绑到同一对象：答卷路径指向 rev2 目录、`shard_index` 由 `1`→`true`、`exits[0].ok` 由 `true`→`1`（`doc_receipt_binding.py:228/236/364`）。
8. 主报告自身矛盾越过签发：`coverage.req_refs=true`、`conclusion=fail` 而收据 `pass`、`input.rubric` 版本不同（`doc_receipt_binding.py:381`、`review_checks.py:1457/1572`）。
9. 显式给了 `prior_artifact_raw` 但不可解析时，仍走“没有原文”的事件分支（`review_checks.py:1375/1397/1615`）。
10. 仍有**一行多语句**（`review_checks.py:1648`），且 AST 用例只扫 `_replay_upstream_lines`（`tests:7805`）。

## 你必须回答的五问（每问要能在仓库里定位）

**Q1 — 分类。** 把上面 10 条逐条归入：
**A** 属签发器的绑定职责（必须在签发前判，且拒因指向具体字段）；
**B** 属**报告/收据/exec 的形状与跨文档一致性**（应由 schema/生产端保证，签发器只需消费）；
**C** 设计固有（字面闭环要求签发器重算全链路，与 400 行硬顶和“单一核算”设计冲突）；
**D** 纯测试质量。给出判断依据（引用 PRD/图纸原文或代码事实），不要凭印象。

**Q2 — 给出“签发前必须成立的事实集合”。** 一个**有限、可枚举**的清单（建议 ≤12 条），说明每条由谁负责
（签发器 / 报告 schema / 生产端 / 重放），以及“不在清单上的字段出现问题时会怎样”（必须保证：
**不能在拒签的地方变成放行**，允许在签发后拒，但不得变成 `ok=True`）。这份清单就是收敛判据。

**Q3 — 最小落地。** 在**现有预算**内给出补丁计划：`doc_receipt_binding.py` 395/400（剩 5 行）、
`review_checks.py` 1811/1817（剩 6 行）、`doc_materials 391/400`、`doc_facts 396/400`、`doc_delta 369/400`、
`doc_snapshot 370/400`、`doc_review 400/400`。必须写清“删/搬什么来腾行”，以及哪些条目不修、
降级为 P2 债（含理由与到期条件）。**不许用“重写整个模块”当答案**；若你认为确实需要结构调整，给出
≤10 行摘要并标明这是操作员决策。

**Q4 — P1-1 的口径问题。** 图纸 T02 写“delta 只继承与其自身快照匹配的前版独立收据且项与相关输入未变的覆盖，
并保留来源”。ARCH 的 scope 是**对称差**，未变项不在 scope 内 —— 那么“未变项要有继承来源记录”是
**契约要求**（→ 必须修）还是**契约不要求**（→ 评审要求过度）？请引用 `drawings/DRW-0056.md` 与
`prd/PRD-0001.md` 的原文判断，并给出两种结论下各自的修法。

**Q5 — 收敛判断。** 按你给出的 Q2 清单，现有实现还差几条？修完是否可能再来一轮“10 条新 P1”？
如果你的判断是“按现在的判据写法永远收敛不了”，明说是哪条判据写得无界，并给出**有界化**的措辞建议
（这条建议会由督导上呈操作员）。

## 交付

写到 `dispatch/DRW-0056/T02/investigation-r48.md`，结构固定：

```
## CLASSIFICATION（Q1 表格）
## PRESIGN_FACTS（Q2 清单）
## PATCH_PLAN（Q3，逐处 file:line + 行数增减 + 腾行来源）
## INHERITANCE_VERDICT（Q4）
## CONVERGENCE（Q5）
```

判据：**不许给“两种都行”**；每条结论要能指到具体文件行或原文片段。
