# 独立只读评审（第二轮）：DRW-0003 / T02 的 P1 修复

你是独立评审者，只读。不要修改文件、不要跑写命令。仓库根：`F:\codist`。
第一轮你判“不能收（4 条 P1）”。这一轮只复核修复与有没有新洞，不重开已确认的 L0/L1 结构。

## 修复点（逐条核对）

1. **超时**：`src/codist/closure.py` 的 `_run_command` 现在在 `TimeoutExpired` 分支返回
   `actual_exit=None` + `timeout:true`，由 L1 记缺口。对应测试在 `tests/test_closure_idempotent.py`
   的 `test_timeout_becomes_a_gap_instead_of_a_crash`。
2. **摘要**：`_strip_temp` 保持 seq 75 已冻结的 Windows 路径口径，并补 POSIX 临时路径；
   `_normalize` 仍折叠数字（幂等键），`_normalize_content` 只换已声明易变元数据、保留有效数字，
   结果放进每条 `evidence[]` 的 `content_sha256`（不参与 `evidence_digest`）。M1 的 `check` 复跑
   digest 与 seq 75 不一致的原因已定位为“全量测试输出随用例数漂移”，不是算法回归。
3. **幂等口径**：`confirm` 对已存在 `milestone.closed` 的里程碑按 `milestone_id` 幂等退 0，
   不再用本次 digest 拒绝历史事件；`check`/`confirm --json` 仍报 `event_digest_matches`。
   相关测试 `test_different_evidence_after_close_is_idempotent`。
4. **revision 变异**：T02 的测试已拆开；revision 冻结归 T04 的 `tests/test_milestone_frozen.py`，
   T02 只判证据。
5. **规模**：`DRW-0003` 已升 rev4（seq 76），`ceilings.ratchet_exceptions` 登记
   `src/codist/closure.py` 518 行、owner=supervisor、due=DRW-0005；任务/scope/wiring 未动。

## 请判

- 五条修复是否真的成立，有没有只改测试不改行为、或把拒绝面放宽成“永远退 0”的漏洞；
- `confirm` 按 milestone_id 幂等之后，`check` 是否仍能让人看到 digest 漂移；
- 新增的 `content_sha256` 是否真的能抓住有效数字变化，同时不破坏幂等键；
- rev4 的 ratchet 例外是否满足 R1（owner + 到期日），有没有顺手改了别的合同内容；
- 有没有新 P0/P1（尤其：超时、锁、退出码、证据被跳过的路径）。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收（P0/P1 未清）**。
