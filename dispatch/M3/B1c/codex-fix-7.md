P0=0 / P1=1 / P2=0

1. **P1：四条 keep 仍以 AC 的局部判据代替整条 REQ 的业务原子性，原问题未完全修复。**

   对照已注册 PRD 机器块，四条均包含其他可独立失败的义务：

   | REQ | keep 理由遗漏的义务 |
   |---|---|
   | [REQ-13](F:/codist/prd/PRD-0001.md:245) | 除未确认不得开 pass 3，还要求校验 finding 的 rule 属于已确认清单；通过前者仍可能违反后者。 |
   | [REQ-22](F:/codist/prd/PRD-0001.md:365) | 正文要求图级字段、milestone 格式及仅在 scope 内判覆盖；“自检只读”不能证明这些义务不可拆。 |
   | [REQ-27](F:/codist/prd/PRD-0001.md:430) | 另有规模高水位、越线例外、授权范围和集成任务数量约束；携带 capability_ref 不保证这些要求成立。 |
   | [REQ-43](F:/codist/prd/PRD-0001.md:632) | 另有入口创建唯一、模块可达、authority 接线覆盖，均独立于入口依赖顺序。 |

   **可复核证据：**实跑 [关系检查反例](F:/codist/tests/test_drawing_relations.py:88)，三个夹具分别只返回 `E_STEP_USES_LATER_ENTRYPOINT`、`E_ENTRY_CREATED_TWICE`、`E_MODULE_UNREACHABLE`，对应三项测试全部通过，直接证明 REQ-43 存在独立失败面。

   [测试固定四条 keep](F:/codist/tests/test_review_record.py:126) 因而锁定了错误结论。应按完整 `statement` 重判这四条、补齐遗漏义务的拆分理由，并同步修正测试及 Markdown 投影。

已核，证据在 [评审记录](F:/codist/reviews/PRD-0001.rev17.review.json:1601) 与 [原子性测试](F:/codist/tests/test_review_record.py:90)：当前确为 **82 split / 4 keep**，REQ-88 仍为 split；基线通过，内存中逐条执行 **4 次 keep→split、4 次保留 AC 引用与签名但将业务理由模板化、82 次 split→keep**，90 次均触发断言失败。全程未改文件。