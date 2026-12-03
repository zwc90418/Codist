**#2 已通过，#3 仍红。** #3 越过了 #2，随后在第 1906 行直接调用冻结的 #6，触发其原有的 `upstream_materials` 预检失败。文档套件共 38 项、4 失败、0 错误，其中三项冻结失败与基线逐行一致。 [调用点](F:/codist/tests/test_doc_review_run.py:1906)

删除 M3 后，仍留在候选 PRD 且未改派的 REQ-03 会同时进入 `gaps` 和 `blocking`。同退与改派两例均无缺口。`doc_facts` 通过零 I/O 的 AST 复查。夹具额外接回了裁定表遗漏的 `_slice_spans` 调用，原断言和预期值全部保留。 [施工报告](F:/codist/dispatch/DRW-0056/T02/report-r38.md)

`git diff --check` 通过。M6 的 66 项有 3 失败，五组关联回归的 93 项有 15 失败、3 错误。Windows 文件操作受限，改前复跑的失败和错误名单完全一致。 [阻塞记录](F:/codist/dispatch/DRW-0056/T02/blocked-r38.md)