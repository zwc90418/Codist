**P0=0 / P1=2 / P2=1。存在未处置 P1，本轮不通过。**

以下基于评审期间更新后的版本：已包含 `section_digest`；proposed SHA-256 前缀为 `76269f2c94f979ee`。

1. **[P1] [anchor_claims.py:88](<仓库根>/src/codist/anchor_claims.py:88)、[anchor_claims.py:161](<仓库根>/src/codist/anchor_claims.py:161)：摘要归一化会抹掉有语义的正文变化。**  
   `section_digest`、`body_digest` 对每行调用 `strip()`，并删除空行。在内存中把围栏内的：
   ```python
   if approved:
       publish()
   ```
   改成 `publish()` 不缩进，控制流已改变，但所有摘要相同，旧 `prd` 判定经 `check_strict` 仍返回 `[]`。多行字符串内部删空行同样漏检。  
   → 保留正文内部缩进及空行，至少不能归一化代码内容；增加上述语义漂移反例。新增 `section_digest` 已修复普通围栏内容替换的漏检，但没有修复这一漏洞。

2. **[P1] [claims.proposed.json:1437](<仓库根>/dispatch/M3/A2/claims.proposed.json:1437)：已被取代的规则仍认领当前 REQ。**  
   `rulings#11#c01` 的“派发后 scope/milestone 不能变”仍为 `prd→REQ-34`，与后续 scope 裁决及当前 REQ-35 不符。另有两处明确实例：
   
   - [第9765行](<仓库根>/dispatch/M3/A2/claims.proposed.json:9765)：`REQUIREMENTS.draft#04#c04`“每个状态至少一条出口”仍为 `prd→REQ-06`；`skip.md:13` 已明确修正为六个非终态。
   - [第713行](<仓库根>/dispatch/M3/A2/claims.proposed.json:713)：允许人工维护 `plan.milestones.json` 仍为 `prd→REQ-33`；当前 REQ-20 明确其为校验器产物。

   → 按后续裁决逐条重判，被取代条款写明替代依据，不能继续作为当前需求认领。

3. **[P2] [claims.proposed.json:9809](<仓库根>/dispatch/M3/A2/claims.proposed.json:9809)：理由仍被当成产品需求。**  
   `REQUIREMENTS.draft#04#c08`“串联的附带收益……”标为 `prd→REQ-06`；[第1570行](<仓库根>/dispatch/M3/A2/claims.proposed.json:1570) 的修改旧图代价分析也标为 `prd→REQ-36`。生成器在 `mode=="prd"` 下默认提升，`[x]`、粗体前缀又会遮蔽背景词检测。  
   → 对收益、方案比较、历史与统计重新做语义判定；`basis:"clause"` 不能证明已经逐条审过。

其余复核结果：

- **切分与 id**：覆盖三类条款；按物理行重复切规范句是已声明的兼容选择。74 条表头全部为 out；历史表抽查为 out。插空行、前一节增删条款不改变后一节 id；本节前插条款会顺移。
- **strict**：缺失、undecided、空/未知 target、各种多 target 形状、摘要不符、merged/waived、锚点豁免、REQ 无认领均有拒绝路径；空白 reason 被拒。`to_prd` 不计认领，stale 不计覆盖。当前元数据与正文一致，`basis` 仅是自述。
- **回填数字属实**：1129 条；716 prd／413 out；242 次 verdict 变化、127 次 prd→out、52 次提升（49 merged＋3 out）、15 次改 target。90 条 REQ 均有当前摘要匹配的 prd，但上述误判说明覆盖数字不能证明语义正确。
- **指定抽查**：decisions 六条 target 顺序正确，`#c02` 元规则判 out 合理；repair/scope-drift 的 `#02` 属问题分析。五个标题 fallback 的正文确实承载需求，可接受显式例外，但摘要漏洞需修。REQ-72 主来源 `m2-executability#11` 已认领。`REQUIREMENTS#11#c10→REQ-05` 保留有效内容并注明冲突合理，冲突仍待处置；`#c15` 被取代判 out 合理。

验证与边界：

- 四项 CLI 检查全部 **exit 0**。
- 最新目标测试：`Ran 43 tests / FAILED (errors=2)`；两项 CLI 测试均因只读沙箱无法创建临时目录报错。其余原有测试单独执行：`Ran 41 tests / OK`。测试有实质断言；全量测试因同一环境限制未运行，不能宣称全绿。
- 正式 claims 仍为旧 `@1`、1129 条；相对 HEAD，`reqdiscuss/**`、`prd/**`、`drawings/**`、账本及旧测试无改动。本评审未修改文件、账本或 Git。