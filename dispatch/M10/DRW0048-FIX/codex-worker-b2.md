**B2 已阻塞：`DRW-0048` 的 rev1 是未注册草案，不能直接升 rev2。**

注册表和已验证账本都没有这张图的注册记录。rev2 试稿的 `drawing check --stage list` 退出 `2`，除预期的 PRD 评审门外，还报 `E_REVISION_NOT_MONOTONIC /revision` 和 `E_ALIGNMENT_REQUIRED /revision`。重签干跑或补占位都不能解除这两项阻塞。

已撤回本轮试稿，只更新了 `dispatch/DRW-0048/repair-blocked.md:19`。未写实现、未注册、未自评审，也未执行 Git 写操作。

**建议督导授权按首次注册候选 rev1 继续修，并裁定 `AC-227/c2` 中仍写在 PRD rev50 里的 REQ-184 联动验收。**