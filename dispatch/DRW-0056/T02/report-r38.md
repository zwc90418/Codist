STATUS: partial

# DRW-0056/T02 R38 施工报告

#2 全绿，#3 越过 #2 后因直接调用冻结的 #6 仍红，三处冻结失败的名称、顺序和断言原样保留。全套 38 项、4 失败、0 错误。 [文档套件](../../../run/r38/03-doc.out) · [阻塞记录](blocked-r38.md)

## #2 孤儿 REQ 判定

被删里程碑原属的 REQ 若仍在候选 PRD、且候选计划未重新归属，必须成为阻断缺口并使 `provable=False`。同退或有效改派时，该 REQ 不产生孤儿缺口。

从已验基线计划读取 `requirement_milestone`，按原属里程碑是否在 `removed` 内取得原属 REQ 集。与候选 PRD 的 REQ 取交集，再扣除候选计划 `requirement_milestone` 的键。按 REQ 排序生成缺口，沿既有返回路径将每条同时写入 `gaps` 与 `blocking`，由 `extra` 将 `provable` 置为 `False`。同一基线映射仍用于计算受影响图纸。 [基线映射](../../../src/codist/doc_facts.py#L264) · [孤儿计算](../../../src/codist/doc_facts.py#L301) · [结果汇总](../../../src/codist/doc_facts.py#L310)

| 用例 | 纯内存复算 |
| --- | --- |
| 删 M3，REQ-03 留在候选 PRD 且未改派 | `provable=False`，`gaps`、`blocking` 各 1 条，均点名 REQ-03。 |
| M3 与 REQ-03 同退 | `provable=True`，两个缺口列表均为空，只影响 DRW-0003。 |
| 删 M3，REQ-03 有效改派到 M2 | `provable=True`，两个缺口列表均为空。 |

#2 完整测试通过，覆盖悬空 `after`、重复 ID 及纯删除只影响 DRW-0003 的原断言。 [三场景探针](../../../run/r38/08-audit.out) · [原断言](../../../tests/test_doc_review_run.py#L2620)

## 夹具入口接回

以下旧行号取开工版本，新行号取本轮交付版本。

| 旧行 → 新行 | 接法与原断言 |
| --- | --- |
| 2650 → 2651–2663 | `doc_facts.milestone_delta_facts` 接收同一操作中已核摘要的确认计划、已核 pin 的候选与基线 PRD、已验图纸。重复 ID 的候选仍来自原始反例，保留入口拒绝、`provable=False` 及 `gaps`、`blocking` 均须报告重复 ID 与悬空依赖的断言。 |
| 2658 → 2671 | `review_checks.item_digests` 仍断言草案摘要等于确认投影摘要。 |
| 2659 → 2672 | 同一公开入口，仍断言修改 title 后 REQ-01 的摘要不同。 |
| 2929 → 2945，2930 → 2946 | `doc_delta.hop_objects_status` 接收含 `rev`、`block`、`pin_map`、`upstream`、`tinfo` 的节点，`kind` 为 `milestones`。沿用核验输入和原文索引，跨围栏反例仍为 `changed`，正例仍为 `ok`。 |
| 3145 → 3163，3146 → 3164 | 同一逐跳入口。等价转义造成的原文字节变化仍为 `changed`，缺少中间原文仍为 `unverifiable`。 |
| 3661 → 3681 | 同一逐跳入口。保留原四个标签、测试输入与 `exp_st`，等价转义及非 BMP 字节变化仍为 `changed`，相同 U+2029 原文仍为 `ok`。 |
| 4067 → 4089，4068 → 4090 | 同一逐跳入口。原 256、512、1024 三档及 `ok`、`changed` 两方向都保留。 |

第一轮运行还发现裁定表之外的旧入口 `review_checks._slice_spans`。第二轮将旧 3642–3645 行接到函数现址 `doc_materials._slice_spans`。原六种非法形状的 `({}, ({}, {}), False)` 及三种合法形状的真值断言全部保留。AST 对照核实三个涉及接线的方法共保留 404 个 `unittest` 断言，预期相同，#3 和三个冻结方法的 AST 完全相同。 [新调用点](../../../tests/test_doc_review_run.py#L3660) · [第一轮输出](../../../run/r38/02-target.out) · [AST 对照](../../../run/r38/08-audit.out)

## 验证

使用合同指定的解释器、`TEMP`、`TMP` 和 `PYTHONPATH`。五组关联回归为 `tests.test_review_channel`、`tests.test_review_run_path`、`tests.test_milestones`、`tests.test_review_model`、`tests.test_milestones_confirm`。

| 检查 | 退出码与结果 | 原始输出 SHA-256 |
| --- | --- | --- |
| 改前 `tests.test_doc_review_run` | 1。38 项、5 失败、0 错误。#2 和 #3 命中同一个孤儿断言。 [输出](../../../run/r38/01-red.out) | `2695f6bbf88d781c390d9eff4ef03a38a9eae9fd698738cf5f6ba5ad1f004946` |
| 第一轮定向 #2、#3 | 1。两个方法越过原断言后，均因 #2 下游旧 `_slice_spans` 路径报错。 [输出](../../../run/r38/02-target.out) | `34f0821e5b58933d11d4bc18f37949cf14a0000ed30c4c0ff830eb9ee3fc6e1b` |
| 第二轮 `tests.test_doc_review_run` | 1。38 项、4 失败、0 错误。冻结三项与基线逐行一致，另有 #3 调用 #6 的失败。 [输出](../../../run/r38/03-doc.out) | `982388fe0428c78cc0877b235357bf3a760f1230d0c0865a7f7aa1f37511ef98` |
| `tests.test_m6_review` | 1。66 项、3 失败、0 错误。 [输出](../../../run/r38/04-m6.out) | `2590a20959dac09d55cd63b6fdffcb72614a34e9c9c874cddacb507a6eee0a5c` |
| 五组关联回归 | 1。93 项、15 失败、3 错误。 [输出](../../../run/r38/05-regression.out) | `bc6bc3cc81727260acf49cbb7a8c7d785ad91aac78f0fc54dcc7a5b3cd2d1cec` |
| `git diff --check -- src/codist tests` | 0。额外检查了未跟踪 `doc_facts.py` 的新增行，无尾随空白。 [输出](../../../run/r38/06-diff-check.out) | `a882d02875de699682c4a60e0bc17b79c21b8cee7db18fb187ae84048ef5a7bf` |
| 反例与 AST 对照 | 0。三个场景、零 I/O、原断言及冻结名单均已核对。 [输出](../../../run/r38/08-audit.out) | `024c8c06430ea541dc47650be96975ad51ee9d3a30df1f71e5358e6ab20a5ff3` |

M6 和五组关联回归均受 Windows 硬链接、原子替换或 junction 权限限制。另起进程载入改前 `doc_facts` 复跑，逐项确认失败与错误名单、顺序及计数相同。 [基线对照](../../../run/r38/07-regression-comparison.out)

## 事实层与写集

对 `doc_facts` 整模块复读 AST。导入树与改前相同，无读盘、`Path`、账本或取数能力参数，无指向快照或评审编排层的反向依赖。 [AST 输出](../../../run/r38/08-audit.out)

本轮未改账本、图纸、ARCH 或 `reviews/`，未运行 `codist.arch register`，未提交 Git，未改 0058/0059 及其在途文件。测试变更仅是 §3 三类入口及上述补发现的 `_slice_spans` 调用接线，原断言及其预期全部保留。
