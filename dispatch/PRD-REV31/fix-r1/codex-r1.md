**结论：`fail`**

当前 JSON 已修正状态失真，计数和残债均符合要求；但转换脚本仍有两处 P2，尚不能确认修复完整且不扩范围。

**P0/P1/P2/P3 清单**

- **P0/P1/P3：无。**
- **P2：默认生成会改动要求保持不变的 RV-13…RV-16。**  
  [build_review_record.py:282](F:/codist/dispatch/PRD-REV31/build_review_record.py:282) 对六条继承问题统一写入 `reviewer_status`，因此重新生成时会给 RV-13…RV-16 新增字段，而当前正式记录没有这些字段。这违反“其它 14 条完全不动”，也造成脚本与交付记录不一致。**建议：仅给 RV-11/RV-12 新增 `reviewer_status`，其余条目保留原字段结构。**

- **P2：显式 override 后，摘要仍硬编码声称 open。**  
  [build_review_record.py:187](F:/codist/dispatch/PRD-REV31/build_review_record.py:187) 固定写“RV-11/RV-12 … status … 保留 open”，但第 308 行允许通过 `--mark-resolved` 将其改为 `resolved`；第 216 行也固定称六条都是 open。使用本轮新增的合法参数后，会生成字段与说明互相矛盾的记录。**建议：完成 override 后，根据最终 status 生成摘要及相关说明，并明确区分评审者状态与覆盖后的状态。**

**A/B/C 逐条核对**

- **A1：通过。** 从 Markdown 抽出的机读块与脚本读取的 `review-rev31.codex.json` 完全一致。RV-11/RV-12 均为 `status=open`、`reviewer_status=open`；note 保留“主体措辞已解决”，并指向各自 residual。
- **A2：通过。** Git diff 显示原有六条 residual 完全未动，仅追加 RV-17；severity、target、owner、due、why_not_this_round 均符合要求。
- **A3：通过。** 新增 severity 为 0/0/0；`new_open_p2_count=0` 且有过程债口径说明；继承 open 为 RV-11…RV-16 六条，不含 RV-17；总 severity 为 p1=10、p2=6。当前 JSON summary 不再声称两条已 resolved。
- **B4：通过（当前 JSON）。** RV-01…RV-10、RV-13…RV-16 完全未动；原六条 residual 未动；其余 diff 仅涉及指定字段、RV-17 及相关 review 元字段。
- **B5：限定通过。** 按指定基线排除 DRW-0016 遗留改动后，本轮两个目标文件之外没有新的已跟踪文件 diff；暂存区为空。另见未跟踪的 `dispatch/DRW-0019/`、`reviews/DRW-0016.rev4.placeholder.json`、两份 `ledger-*.txt`，缺少轮前快照，无法确定归属，未计为本轮越界。检查期间 HEAD 保持 `ff26f79`，不能据此独立证明轮前没有提交。
- **C6：状态透传通过，整体未通过。** 静态逻辑从 dispositions 读取 status，缺失或非法值会报错；没有“措辞解决→resolved”的默认路径。当前输入下 `main([])` 会保留两条 open。open→resolved 必须显式 override，理由去空白后不能为空并写入 `status_override.reason`；对评审者已给 resolved 的条目再 override 会拒绝。未见新增测试文件或 `src/` 改动。但存在上述两处 P2。

**D7/D8**

- 当前记录按 `issues[].status` 聚合得到六条 open，不会读成全部解决。`unresolved_count=0` 有明确“仅本轮新增”说明，不与继承 open 矛盾。
- 当前记录没有把措辞解决等同于覆盖债清零；RV-17 已写清转写失真、本轮改正、默认透传、后续逐条核对四层意思。矛盾出现在脚本的 override 输出路径。

**计数核对**

| 对象 | 实际数量 |
|---|---:|
| issues | 16 |
| p1 / resolved | 10 |
| p2 / open | 6 |
| 本轮新增 issues | 0 |
| residuals | 7（原有 6＋RV-17） |
| 继承 open 债 | 6（RV-11…RV-16） |

**未证明事项**

未运行任何测试、未执行转换脚本或验证真实写盘行为；未修改文件。`py` 启动器报告未安装 Python，未完成 Python AST 检查；JSON 解析和计数使用 PowerShell 完成，历史内容是否改动依据只读 Git diff 核对。