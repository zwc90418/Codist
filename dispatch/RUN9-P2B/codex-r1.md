复审发现 **3 条 P2**，本轮尚不能判清零。全程未运行测试套件、修改文件或执行 Git。

1. **P2：四问“可直接照抄”示例含非法证据锚点。**  
   [codist-review/SKILL.md:68](/F:/codist/skills/codist-review/SKILL.md:68) 写成 `reqdiscuss/codist/2026-11-11-m6-review#03`；实际格式是 `<项目>/<文件>#NN`，不带 `reqdiscuss/`。依据 [review_rubric.py:459](/F:/codist/src/codist/review_rubric.py:459)、[review_rubric.py:608](/F:/codist/src/codist/review_rubric.py:608)，即使同时提供合法 `REQ-136`，仍会报 `E_RUBRIC_EVIDENCE_MISSING`。应改为合法锚点。

2. **P2：`codist-flow` 不满足本次要求的 skill 门禁，已有绿色回执没有覆盖它。**  
   当前文件 **353 行**，缺少“一次只加载一片”；[第 44 行](/F:/codist/skills/codist-flow/SKILL.md:44) 等处含被 doctor 明确禁止的 `"schema": "codist/…"` 示例。  
   [第 245 行](/F:/codist/skills/codist-flow/SKILL.md:245) 的 `codist.ledger append` 也不存在：真实 [parser:39](/F:/codist/src/codist/ledger.py:39) 只有 `rotate/verify/recover`，会先报用法错误，不能得到教程所述拒绝结果。  
   [doctor.py:383](/F:/codist/src/codist/doctor.py:383) 的扫描清单不含 `codist-flow`，所以 `02-skills.real.out`、`03-doctor-skills.real.out` 通过不能证明三份文件全部合规。需修正文档并补足覆盖它的核验。

3. **P2：目标版本测试没有覆盖原故障的关键成功分支。**  
   [test_review_model.py:54](/F:/codist/tests/test_review_model.py:54) 的 rev1 正例没有注册 rev1；旧“最新注册＋1”算法在该夹具里同样得到 `1/baseline`。已注册版本只测试了内容不同的拒绝分支。应补“**已注册 rev1＋同内容工作稿仍声明 rev1**”正例，断言目标 1、无前版、baseline，并核对报告 `input.artifact.rev=1`，防止修复变成对已注册工作稿一律拒绝。

其余核对结果：

- **P2-04 实现路径正确**：[review_model.py:272](/F:/codist/src/codist/review_model.py:272) 统一定位声明版本、标记回落来源；哈希冲突使用 `E_REVIEW_RECORD_STALE`，明确要求先升 revision。[review.py:923](/F:/codist/src/codist/review.py:923) 直接采用本次 axes 的版本。现存 `ReviewAxes` 断言与该逻辑兼容。
- **P2-05/06 教学主体已补齐**：四问题号、题面、字段、固定码和 N4 正反例一致；八问顺序、引用范围、命令解析范围及 compileall 拒绝说明正确。drawing 有 scaffold red/green；flow 有 scaffold red 和后文通用 red/green。
- **P2-07 已修正**：[review skill:21](/F:/codist/skills/codist-review/SKILL.md:21) 正确区分 @2 形状检查、历史记录部分检查与放行依据，说明空集合行为，已删除错误 RUN9 归因。

证据方面，[gates.log](/F:/codist/dispatch/RUN9-P2B/run/gates.log) **7 条非 ANNOTATION 记录的输出文件均存在，SHA-256 全部一致**。保留前三次失败输出、另用 `.real` 文件记录重跑，可以接受；应注明包装错误，不能算通过。文件事实不能证明“由工具写入且始终只追加”，这一限制也见 [DISPATCH-TEMPLATE.md:93](/F:/codist/docs/DISPATCH-TEMPLATE.md:93)。

[全量回执:85](/F:/codist/dispatch/RUN9-P2B/run/04-unittest-all.out:85) 是 **2958 tests、2 failures**：基线输出非 UTF-8，以及未关闭 P2 债阻断里程碑检查。不能称全量通过；现有证据不足以归因为本轮代码回归。

范围方面，未发现 `prd/arch/drawings/ledger` 的近期修改迹象；但 `reviews/P2-DEBT.json` 及其他范围外文件存在同期更新时间。缺少派工前内容快照，不能仅凭 mtime 证明“本轮绝无越界”或“旧断言完全未改”，也不能据此认定该 worker 越界。

**P0=0、P1=0、P2=3、P3=0**