# DRW-0023 rev4 / T05：裁定后独立复审

只读审阅，不写工作区、不运行测试套件、不写 Git。返回单个 JSON 对象，不要代码围栏：`{"verdict":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"rule":"...","issue":"...","fix":"..."}],"summary":"..."}`。有 P0/P1/P2 即 fail；没有时 findings 为空。

按 `drawings/DRW-0023.md` 的 T05、`prd/PRD-0001.md` 的 REQ-164 / AC-190、同目录 `prompt.md` 中的 C-04 提供方裁定，以及 `ruling.md` / `ruling-2.md` 审阅。裁定覆盖旧评审对轮次归属的解释。允许的源码差异为 `src/codist/ledger_view.py`、`src/codist/ledger.py`、`src/codist/ledger_shapes.py`（补可选 task_id）和 `tests/test_ledger_view.py`。生产事件写入端、T07 prompt 接线、REQ-165 恢复判定和 M9 高阶投影不归本任务。

逐条复看 `review-r4.json` 的三个发现和回归：模块回收批准重开后滚出；裸任务事实在另一张图收口后识别回退图；无法证实 task 身份的旧派发请求及收尾不进入轮次、失败摘要或基于派发关联的评审状态。重点核查有稳定 task_id 的已落账派发尝试（不是 started 计数）与自审请求各自独立，自审上限只来自有效 agents 配置，旧评审缺 task_id 使当前轮次为 null 而非 0，歧义按 seq 和原因列出。另查只读、排序与生命周期，及 C-01 真红、C-02..C-04、真实 CLI help/两层输出/空 L2 零字节的复跑证据。不要将早期字节数 587/515/518 当作新字段格式下的字节数；验收上限仍是 1KB。
