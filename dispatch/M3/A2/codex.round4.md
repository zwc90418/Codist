**P0=0 / P1=3 / P2=2。存在未处置 P1，暂不建议合并 proposed。**

1. **[P1] [anchor_claims.py:32](<仓库根>/src/codist/anchor_claims.py:32)** 规范句按物理行切分，未达到 REQ-76 的逐句粒度。内存复跑中，`必须记录日志。不得删除记录。` 只产生一条；`必须` 跨行写成 `必\n须` 时退化为标题条款。现有 architecture 文档也被切成多个句子残片。`full_digest` 能防漂移，但不能补上独立判定 → 应先还原段落，再切规范句；为旧 id 明确迁移规则。

2. **[P1] [claims.proposed.json:1548](<仓库根>/dispatch/M3/A2/claims.proposed.json:1548)** `scope-drift#03#c01` 的“已受理任务 id、traces、断言、证据永久冻结”被认领为 **REQ-35**；对应语义实际是 **REQ-34**。REQ-35 管 scope 增减及移出记录，下一条 `#c02` 才对应它 → 将两条分别对应 REQ-34、REQ-35，不能沿用该节候选 target。

3. **[P1] [claims.proposed.json:1022](<仓库根>/dispatch/M3/A2/claims.proposed.json:1022)** `repair#06#c01` 仍以 `prd→REQ-38` 认领“已派发或已受理任务可以加 steps、改断言”；现行 REQ-38 明确要求触及已派发任务即拒绝，REQ-34 又冻结已受理断言。紧随的 `#c02` 使用 `BLOCK_SCOPE_CHANGE`，现行预算规则是 REQ-39 的 `BLOCK_AMEND_BUDGET` → 重判历史条款及被替代部分，不能把相互冲突的整条正文记为已进入现行 PRD。

4. **[P2] [claims.proposed.json:524](<仓库根>/dispatch/M3/A2/claims.proposed.json:524)** `milestones#06#c03` 明确要求 milestone 必须来自已注册划分，却仅因位于“影响”节被判“不属于需求”。这正对应 REQ-20 → 判为 `prd→REQ-20`，或明确说明与哪条已认领条款重复；“影响清单”不足以否定规范内容。

5. **[P2] [claims.proposed.json:2992](<仓库根>/dispatch/M3/A2/claims.proposed.json:2992)** `review-round2#03#c02` 的“下放会造成审计混账……”是选择 validator 的理由，却被记为 `prd→REQ-48` → 应归背景/理由并说明对应裁决；这说明 `basis:clause` 不能证明已完成语义复核。

其余重点核查结果：

- **切分与摘要**：74 条表头全部为 out；检查到的变更记录表和统计/历史表行也为 out。id 不含行号，前节增删条款不影响后节，同节插入造成顺移已说明。续行、段落前文、代码及未切分正文均有摘要保护；未发现摘要不符仍能通过 strict 的路径。
- **五个标题例外**：正文确实承载对应需求，作为显式兼容例外可以接受。`body_digest` 由文档侧决定是否检查，不能改 `kind` 绕过；另有 `full_digest`、`section_digest` 保护。REQ-72 主来源 `m2-executability#11#c01` 已认领，不只依赖 sidecar。
- **strict**：缺失/undecided、空或未知 target、多 target、`targets` 单元素/空数组/null/对象、空白 reason、merged/waived、锚点豁免及无人认领 REQ 均有拒绝路径。`to_prd` 不计入 REQ 覆盖。`text`、`kind` 不符会拒绝；`basis` 只是自述，合法值可互换。
- **回填统计真实**：1129 条、711 prd、418 out、90 REQ 均有未漂移认领；247 次 verdict 变化、132 次 prd→out、52 次非 prd→prd（49 merged＋3 out）、15 次 target 变化全部重算吻合。生成器仅在内存执行 `build()`，结果与 proposed 完全一致；它仍使用节级模式、旧 target 和启发式分类，不能据此证明逐条语义正确。
- **指定抽查**：decisions#04 六条 target 顺序正确；#c02 作为本仓元规则判 out 有依据。repair#02、scope-drift#02 确属问题分析。REQUIREMENTS#11#c10 回指 REQ-05 有依据，但启动器与 REQ-49 的冲突仍未解决；#c15 被后续部署裁决取代，判 out 合理。

验证实际使用已找到的 **Python 3.12.9**；`py` 在当前环境无法发现解释器。全程禁用字节码缓存。

| 检查 | 实际结果 |
|---|---|
| proposed strict／非 strict | 均 exit 0 |
| 正式 claims check | exit 0 |
| sources check --prd | exit 0 |
| 最新目标测试完整运行 | `Ran 46`，`FAILED (errors=2)` |
| 不需临时夹具的目标测试 | `Ran 44 / OK` |
| 全量测试，更新前快照 | `Ran 1306`，`FAILED (failures=5, errors=596)` |

目标测试两个错误来自临时目录不可写；全量输出亦有大量临时目录及 `ledger/.lock` 权限错误，**不能宣称全量 OK**。测试包含真实断言、正反例和漂移检查，未见旧测试期望被修改。

相对 HEAD，`prd/**`、`drawings/**`、`reqdiscuss/**`、账本及旧测试无差异；正式 claims 仍为 schema v1、1129 条旧回填。本次未修改文件、账本或 Git。评审期间外部更新使目标测试由 44 增至 46 条，已复核更新；proposed 未变，SHA-256 前缀为 `1031132ef450bcd5`。