**P0=0 / P1=2 / P2=1**

**存在两项未处置 P1，proposed 暂不宜合并。**

1. **[P1] [claims.proposed.json:1325](<仓库根>/dispatch/M3/A2/claims.proposed.json:1325) 真实规则表数据行被误判为背景。**  
   `2026-10-21-rulings#06#c04` 规定“证据留在外部，账本只记 path 与 sha256”，正是 REQ-11 的明确内容，却被判 `out_of_scope`，理由为“背景/理由/现状等叙述”。同类错误还有 [REQUIREMENTS.draft#03#c02、#c04](<仓库根>/dispatch/M3/A2/claims.proposed.json:9660)：它们规定大对象的存储位置与边界，并非历史统计。生成器把“证据／事实／原文”等行首词当成背景，产生了错误降级。  
   **→ 建议：逐条恢复真实规则的认领，并复核采用同一背景理由的规则表数据行。**

2. **[P1] [claims.proposed.json:3187](<仓库根>/dispatch/M3/A2/claims.proposed.json:3187) 历史背景和明确暂缓项被误认领为产品需求。**  
   `2026-10-23-closure#04#c01` 只是描述当时“代码做完、进度仍显示未开工”的现象，却标成 `prd→REQ-56`；真正的收口规则在后续条款。另一个确定反例是 [REQUIREMENTS.draft#09#c16](<仓库根>/dispatch/M3/A2/claims.proposed.json:10332)：正文明确说 `agent_reported_ms`“随成本项暂缓”，却标成 `prd→REQ-09`。  
   **→ 建议：分别改为背景、暂缓的 `out_of_scope`，写具体理由，并复核生成器在旧 `prd` 节内默认提升的条目。内存复核表明，撤销这两条错误认领后，90 条 REQ 仍全部覆盖。**

3. **[P2] [criteria.md:33](<仓库根>/dispatch/M3/A2/criteria.md:33) 同一物理行多句共享判定。**  
   这是明确登记的兼容性限制，按要求不作 P1 阻断。  
   **→ 建议：保留现有 1129 个 id，按已登记的后续迭代处理更细粒度判定。**

其余复核结果：

- **切分与摘要：**三类条款均有实现；74 个表头全部为 `out_of_scope`，抽查的统计、历史表数据行也正确排除。续行重复切分已有说明。id 不依赖行号，前节增删条款不改变后节 id。`full_digest`、`body_digest`、`section_digest` 的漂移均会阻断，未发现摘要不符仍通过 strict 的路径。
- **五个标题例外可接受：**阅读正文后，确实存在对应需求，整节正文及代码受摘要约束，并非只签标题。REQ-72 的 `m2-executability#11#c01` 已认领，未仅靠 sidecar 条款。
- **strict 反例有效：**缺失／未决、无效 target、单元素 `targets`、list/dict、多种分隔符、空白 reason、merged、waived、锚点豁免均被拒绝；`to_prd` 和 stale 条款不计入 REQ 覆盖。伪造 `text`、`kind` 会报错；`basis` 只是声明，不能证明人工逐条复核。
- **统计真实但不证明语义正确：**独立复算确认 1129 条、701 prd／428 out、259 条 verdict 变化、143 条 prd→out、53 条非 prd→prd（49＋4）、19 条 target 变化全部一致；只调用生成器 `build()` 可复现 proposed。它不是简单整节复制，但仍有上述语义误判。
- **指定抽查：**decisions 的六条 target 符合 REQ-33/81/28/33/08/08；其元规则及 repair/scope-drift 问题分析判 out 可接受。`REQUIREMENTS#11#c10→REQ-05` 有正文依据，启动器冲突已明确记录；`#c15` 被后续部署裁决取代，判 out 合理。
- **边界：**相对 HEAD，`prd/**`、`drawings/**`、`reqdiscuss/**`、账本无差异；旧测试未修改，未发现删除锚点、REQ、AC。正式 claims 仍为原有 `@1`、1129 条，与 HEAD 一致。本次未修改文件或写 Git。

验证结果：proposed strict、proposed 非 strict、正式 `claims check`、`sources check --prd` **均 exit 0**。测试具有具体断言，并非只比退出码。

本机 `py` 报未安装 Python，改用已找到的 Python 3.12、禁用字节码缓存运行：

- 完整目标测试：`Ran 47 tests`，**FAILED (errors=2)**；两条 CLI 测试均因只读沙箱无法创建临时目录而失败。
- 三个无需临时文件的测试类：**Ran 45 tests / OK**。
- 全量测试未运行：临时夹具写入已受沙箱限制，不能据此宣称全量通过。