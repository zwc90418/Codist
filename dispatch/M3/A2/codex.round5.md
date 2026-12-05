**P0=0 / P1=4 / P2=1**

存在以下 4 项未处置 P1，暂不能认可 A2 回填完成。未发现 P0。

1. **[P1] [src/codist/anchor_claims.py:48](<仓库根>/src/codist/anchor_claims.py:48)** 围栏切换不区分标记类型，新增 `~~~` 支持引入漏切。实跑：
   ```python
   split("## A\n```text\n~~~\n- inside code\n```\n- real rule\n")
   ```
   HEAD 返回 `real rule`；当前实现返回 `inside code`，真实列表被吞掉。→ 保存开栏字符及长度，只接受匹配的闭栏；补此反例，并确认现有 1129 个 id 不变。

2. **[P1] [claims.proposed.json:3932](<仓库根>/dispatch/M3/A2/claims.proposed.json:3932)** 背景、理由仍被当成需求。`closure#21#c01`、`#22#c01` 明确描述历史缺口，却分别判为 prd→REQ-61/56；`REQUIREMENTS.draft#18#c07` 的“默认 upheld 的理由”也判为 prd→REQ-19。生成器没有剥离 `**`、`[x]` 等标记再识别背景前缀，`basis=clause` 不能证明逐条复核。→ 将这些背景条款改判并写具体理由，复查同类条目。

3. **[P1] [claims.proposed.json:2105](<仓库根>/dispatch/M3/A2/claims.proposed.json:2105)** `supervisor#04#c07` 的“tick 2 s / 心跳 5 s”仍沿用整节 target `REQ-11`。REQ-11 规定督导构成及职责，tick 频率的直接落点是 REQ-08；同义的 `decisions#04#c06` 本轮已经指向 REQ-08。→ 统一按条款语义回指 REQ-08，复查多主题章节的 target。

4. **[P1] [claims.proposed.json:11102](<仓库根>/dispatch/M3/A2/claims.proposed.json:11102)** `REQUIREMENTS.draft#18#c06` 把“裁判必须使用不同通道”判为 prd→REQ-19，但[现行 REQ-19](<仓库根>/prd/PRD-0001.md:319)明确是“建议通道不同”；`supervisor#04#c10` 也明确“不强制”。→ 将纯旧约束标为被取代；同步复核仍含强制措辞的 `supervisor#04#c05`，不能把相反规则同时算作有效认领。

5. **[P2] [criteria.md:33](<仓库根>/dispatch/M3/A2/criteria.md:33)** 物理行内多句共享判定，续行也可能形成重复条款。按本轮约定记为已知限制，不作为 P1；沿用文档登记的 owner 与到期安排，后续细分应保留旧 id 映射。

其余重点核验结果：

- **id 与摘要**：新旧 1129 个 id 完全相同；所有条目的正文、kind 和适用摘要均与当前切分结果一致。前节增删条款不影响后节 id，同节前插条款会顺移。内存变异确认续行、未切段落、代码块及 fallback 正文改动都会触发 stale，且不再认领 REQ。
- **五个标题例外可接受**：实际绑定整节正文，并非只签标题。REQ-72 主来源 `m2-executability#11#c01` 已认领，不只靠 sidecar。
- **strict 拒绝路径有效**：缺失、undecided、空/未知 target、各种多 target 形状、空 reason、merged/waived、锚点豁免、摘要漂移均被拒；`to_prd` 不认领 REQ。未发现摘要不符仍通过 strict 的路径。
- **统计真实**：707 prd、422 out；253 次 verdict 变化、137 次 prd→out、53 次提升（49 merged＋4 out）、16 次改 target 均独立重算一致。90 条 REQ 均有未漂移 prd 认领，但这不能消除上述语义误判。
- **指定抽查**：`decisions#04` 六个 target 符合要求，c02 元规则判 out 合理；repair/scope-drift 的 #02 确属问题分析。`REQUIREMENTS#11#c10` 回指 REQ-05 有依据，但与启动器裁决的冲突仍需后续处置；c15 被取代判 out 合理。74 个表头全部 out，所查统计及历史表数据行也为 out。
- **边界**：相对 HEAD，正式 claims、coverage、PRD、图纸、需求正文、账本和旧测试均无改动；正式 claims 仍为 @1、1129 条旧回填。本次评审未修改文件或 Git。

测试与命令实跑：

- proposed strict、proposed 非 strict、正式 `claims check`、`sources check --prd`：**全部 exit 0**。
- 目标测试：`Ran 46 tests`，**44 通过、2 errors**；两项 CLI 测试因只读环境无法创建临时目录失败。单独运行三个无需临时目录的测试类：**Ran 44 tests / OK**。
- 全量：**Ran 1308 tests / FAILED (failures=5, errors=596)**，大量错误来自临时目录或锁文件不可写，未取得全量 OK。测试有实质断言，未发现修改旧期望来放绿。

本机 `py` 报 `No installed Python found`；上述复跑使用找到的 Python 3.12.9，并禁用字节码写入。修复 P1 后，应在允许测试临时目录写入的环境重跑原测试命令。