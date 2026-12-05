# DRW-0024/T03 独立自评审，第一轮

只读，不运行测试套件，不写文件、不改源码、不写 Git 或账本。评审结论写到最后一条消息，由启动器落盘。只评审 T03 允许写集中的代码和测试，不评审其它工作区改动。

先读 `drawings/DRW-0024.md` 的 T03、`prd/PRD-0001.md` 的 AC-184，以及 `dispatch/DRW-0024/T03/ruling-1.md`、`ruling-2.md`；对照 `src/codist/arch_rubric.py`、`src/codist/review_rubric.py`、`src/codist/review_checks.py`、`src/codist/review_record_gate.py`、`tests/test_arch_rubric.py` 和 `tests/fixtures/arch-history-45.json`。可读取 C-01 红测与验证日志。重点核对：五条事实只读结构化 ARCH 栏；P1 模块/设计点证据与防凭假设升级；反例门槛与双线合成；注册拒绝缺栏；原字节 path+SHA-256 同次读取、47+2 回放；配额与写集。`related-initial.out` 的旧注册正例夹具未作答：请区分本任务应修与写集外夹具迁移；不得建议对非清单报告加豁免。

返回 JSON 对象：`{"conclusion":"pass|pass-with-notes|fail","findings":[{"severity":"P0|P1|P2|P3","path":"相对路径","line":1,"message":"可复核的问题、证据与最小修复"}],"summary":"结论"}`。只报告有具体证据的问题，不重复图纸要求。
