# 派工基线（督导写，worker 只读）

- 派工时刻：`report.md` / `blocked.md` / `findings.json` / `reviews/` 下本组评审产物均不存在。
- 本组清单：DRW-0013 rev1、DRW-0014 rev1、DRW-0015 rev2、DRW-0016 rev4、DRW-0018 rev3、DRW-0019 rev4。
- 只允许写：`dispatch/DEBT-REVIEW-B/**`、`reviews/DRW-001{3,4,5,6,8,9}.rev{N}.review.json`，以及删除与评审同 rev 的 4 个占位（`DRW-0014.rev1`、`DRW-0015.rev2`、`DRW-0018.rev3`、`DRW-0019.rev4`）。
- 已知现场：PRD 已注册 rev32；`arch/ARCH-0001.md` 正在另一路升 rev18（`revision` 可能已是 18，也可能还是 17——按当时的实际值填 `pins` 并在 `brief` 里注明）。
