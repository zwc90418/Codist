# DRW-0064/T01 根治实施 Batch 0：评审通路与提示词预算裁决

> 时间：2026-12-10T02:34:56+08:00  
> 状态：已获操作员签批，允许执行 Batch 0；不是 T01 受理，不是正式 HostReview。  
> 授权：`operator@2026-12-10T02:34:56+08:00:t01-root-convergence-implementation-and-supervision#DRW-0064/T01`

## 结论

先执行最小、独立的评审提示词链接化，避免后续全写入口根治产生更大累计 diff 时再次触发 1 MiB 输入上限。本批只改 `src/codist/review_lenses.py` 与 `tests/test_review_lenses.py`，不进入任何账本写入口迁移。

## 实测预算

- 当前 30 路径累计包：`dispatch/DRW-0064/T01/code-bundle.json`，SHA-256 `16d25989625675b05ffdba8d23f13684d36a632c41f9bbd8c0d3ea856b3fb599`。
- 当前真实 baseline prompt：**1,000,989 字符 / 1,004,979 UTF-8 字节**，距 1,048,576 字符上限仅 47,587。
- 其中 diff：**954,685 字符 / 957,343 字节**，占 prompt 的 95% 以上。
- 仅把该大型 baseline diff 替换为仓库相对路径、SHA-256、bytes 与读取说明后，估算 prompt 降至约 **6,192 字符**；完整 diff 仍留在 `ReviewLenses.context` 与持久化 materials 中供机器评测和报告绑定。

测量脚本与结果：`run/prompt_budget_probe.py`；该脚本是督导取证脚本，不是生产代码。

## 唯一实现范围

1. 仅当 `mode == baseline` 且 diff UTF-8 字节数 **> 65,536** 时，把发送给模型的 `context["diff"]` 替换为：
   - `path`：`code_facts.diff_path` 的仓库相对 POSIX 路径；
   - `sha256`：完整 diff 字节的 SHA-256；
   - `bytes_len`：完整 diff 字节数；
   - 明确要求 reviewer 读取该文件并核验哈希，不得仅凭链接名判断。
2. 小型 baseline 与 delta 的 prompt 行为逐字不变。
3. `ReviewLenses.context` 原始 diff 不被修改；`evaluate()`、`_added_lines`、delta 行号规则、持久化 sources、code-bundle/materials、报告绑定与 finding 码全部不变。
4. 提示词可指向 `dispatch/DRW-0064/T01/review-brief.md`，但不得改变评审标准、覆盖要求、结论判定或独立性要求。
5. 不得修改 `review_channel.py`、`review_report.py`、`.codist/agents.json` 或其它评审逻辑；不得为压缩而引入跨模块回调、动态 import 或新的耦合。

## 写集与预算

- 允许：`src/codist/review_lenses.py`、`tests/test_review_lenses.py`。
- 禁止：其余所有生产/测试路径，以及 `ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`dispatch/**`、`run/**`、`.codist/**`、`.git/**`。
- `review_lenses.py` 当前 398 行，硬上限 400 行；不得分号压缩、删注释、删既有断言、加 skip/expectedFailure 或放宽校验器。
- 测试文件不得删除或弱化既有断言；优先在既有测试类中增加边界用例。

## 必须证明

1. 大型 baseline：prompt 不含完整 diff 正文，但含精确 path/SHA-256/bytes 与 brief 链接；`context["diff"]` 仍为完整原文。
2. 65,536 字节边界：等于阈值不链接，大于阈值才链接。
3. 小型 baseline 与 delta：prompt 行为不变，delta 仍含完整 diff。
4. `evaluate()` 对完整上下文工作，旧有拒绝/接受判据不漂移。
5. `tests.test_review_lenses` 全量通过；`arch check`、`arch_ratchet check`、`rules check`、`git diff --check` 通过。
6. 实际写集严格为两文件；受保护对象零漂移；不写 Git。

## 提交与后续

 worker 完成后由督导独立复核。只对上述两文件做一次精确本地提交，使官方 HostReview 的 HEAD 快照包含链接化实现；不得暂存其它 WIP，不 push、不更新 PR #6。随后重新测量真实 prompt，低于上限且两通道可读后才进入 Batch 1。

本批不关闭 F-01–F-04，不申请 C-01 豁免，不正式验收 T01，不启动 T02。
