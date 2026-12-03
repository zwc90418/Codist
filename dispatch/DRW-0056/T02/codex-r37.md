R37 未达收口。#1、#4、#5 全方法通过。文档套件共 38 项，5 失败、0 错误，冻结的三项与基线逐行一致。

- #3 的前驱链断言已通过，随后直接调用冻结的 #2 并在同一断言失败。
- #6 的历史重放和摘要计数已通过，普通两版、多跳三版均各算一次。末尾 ARCH 夹具缺 `upstream_materials`，在到达 `/coverage/lines` 前被拒。内存探针补齐绑定后命中原断言，正式夹具保持原样。

`git diff --check` 通过。M6 和五组关联回归的失败与改动前完全一致，仍受 Windows 硬链接和 junction 权限阻塞。所有断言均保留，未改账本、图纸、ARCH、`reviews/` 或 0058/0059 文件，未提交 Git。

[施工报告](F:/codist/dispatch/DRW-0056/T02/report-r37.md) · [阻塞记录](F:/codist/dispatch/DRW-0056/T02/blocked-r37.md)