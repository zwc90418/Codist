# DRW-0055 / T01 / revision 1 — r3 回执

**结论：P1-2 和 P2 已修；P1-1 未收口。`propose(repair)`：授权在 `src/codist/review.py` 的正式运行阶段循环增加旧配置严格校验，无需改测试或放宽 `reuse` 隔离。**

## P1-1｜同一旧配置对照：生产仍红，补口原型通过

- 复用现有 `reuse-config` 夹具，仅在内存字节快照中删除 `/channels/0/timeout_s`。同一快照、同一 PRD 制品、同一离线成功通道：当前直调 `probe` 成功（`fake-1`）；`HEAD` 通道经正式 `review run --type prd` 退出 2 并报 `E_FIELD_MISSING: /channel/reuse: /channels/0/timeout_s`；当前正式运行退出 0，仍是反例。
- `src/codist/review.py:832` 的正式调用与直调向 `probe` 传同一组参数。若在 `probe` 严拒会破坏共享探针兼容；若在非 `code` `reuse` 读旧文件会违反图纸 C-05 及现有零读盘断言。报告发布钩子晚于报告构建，不能保持基线的校验顺序与拒绝优先级。
- **待授权改法**：在正式运行的 `probe` 成功后、进入非 `code` `reuse` 前，仅对旧布局复用 `config_findings` 严格拒绝；不读复用声明。六行补口只在内存原型实跑：同一快照直调成功、正式退出 2 且原错误路径一致、不进入报告构建；直接 `reuse` 零读盘，合法旧配置及分组 agents 正式运行均退出 0。未写入 `review.py`，不算生产修复。

## P1-2｜同一平铺配置命中同一退避记录

- `src/codist/agents_config.py:247` 只在计算摘要时按旧口径展开仅含 `code` 的组；`resolved.review` 仍按类型路由，等价 `review.code` 配置保持同一摘要。实测 `prd` 缺组返回 `E_FIELD_MISSING`，提示 `review.prd`，零探针。
- 从 `git show HEAD` 在内存加载基线，基线和当前同一平铺配置的 `config_sha256` 均为 `f28232ebd01c1d2fe40317b01d98bb154274cd06de08f36b0d99de54c431e2c4`。
- 基线探针写出 `PRD-9201.6896ee97a867.eaf4f77a424acb97.a1.review.failed.json`。注入时钟从 `2026-11-14T10:00:00+08:00` 推到 `10:01:00+08:00`，两版命中该记录、返回完全相同的 `E_FIELD_OUT_OF_RANGE`，`attempt=1`、`next_due_at=2026-11-14T10:15:00+08:00`，均未调用传输，记录字节不变。

## P2｜AST 与行数

`src/codist/review_channel.py:370` 将两分支的数据断言合到汇合点；旧布局非可选读取成功必返回字典。`len(source.splitlines())` 为 **1402**；`sum(isinstance(node, ast.stmt) for node in ast.walk(ast.parse(source)))` 为 **1940**，递归 `ast.iter_child_nodes` 独立复算一致，均与基线相同。`src/codist/agents_config.py` **387/400** 行。

## 套件与门禁

| 命令或图纸检查 | 实跑结果 |
|---|---|
| `tests.test_worker_contract`（实际模块名） | 182 项，181 通过、1 skip，exit 0 |
| `tests.test_agents_config`、`tests.test_review_channel`、`tests.test_review_run_path` | 54 项通过，exit 0 |
| 图纸原命令 C-01 / C-02 / C-03 / C-04 / C-05 | 5 / 8 / 9 / 20 / 3 项通过，各 exit 0 |
| `drawing check drawings/DRW-0055.md --root . --stage list` | `pass`，exit 0 |
| `arch check arch/ARCH-0001.md` | exit 2，仅原有三条棘轮红和原有预算提示 |

Python 3.12.14，`-X utf8`、`PYTHONPATH=src`；`py` 未登记解释器。原有棘轮红：`channel_adapter.py 450→475`、`supervisor_judge.py 506→706`、`worker.py 457→464`，均为 `E_ARCH_RATCHET_GROWTH`。

## 未动项

仅改两份许可生产文件及本回执。未改测试、PRD、图纸、账本、评审、其他派工文件、督导模块、`channel_adapter.py`、`worker.py`、`review.py` 或项目 agents 配置；未手造 `reviewers.json`，未暂存或提交。
