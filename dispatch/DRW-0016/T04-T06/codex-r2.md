结论：本轮限定范围内，r1 的 P3-1 两点均已修复，未发现 P0/P1/P2。全程只读，未运行测试、未使用 Git。

1. **修复有效**：stale-pin [docstring](/F:/codist/tests/milestones/check/stale_pin/probe.py:125) 已准确说明重建账本并补产物、REGISTRY、ARCH；ghost 两条负例均直接检查未筛选的 `findings[0]["code"]`。当前断言未见变宽或空断言，三个探针均未发现 `skipTest`、`assertTrue(True)`。

2. **入口、退出码、首条码均保留**：
   - [no-src](/F:/codist/tests/drawing/check_file/no_src/probe.py:198)：真实 CLI，exit 2，首条 `E_STEP_CMD_UNRESOLVED`。
   - [ghost](/F:/codist/tests/drawing_selfproof/check_selfproof/ghost/probe.py:118)：两条负例调用真实 `check_selfproof`，首条 `E_ARTIFACT_UNPRODUCED`；CLI 仍断言 exit 2、目标码恰好一条。
   - [stale-pin](/F:/codist/tests/milestones/check/stale_pin/probe.py:110)：真实 CLI，exit 2；stdout 首码 `E_MS_PRD_MISMATCH`，坏账本 stderr 首码 `E_SEGMENT_TAMPERED`。

3. **证据一致**：重新计算完整 SHA256，`04b`、`02b` 输出均与各自 `gates.log` 一致；日志均记录 exit=0，输出均为 4 tests / OK。旧 `04`、`02` 行仍存在，旧输出哈希也匹配，且有 ANNOTATION 说明替代关系。缺少历史基线，不能证明旧行历史上从未被改写。

4. **修改范围的限制**：本次复审未写任何文件；未使用 Git、没有历史快照，无法独立确认本轮此前未修改 `src/` 或其他既有测试，也无法逐字证明相对 r1 只有所述改动。

P0=0 P1=0 P2=0