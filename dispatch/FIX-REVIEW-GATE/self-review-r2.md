**第一轮 P2 已修复，但仍有 1 个 P2：根外路径未严格 fail-closed。**

- **P2 — 根外路径被替换为仓库内同名路径。** [prd.py:489](F:/codist/src/codist/prd.py:489) 在 `relative_to(root)` 失败时使用 `target.name`；随后 [review_checks.py:1486](F:/codist/src/codist/review_checks.py:1486) 读取的是 `root / target.name`。若仓库内同名文件与快照、报告字节一致，门禁可以通过，即使实际传入的根外文件已在首次读取后被删除或替换。该分支核对了另一个文件，不能保证实际目标的 fail-closed。建议路径越界或解析失败直接返回阻断 finding，不回退 basename，并补同名文件碰撞夹具。

其余复核结果：

1. **快照正确。** `read_source` 使用 `read_bytes().decode("utf-8")`，没有换行转换；重新编码保留 CRLF。BOM 也会保留，但解析器已通过 `E_DOC_BOM` 提前拒绝。提交仍使用这次读取解析出的 `block`。
2. **stale 判据没有分叉。** `prd.py` 只提供快照哈希和长度；报告、快照、当前文件之间的比较仍集中在 `review_checks.gates`。
3. **正常根内路径拒绝有效。** A/B 替换会产生 stale；读取间删除会产生阻断 finding。首次读取时文件不存在会抛出 `OSError`，CLI 捕获，提交不会发生；它并非直接返回 `ok=False`。
4. **三参／四参兼容保持。** 无快照时仍读文件；无 `@2` 报告时仍走 `require_record`，`ReviewGateWiringTest` 的调用链保持。
5. **t6 能锁定原缺陷。** [测试断言](F:/codist/tests/test_prd_register_review_gate.py:296) 同时要求拒绝、`E_REVIEW_RECORD_STALE`、无注册事件和无 REGISTRY；真实 gate 未被 mock。它覆盖原竞争窗口，不覆盖上述路径碰撞。

未修改文件、未运行测试套件。尝试执行只读内存探针时，Python launcher 报无已安装解释器，因此以上结论来自代码和夹具审阅；未独立复跑所列测试证据。

P0=0 P1=0 P2=1 P3=0