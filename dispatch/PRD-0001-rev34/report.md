STATUS: done

# PRD-0001 rev34 收据

REQ-77 的第二判据已改为两条 REQ 的 `source_refs` 锚点集合相同，且都只指向同一个仅由这两条 REQ 引用的非空 AC 集合。PRD 门禁因基线仍冻结在 rev33 而未通过。

## 验证结果

| 实际执行命令 | 退出码 | 结果 |
|---|---:|---|
| `python -m codist.prd check prd/PRD-0001.md` | 2 | 1 条 `E_PRD_BASELINE_PIN`、117 条 `E_AC_UNVERIFIABLE` 阻断，另有 3 条 `E_AC_UNREACHABLE` 警告 |
| `python -m codist.sources check --prd prd/PRD-0001.md` | 0 | 全部章节都有判定 |
| `python -m codist.claims check --prd prd/PRD-0001.md` | 0 | 通过 |
| `python -m unittest tests.test_prd_duplicates` | 1 | 指定的备用模块不存在，报 `ModuleNotFoundError` |
| `python -m unittest tests.test_duplicate_req` | 0 | AC-96 指定的测试入口，2 项通过 |
| `python -m unittest tests.test_artifact_review.PrdOperatorConfirmationTest` | 0 | 2 项通过 |
| `git diff --stat prd/PRD-0001.md` | 0 | 1 个文件，7 行新增、5 行删除 |
| `git diff --check -- prd/PRD-0001.md` | 0 | 通过 |
| `git diff -- prd/PRD-0001.md` | 0 | 完整输出见下方 |

`codist.prd_duplicates` 没有 CLI 入口。现有 `tests.test_duplicate_req` 覆盖文本归一化查重与近似重复告警。本轮新增的 AC 集合判据属于 PRD 文本变更，现有测试不覆盖该判据。Python 命令使用已安装的 Python 3.12.9，并设置 `PYTHONPATH=src`。

只读对照使用同一校验器比较 `HEAD` 的 rev33 与工作树的 rev34。两版在应用冻结基线前的诊断逐项相同。rev33 的基线把 117 条存量验收问题降为警告，rev34 的版本与哈希不匹配，导致这批存量诊断恢复阻断。仍使用原冻结基线。

## 摘要与逐字核对

- `confirmation.digest` 由 `codist.prd_schema.confirmation_hash` 重算，就 `requirements` 与 `acceptance` 的规范化 JSON 计算 SHA-256。rev33 为 `aec1957b3b33f3356aa10b2ff5c40578e099c460d7b8596cc7080b8ae8432fc8`，rev34 为 `b0c30973235d30afaf8b2a4fedc54bf45311c8b16f631bc1789e03a561c2260f`，与落盘值一致。
- `prd_hash` 由 `codist.canonical.prd_hash` 重算，覆盖除 `confirmation` 外的整个机器块。rev33 为 `133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5`，rev34 为 `190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075`。哈希变化来自 `revision` 与 REQ-77 的第二分句。
- PRD 签名保留 `by=operator`，使用指定时间 `2026-11-19T06:00:00+08:00`。`codist/prd@2` 的签名字段允许 `authorization` 与 `digest`，不接受独立的 `capability_ref` 或 `drawing_hash`。授权引用 `operator@2026-11-18T19:05+08:00:REQ-77-clause#prd-rev34` 写入 `authorization`，后接操作员决定原文。
- 在内存中逆转版本记录、REQ-77 第二分句、`revision` 和 `confirmation` 后，文件与 `HEAD` 逐字节一致。总计 152 REQ / 178 AC，其余 151 REQ 与全部 178 AC 逐字不变。

## PRD 完整 Diff

````diff
diff --git a/prd/PRD-0001.md b/prd/PRD-0001.md
index f17697b..c143245 100644
--- a/prd/PRD-0001.md
+++ b/prd/PRD-0001.md
@@ -1,5 +1,7 @@
 # codist：AI 编码施工链的工程管理工具
 
