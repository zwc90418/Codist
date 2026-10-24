# 第 12 轮 codex 审查（T07 R2 修后验收，只读）

> 摘录 codex 最终答复；日志全文在仓库外 `codist-dryrun/review-round12-codex.log`。

**不能收：1 条 p1，1 条 p3；无 p2。**

1. **p1：第二张处置表可掩盖未处置缺口。**  
   [drawing_relations.py:300](/F:/codist/src/codist/drawing_relations.py:300) 在解析第一张表后立即返回，后续同号 `open` 行被忽略，绕过 F2 的“任一行未处置即报”。

   最小反例（revision 1、匹配的仓库图）：

   ```markdown
   rev1
   ## 缺口
   1. x
   ## 处置
   | # | 处置 |
   |---|---|
   | 1 | 已处置 |

   | # | 处置 |
   |---|---|
   | 1 | open |
   ```

   实测 `check_relations` 返回 `[]`；交换两张表顺序才报错。把同形记录放进内存中的真图 DRW-0002 干跑记录，full 校验加 `require_checks` 同样返回 `[]`。建议汇总所有处置表后统一从严判断，并覆盖两种顺序。

2. **p3：收据仍残留作废口径。**  
   [receipt.md:71](/F:/codist/dispatch/DRW-0002/T07/receipt.md:71)、[receipt.md:103](/F:/codist/dispatch/DRW-0002/T07/receipt.md:103) 仍写“最后处置行覆盖”。最小反例是同表先 `open`、后“已处置”：现在实现会报错，与这两处描述相反。建议删除旧说法，统一为从严判定；[第 16 行](/F:/codist/dispatch/DRW-0002/T07/receipt.md:16) 的测试数也应从 24 更新为 31。

其余核验结果：

- F1、F3 及 F2 指定的三个原始反例均符合裁决；hash 前八位仍有效。
- T01 测试仅增加授权的一行，期望及 `minimal_drawing` 未动；本轮四个改动文件均获授权。
- 两图、`require_checks`、C-03…C-05 首码及进度派生，经校验函数只读复核均符合预期。
- `ledger verify --full`、`portability check --all`、`doctor` 直接运行均为 0。
- 模块 398 行；`scope_drift` 仅报授权的 T01 测试第 304 行，排除后零条。
- C-01 用内存夹具运行 **31/31 通过**；C-06 的 **21 条纯校验通过**。严格只读限制下，完整 C-06 和全量未复跑；全量仅确认收集到 **733 条**。

全程未修改文件、未联网、未提交 Git。

不能收；p1 清单：第二张处置表中的同号未处置行被静默忽略。
tokens used
98,173
**不能收：1 条 p1，1 条 p3；无 p2。**

1. **p1：第二张处置表可掩盖未处置缺口。**  
   [drawing_relations.py:300](/F:/codist/src/codist/drawing_relations.py:300) 在解析第一张表后立即返回，后续同号 `open` 行被忽略，绕过 F2 的“任一行未处置即报”。

   最小反例（revision 1、匹配的仓库图）：

   ```markdown
   rev1
   ## 缺口
   1. x
   ## 处置
   | # | 处置 |
   |---|---|
   | 1 | 已处置 |

   | # | 处置 |
   |---|---|
   | 1 | open |
   ```

   实测 `check_relations` 返回 `[]`；交换两张表顺序才报错。把同形记录放进内存中的真图 DRW-0002 干跑记录，full 校验加 `require_checks` 同样返回 `[]`。建议汇总所有处置表后统一从严判断，并覆盖两种顺序。

2. **p3：收据仍残留作废口径。**  
   [receipt.md:71](/F:/codist/dispatch/DRW-0002/T07/receipt.md:71)、[receipt.md:103](/F:/codist/dispatch/DRW-0002/T07/receipt.md:103) 仍写“最后处置行覆盖”。最小反例是同表先 `open`、后“已处置”：现在实现会报错，与这两处描述相反。建议删除旧说法，统一为从严判定；[第 16 行](/F:/codist/dispatch/DRW-0002/T07/receipt.md:16) 的测试数也应从 24 更新为 31。

其余核验结果：

- F1、F3 及 F2 指定的三个原始反例均符合裁决；hash 前八位仍有效。
- T01 测试仅增加授权的一行，期望及 `minimal_drawing` 未动；本轮四个改动文件均获授权。
- 两图、`require_checks`、C-03…C-05 首码及进度派生，经校验函数只读复核均符合预期。
- `ledger verify --full`、`portability check --all`、`doctor` 直接运行均为 0。
- 模块 398 行；`scope_drift` 仅报授权的 T01 测试第 304 行，排除后零条。
- C-01 用内存夹具运行 **31/31 通过**；C-06 的 **21 条纯校验通过**。严格只读限制下，完整 C-06 和全量未复跑；全量仅确认收集到 **733 条**。

全程未修改文件、未联网、未提交 Git。

不能收；p1 清单：第二张处置表中的同号未处置行被静默忽略。
