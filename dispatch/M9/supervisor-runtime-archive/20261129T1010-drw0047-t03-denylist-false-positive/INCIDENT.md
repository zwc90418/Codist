# 事故记录：T03 首轮被判 BLOCK_WORKER_DENYLIST（假阳性）

- 时间：2026-11-29 10:10:32（运行 77315252459549ec88d34860541b2d86，派工 D-76b40da9f6604aadbdda1a5d683cfdd7）
- 结论：不是 worker 写越界。`denylist.json` 的 `changes` 是空数组，`errors` 有 5 条 WinError 5，
  全部指向测试跑快照时留下的 `codist-host-code-*` / `codist-probe-*` 临时目录（codex 沙箱创建的受限 DACL）。
- 机制：`worker._protected` 用 `os.walk(root, onerror=...)` 扫整仓，任何不可读目录都进 errors；
  `_verify` 返回 `bool(changes or errors)`，于是把「扫不动」当违规。
- 处置：把 5 个目录整体移出仓库（`F:\codist-quarantine\archive-77315252459549ec88d34860541b2d86-tmp`），
  复查 `worker._protected` 的 errors 归零；worker 产物（blocked.md、C-01…C-05、评审回执）全部保留。
- 遗留：这是 worker.py 的健壮性缺口（不可读目录应上报为待核查项而非直接判违规）。worker.py 行数
  399/400、不在 T02 写集，本轮不改，登记为收口后观察项。
- 评审本身没问题：`reviews/D-76b40da9f6604aadbdda1a5d683cfdd7.json` = `pass-with-notes`，仅 1 条 P3。
