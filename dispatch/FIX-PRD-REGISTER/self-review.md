**P0：0；P1：0；P2：0。结论：本次只读代码评审可交。**

核查结果：

- **基线语义统一**：[prd.py:186](/F:/codist/src/codist/prd.py:186) 共用原有 `evaluate`，命中降级、新债阻断以及 pin、stale、overdue 分支均保留，register 确实经过此路径。
- **warning 处理正确**：[prd.py:474](/F:/codist/src/codist/prd.py:474) 仅过滤 `severity == "warn"`，其余 finding 均拒绝；成功时返回 warnings。
- **身份检查无漏判**：首次签署由 `check_consistency` 检查签署者闭集，`check_signature_identity` 检查授权；历史重放仍调用 `identity_findings(..., payload=...)`。
- **check 行为保持**：从 diff 看，原校验顺序、基线处理、warning 过滤及 CLI 输出和退出码分支未改变。未进行运行时逐字节对比。
- **注册边界保持**：source 在锁内读取并复用；身份读取不重复加锁；保留 registry 修复所需的原校验路径，revision 冲突、重放及后续注册门禁仍在。
- **t1–t4 覆盖要求**：[新增测试](/F:/codist/tests/test_prd_register_baseline.py:113) 分别验证单条注册事件、新债拒绝、旧 pin 拒绝、完整 findings 列表相等。所有写入均指向临时根，既有测试未放宽或删除。

全程未修改文件、未运行测试套件；当前 `py` 未发现已安装解释器，因此结论基于源码与 diff 审查，不代表测试已通过。未将 rev32/M7 的既存失败计入问题。