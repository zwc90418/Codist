# DRW-0065/T01 · propose_pending 裁决 r6

结论：P1 采用“先修”，已重建洁净累计包；三项 P2 采用“记录后继续”。批准一次有界续派重新自审；不是 accept。

## 已核验事实

- wake packet SHA-256 `4cf37a6382ecea20d2fc011cf5ecdb5d44d11e56e53d22f5f5a78a66cf2fcb69`，trigger=`propose_pending`，proposal=`terminal:37255f82ab74ee9312dea7f627dc624aadcdc7f3324d86d964b587428c1a7f44`。
- dispatch `D-44fc6f054ab24ba8a82d3a4f7b5d6b3c` / run `0c25d95c599245178b68cac799356c3a` 已结束于 seq 2057；17 个注册门禁全达预期，denylist 零改动。
- 原生 Codex 第 1 轮自审成功落盘 `reviews/D-44fc6f054ab24ba8a82d3a4f7b5d6b3c.json`，SHA-256 `3b8f39d33fe83a8c7938485255b31661ab551e495cd19c159f098110ebc8aea9`，官方 `review check` 通过。
- 报告结论 fail：T01 声明三文件 P0/P1=0，AC-238/c1–c5 全通过；唯一 P1 为 F-01，累计包混入 30 个前置阶段禁写路径。

## P1 处置：先修

- 根因是首轮累计包在 `7b47672d` 同步提交前后拍摄基线，将 29 个 `.tmp/**` 与 1 个 `dispatch/M10/**` 作为 T01 新增改动；还会让 `_verify_red_evidence` 的最小实现 mtime 早于红收据。
- 原包/diff 已保留到 `run/drw0065-t01-bundle-archive/`，未删除或改写历史证据。
- 按当前 HEAD 字节，使用官方 `supervisor_bundle._format_file_diff` 与 `code_bundle.build_bundle/verify_bundle` 重建：
  - 新 bundle SHA-256 `91fb3d465e640ec25323f63593d35cf7afa01e182a938884e1e90a2ecf80d097`，1047 字节。
  - 新 diff SHA-256 `0965b281fdc310d03544b6a9a4cbce673858bc69a4221df2c1001181ba2aa49d`，16103 字节。
  - `changed=declared=` 三份 T01 文件，`undeclared=[]`；diff 仅三个 `+++ b/` 路径。
- 红收据 `C-01.out` mtime 仍早于两份实现文件的最小 mtime；T01 三文件字节未变。

## P2 处置：记录后继续

- F-32：claims 重检修法丢失原 `--strict/--json`，且可能错误转发 `--project`。
- F-33：`init --claims` 修法未绑定路径值，前导 `-` 路径可能被 argparse 解析为选项。
- F-34：历史首钉恢复脚本把事后快照同时作 before/after，零写证据未验证。
- 三项均为非阻断 P2；为保持累计包三文件冻结、避免再次触发快照漂移，本轮不改代码，已以 B65/TODO 落 owner 与到期条件。不得声称已修复。

## 裁决与边界

- `proposal_decision=continue`。
- 保留洁净累计包与原始红/绿收据；下一次官方派工在锁内绑定新包，由原生 Codex 重新完成宿主自审。
- 裁决落账后必须在最新 ledger head 重新暂存新累计包；暂存后不再修改任何工作区文件，直至 dispatch 消费。
- 不 accept、不写 Git、不合并 PR #3；若再次失败，按确切证据停机，不盲目重派。
