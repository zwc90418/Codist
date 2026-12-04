# B32 独立调查：零改动受管派工如何合法采纳宿主累计 bundle

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-b32.md`。报告用中文，结论先行，附 file:line 与可复核命令/事实。

## 背景与已核事实

- T02 代码已通过累计正式 @2：`reviews/DRW-0059.T02.cumulative-r2.json`，SHA-256 `fb9d8fb8508c5ca1c7565872d3216eeb8a4ce4b742aa24c058400b4d3518c48d`，结论 pass-with-notes；F-01/F-02 resolved，F-03/F-04 是已批准范围披露。
- 宿主按 HEAD=`e1119a0f177d05a855ef3e4fa209559b1bd63835` 发布当前五文件累计 bundle：`dispatch/DRW-0059/T02/code-bundle.json`，SHA-256 `0e664055a3d9263dff9e9c2ae902f44b0349798701ed25114c0c15e09ca46152`；publication 记录 `dispatch/DRW-0059/T02/run/host-cumulative-publish-r2.json`。
- 为走官方验收生命周期，督导派了一次不改代码的证据收尾轮 `D-f1e67c04e7824004ac8f09c496f8670c` / run `5f3c01c169964e5c86f1ca3646e97690`。worker 门禁全绿、五文件哈希未变，但宿主复审返回 `E_FIELD_OUT_OF_RANGE: no real workspace changes since round baseline`，回执 `dispatch/DRW-0059/T02/review-result-1.json`，终态 propose_pending。该提案已被督导拒绝（seq 1744），主督导停止。
- 这不是代码回归，而是 B32：受管 BundleProducer 在 dispatch 开始时从当前脏工作树拍基线；零改动收尾轮无法生成真实 delta，也不能把宿主已发布的累计 bundle 当成本轮受审材料。

## 调查任务

1. 读 `src/codist/supervisor_bundle.py`、`src/codist/supervisor_bundle_state.py`、`src/codist/review_channel.py`、`src/codist/worker.py` 与相关测试，定位零改动拒绝的精确条件、first-binding/admission/round claim/receipt 的安全边界。
2. 判断最小根治形态：受管派工在“工作树零改动但已有同任务宿主累计 bundle”时，怎样合法采纳该 bundle，同时不破坏：材料键含基线/快照/diff/drawing pin/gate inputs；旧报告 stale 判定；同请求幂等；未知轮次不自动重跑；worker 自动 receipt 与 bridge receipt 仍由真实工具生成。
3. 比较至少两个方案：
   - A：BundleProducer 支持显式“宿主累计包采纳”路径（说明谁有权调用、需要哪些签名/准入记录、如何防跨派发/跨任务误用）。
   - B：证据收尾轮改为普通 repair/amend 任务，产生真实且必要的 delta（说明是否只是规避 B32、是否会污染 T02 范围）。
   - 如有更优 C，给出。
4. 明确修复落点与写集：是否可只改 `supervisor_bundle.py` + `tests/test_supervisor_bundle.py`；是否必须改 `supervisor_bundle_state.py` 或图纸。不要提出手工伪造 worker receipt、bridge receipt 或 `task.*` 事件的方案。
5. 给出可执行的最小测试矩阵（正例：同任务零改动采纳累计包；反例：跨任务、跨派发身份不符、bundle 字节漂移、gate/drawing pin 漂移、重复请求、未知轮次），以及推荐方案的风险/代价。

## 输出格式

- `结论`：推荐 A/B/C 与一句话理由。
- `事实链`：file:line + 当前失败回执字段。
- `方案对比`：表格，≤两屏。
- `最小修复设计`：函数/记录/调用顺序。
- `测试矩阵`。
- ` go/no-go`：修完后能否恢复官方 T02 证据收尾与验收。
