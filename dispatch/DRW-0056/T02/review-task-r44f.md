# DRW-0056/T02 · R44 独立只读评审（收口轮，R44f 后）

只读评审。不要修改文件、不要跑测试套件、不要写 Git、不要操作账本。允许读仓库内任意文件与 `git show`。

## 评审对象

`git diff aae864a0..8c688a94 -- src/codist tests`（R44 全量），以及之后 R44f 的唯一改动
（`tests/test_doc_review_run.py` 3c 段，`run/r44/50-red-s4c.out` 是它的红证据）。当前工作树即该状态，
HEAD = `e627a489`（此后只有文档提交）。

依据：`dispatch/DRW-0056/T02/prompt-repair-r43.md`（原合同）、`prompt-repair-r44.md`（结构断言裁定）、
`astra-r44.md`（上一轮 5 条 P1 与 1 条 P2）、`investigation-r44e.md`（3b/3c 的裁定与 PATCH PLAN）、
`adjudication-r44c.md`（督导裁定）。收口证据：`run/r44/51`–`56`（43/66/93 OK、arch exit 0、空白 0、八文件行数）。

## 要验的四组

**A. 上一轮五条 P1 是否真的关了（用评审自己的反例复述）**

1. 前驱缺快照不再掩盖“包内已知矛盾”（`upstream_lines` 清空、`shard_count` 与收据清单冲突）——应零签发、零 `.raw` 读、零派发。
2. 签名后读者复用/改写 `bytearray`，重放仍用签发时的不可变字节。
3. pins 只换顺序即被拒；索引仍用于查重与整件匹配。
4. 跨图依赖注册表不可解析 → 稳定 `E_REVIEW_RECORD_STALE` + 对象路径，不外逸异常。
5. 三组负例（材料缺项、重复成功退出、继承项洗成 current）确实到达目标分支，并断言目标 finding 路径。

**B. S4 3b/3c 的断言拆分是否“更强而非放宽”**

3b 与 3c 的包是否真如调查所述逐字节同构；3c 新断言是否锁住：宿主诊断保留 `E_FIELD_MISSING /coverage/tasks` +
T01、`ver` 恰好一条 `/input/doc_receipt/independence/reviewers`、`require_execution=False` 重建零签发零 `.raw` 读
且 `tasks/T01` 为 `missing/prior_evidence_unverifiable`。若你认为任何一条只是把旧断言换了个写法而语义变弱，按 P1 报。

**C. 生产侧不变量**

唯一 `SealedBytes` 构造点、唯一规范 `.raw` 读点、`doc_snapshot` 无残留裸工厂、报告不得自证覆盖、
签发失败不得从入参拼 finding；`review_schema` 的 pins 顺序改动是否只作用于带 `doc_receipt` 的报告。

**D. 预算与遗漏**

八文件物理行数是否靠压行/删注释达成（`doc_review` 与 `doc_materials` 已在 400 硬顶）；
是否还有第二判定路径、双写或未迁移的调用方。

## 输出

首行给结论：`pass` 或 `fail`；随后 `P0 / P1 / P2` 三级清单，每条给 `file:line`、可触发的输入或路径、影响与建议修法；
最后给各级计数。**只报你能在代码里定位的问题**，不要复述已经修好的项。
