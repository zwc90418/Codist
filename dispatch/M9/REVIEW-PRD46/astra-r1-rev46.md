VERDICT: fail
COUNTS: P0=0 P1=3 P2=0 P3=2
FINDINGS:
- [P1] `prd/PRD-0001.md:2245` | 旧 P1-1 未关闭：请求路径已写全，回执只写了文件名，报告路径仍未写入 `REQ-182`。 | `dispatch/M9/REVIEW-PRD46/delta.md:11` 声称已有三处路径，但机器块没有 `reviews/<dispatch>.json` 或后续轮次的 `-rN` 规则。`src/codist/review.py:855` 未显式指定报告路径时会生成 `RV-<type>-<hash>.json`，仅写“代跑既有命令”不能保证落到约定位置。
- [P1] `reqdiscuss/codist/claims.json:11145` | 旧 P1-3 未关闭：20 条判定中，含 `kind`、`basis`、`full_digest`、`section_digest` 的各为 **0 条**。 | 原账本只有短 `digest` 等字段；`src/codist/claims.py:181` 将普通检查与严格检查分开，`src/codist/claims_check.py:250` 起核对类型、全文与整节绑定。普通检查零 finding 不能证明严格绑定成立。
- [P1] `prd/PRD-0001.md:2245`、`prd/PRD-0001.md:5982` | `REQ-182` 与 `AC-208/c2` 都把 rubric 的决定权写给了 `agents.json`，与要求复用的 `review run` 不一致。 | `src/codist/agents_config.py:33` 的组字段不含 `rubric`，未知字段在 `src/codist/agents_config.py:136` 被拒；`src/codist/review.py:1015` 写入的是 `review_schema.RUBRIC`。应区分“配置选组和模型”与“沿用既有评审 rubric”，不必新增配置入口。
- [P3] `dispatch/M9/REVIEW-PRD46/delta.md:249` | 基线总数正确，但差异材料按不存在的 `kind` 分组，得到 `{None: 53}`。 | 权威基线的分类键是 `rule`；实数为 28 条 `manual_fields`、13 条 `readonly_command`、12 条 `two_criteria`。PRD 版本记录对此写对了。
- [P3] `dispatch/M9/DRAW-0045/DRW-0045.draft.md:28` | 草案的人读范围表仍指向 rev45 及旧哈希。 | 同一草案的图级 pin（第 48 行）与 T01 pin（第 434 行）均已是正确的 rev46。这是交接歧义，不是机器 pin 失效。

COVERAGE: 只读核对了指定正文、快照、旧评审、差异材料、讨论与两份判定账本、仓规、实现和实际配置；另核对 rev44 快照、注册事件、冻结基线、图纸草案及评审占位。未运行测试或门禁，未修改文件。八项结论如下：

① **旧 P1 逐条关闭：否，关闭 2/4。** P1-1 否（三处路径仍不全）；P1-2 是（`type` 已移出必拒项，c2 明确忽略字段而不拒请求）；P1-3 否（20 条均缺绑定字段）；P1-4 是（`#04` 已单列拒绝、理由和替代路径）。

② **REQ-182 完整且与实现一致：否。** worker 触发、宿主执行、请求路径、硬超时、退出收尾及五项禁用均已写明，执行入口仍是 `codist.review run`，未见第二套通道。缺口是回执目录、报告命名和 rubric 权威；900 秒默认值写在 `AC-208/c3`。

③ **四个 case 唯一且可证伪：是，指验收设计，不是已有收据。** `prd/PRD-0001.md:5987` 起四个不同的 unittest 方法分别判定：非法绑定是否拒绝且零进程、零报告；注入字段是否被忽略且回执可读到 `ignored_fields`、评审仍启动；超时是否有可区分回执且无残留；fake 通道是否离线完成。宿主读取时将缺省 `type` 解释为 `code`，与 c4 使用合法请求不冲突。c2 的字段忽略行为可判，不消除②的 rubric 归属错误。

④ **既有 181 REQ / 207 AC 逐字未改：是。** 全量比较快照条目及顺序，rev43→46 只追加 `REQ-182`、`AC-208`；rev45→46 只改这两条。与 `dispatch/M9/REVIEW-PRD46/delta.md:5` 起的差异清单一致，rev46 正文机器块也与快照一致。

⑤ **四个锚点均已判定：是；20 条判定带齐绑定：否。** `reqdiscuss/codist/coverage.json:1566` 起四锚点对应 4/5/3/8 条判定；`#02` 的 5 条均指 `REQ-182`，REQ 也回指 `#02`；其余 15 条均为有理由的 `out_of_scope`。判定方向正确，不等于绑定完整。

⑥ **三行版本记录完全属实：否。** rev44 的新增项和 53 条债务分类正确；rev44→45 实际仅 `revision`、`confirmation.at` 改变，`confirmation.digest` 未变。rev46 六项中，①确实增加了请求路径、回执文件名和缺省说明，但未补全三处路径；②④⑤⑥有实物支持；③只有“共 20 条”成立，“缺绑定已修复”不成立。“不再改既有条目”以 **rev43 的 181/207 条**为基准成立，以 rev45 全部条目为基准则不成立。

⑦ **拒绝的跳过态如实落档、未变相实现：是，就所核范围而言。** `reqdiscuss/codist/2026-11-29-review-execution-bridge.md:32` 记录了操作员拒绝、全局放宽门禁、自证利益冲突、新状态须自带 REQ/用例/图纸三条理由，以及重冻存量债、新需求正常修订评审的替代路径。未见新增 manual 跳过态；`src/codist/review.py:1579` 的既有 `waive` 要求操作员授权，不是 worker 自豁免。基线 53 条内容未变。

⑧ **rev46 机器 pin 成立、交付责任明确：是；可据此宣告验收通过：否。** 复算机器哈希为 `99f3b41156e3904d496f90f7698420e63baff7dbf6eff6f9a30b87b832c61e35`，与快照、`ledger/current.jsonl:1133`、冻结基线及草案两处机器 pin 一致。`prd/PRD-0001.md:5982` 指定四例由 `DRW-0045/T01` 交付，草案第 457 行声明新建 `tests/test_review_bridge.py`；该文件尚不存在，`reviews/PRD-0001.rev46.placeholder.json:1` 也不是通过收据。两者不推翻哈希，但不能据此宣称已验收；若修订机器块关闭上述 P1，图纸须改钉新注册版本及其哈希。