+> 版本记录：**rev34**（2026-11-19）根据操作员 2026-11-18 的决定，只改 REQ-77 的第二分句。结构重复的第二判据改为同一 `source_refs` 锚点集合，且两条 REQ 都只指向同一个仅由这两条 REQ 引用的非空 AC 集合。152 REQ / 178 AC 总数不变，其余 151 REQ 和全部 178 AC 逐字不变。
+>
 > 版本记录：**rev32** 新增 REQ-140…REQ-149（worker 类型闭集与映射、三轴与阶段归工具、生命周期与提交合同、提交门、干跑与图纸激活、agent 通道、三层预算、类型 md 注入、收据契约、权限边界与自评审约束），并在 REQ-03/06/09/19/29/32/44/131/137 各加一句指回（REQ-127 的 300 字上限已满，边界由 REQ-143 单向声明）；验收新增 AC-165…AC-174。来源 `reqdiscuss/codist/2026-11-15-m7-worker.md`（操作员 2026-11-15 口述与 12 条默认确认，第 11 条取消：人类不直接用 CLI 发起）。里程碑重排（M7 worker / M8 督导 / M9 代码评审）由 MILESTONES 升版承担，不在本版。本轮 codex 独立评审（gpt-6-astra，effort=high）的 P1/P2 已回改：干跑与激活拆成 REQ-144/REQ-150，权限边界与自评审拆成 REQ-149/REQ-151，教学门单列 REQ-152；补 dispatch.started 与 dispatch.deferred，讨论阶段 review=not_applicable，code 类型进评审闭集，激活绑 revision 与幂等键，签发顺序与内容哈希绑定写进 REQ-142。验收扩到 AC-178。（rev32-r2）另补：提交状态链归属（REQ-06）、deferred 参与退避（REQ-08）、派发发起角色（REQ-141）、评审 type 匹配（REQ-143）、干跑三轴与落盘归属（REQ-144）、历史边界（REQ-146）、候选判定归属（REQ-149）、教学门适用范围（REQ-152）；AC-168 补 P2 放行/拒绝，新增 AC-178 派发生命周期。（rev32-r3）提交门只关制品类、代码报告归 reviewing 门（REQ-143）；退避档位计数（REQ-08）；干跑不进提交门且补完整成功路径（REQ-144/AC-169）；AC-168 补「申请齐全但督导未接收」拒绝；教学门来源补 #13。其余 139 条需求（除指回句）与 AC-01…AC-164 逐字不变。
 >
 > 版本记录：**rev33**（2026-11-16）零内容改动的重落版：只改 `revision`（32 → 33）与 `confirmation`（`by` 从 `agent` 改为 `operator`，补 `authorization` = 操作员 2026-11-15T23:40+08:00 的夜间授权，督导代签；`at` 更新时间，`digest` 仍是 requirements+acceptance 的 `aec1957b…`）。152 REQ / 178 AC 与其余机器内容与 rev32 逐字相同；`prd_hash` 变化只由 `revision` 引起。目的：守「每个 PRD 版本必须有当版 operator 确认」的机器判据（`tests/test_artifact_review.py::PrdOperatorConfirmationTest`）。独立评审：`reviews/PRD-0001.rev33.review.json`。
@@ -89,7 +91,7 @@ rev20（2026-11-07，已注册 seq177）来自冷启动实验暴露的缺口清
 {
   "schema": "codist/prd@2",
   "prd_id": "PRD-0001",
-  "revision": 33,
+  "revision": 34,
   "title": "codist：AI 编码施工链的工程管理工具",
   "goal": "把需求讨论、PRD、图纸、评审、派工串成一条 append-only 事件账本驱动的可复核施工链，任何遗漏都必须显式暴露而不是静默通过。",
   "requirements": [
@@ -1040,7 +1042,7 @@ rev20（2026-11-07，已注册 seq177）来自冷启动实验暴露的缺口清
     },
     {
       "req_id": "REQ-77",
-      "statement": "同一份 PRD 内不得有结构重复的需求：两条 REQ 的 statement 归一化后相等，或 source_refs 集合相同且验收命令集合相同，即判重复并拒绝注册。近似重复（归一化文本相似度 ≥0.9 且共享至少一个源锚点）不拒绝，但必须写进评审的待处置清单，并在评审记录里给出「合并/保留」结论与依据；没有处置结论不得注册。归一化只做确定性变换（去空白、标点、代码围栏、统一大小写），不引入模型或向量判断。",
+      "statement": "同一份 PRD 内不得有结构重复的需求：两条 REQ 的 statement 归一化后相等，或两条 REQ 的 source_refs 锚点集合相同、且都只指向同一个非空 AC 集合（该 AC 集合只被这两条 REQ 引用），即判重复并拒绝注册。近似重复（归一化文本相似度 ≥0.9 且共享至少一个源锚点）不拒绝，但必须写进评审的待处置清单，并在评审记录里给出「合并/保留」结论与依据；没有处置结论不得注册。归一化只做确定性变换（去空白、标点、代码围栏、统一大小写），不引入模型或向量判断。",
       "origin": "user",
       "source_refs": [
         "codist/2026-11-02-prd-validation#05"
@@ -4915,9 +4917,9 @@ rev20（2026-11-07，已注册 seq177）来自冷启动实验暴露的缺口清
   ],
   "confirmation": {
     "by": "operator",
-    "authorization": "operator@2026-11-15T23:40+08:00:夜间这一轮授权（签各类文档包括 PRD、签图纸/里程碑/架构、按最优方式代决）——PRD rev33 由督导代签",
-    "at": "2026-11-16T02:52:00+08:00",
-    "digest": "aec1957b3b33f3356aa10b2ff5c40578e099c460d7b8596cc7080b8ae8432fc8"
+    "authorization": "operator@2026-11-18T19:05+08:00:REQ-77-clause#prd-rev34:operator 2026-11-18 决定：结构重复的第二判据改为同锚点 + 同一 AC 集合（该集合非空且只被这两条 REQ 引用）",
+    "at": "2026-11-19T06:00:00+08:00",
+    "digest": "b0c30973235d30afaf8b2a4fedc54bf45311c8b16f631bc1789e03a561c2260f"
   }
 }
 ```
````
