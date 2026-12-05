# DRW-0056/T02 · R49 复审（**有界判据**：F1–F10）

只读评审。不要修改文件、不要跑测试套件、不要写 Git、不要操作账本。允许 `git show`、读文件、用纯内存输入调用函数。

## 对象

`git diff aae864a0..4c06d3d9 -- src/codist tests`（R44 全量 → R49）。当前工作树即该状态。
上一轮 `astra-r47.md`（P1=10）；督导裁定 `adjudication-r48.md`；调查 `investigation-r48.md`；
本轮报告 `report-r49.md`；证据 `run/r49/01`–`06`、`10`–`18`。

## 判据（本轮**只按这一份**判，不再用开放式“还能先签发吗”）

**签发前必拦闭集 `F1`–`F9`**（缺 `.raw` 时也必须零签发、零读 `.raw`）：

| 编号 | 必成立事实 | 归属 |
|---|---|---|
| F1 | 主报告过 `review_schema.validate_report`；`report.input.rubric == RUBRIC` | schema + 签发器单点消费 |
| F2 | 宿主 `exec_sha256`、作者通道、首读 `receipt/exec` 摘要·长度·schema 匹配 | 签发器 |
| F3 | 三方 `artifact` 六字段、`type/mode/stage`、`conclusion == verdict`、`independence_declared is declared`、显式 `raw` 可解析 | 签发器 + 重放适配 |
| F4 | 协议常量；`(exits, reviewers, prior_source, content_shards)` 经 `canonical_bytes` 严格相等；`prior_source` 的 `1 <= artifact_rev < rev` + 成员资格 + 双 hex64 | 签发器 |
| F5 | `receipt/exec/snapshot/facts_file/answers/shards` 路径精确落在**本版** `evidence_root(identity)`，JSON `bytes_len >= 2` | 生产命名 + 签发器 |
| F6 | `content_shards` 连续覆盖 `[0, bytes_len)`；行号正整数单调；单片整件时 `sha256 == artifact.sha256` | `doc_delta.check_content_shards` 共用 |
| F7 | 每片唯一真实只读成功退出；`exits[*].ok` 严格布尔；`attempt_count == len(exits)`；`reviewer.channel` 与末片证明 `canonical_bytes` 相等且对作者独立 | 签发器 |
| F8 | 权威 pins（投影 ∪ 已验注册事件）、`upstream_materials`、`materials`、`upstream_lines` 一致 | 签发器 + 重放 |
| F9 | `evidence_shards` 清单字段与计数求和、`summary`、`doc_receipt.{covered_count,missing_count}` 自洽 | 共用形状校验 |
| F10 | `read_prior_bytes` 单次冻结；只 `FileNotFoundError/KeyError` 记缺件，其余异常/错字节阻断 | 重放读边界 |

**收敛红线**：不在 `F1`–`F9` 内的字段（需读 `.raw`/`facts`/`shards`/`answers`/`prior_chain` 才能核的内容，
以及 `brief`/`note`/失败诊断文案等非授权字段），只要**篡改后 `verify_document_receipt` 与注册门不返回
`ok=True`/`pass`**，且**历史缺 `.raw` 时 `inherited` 恒为空集**，即判合规，**不得**以“读 `.raw` 前就能推知”定 P0/P1。
`inherited` 只对权威 `scope` 内项目生效；ARCH 对称差 `scope` 之外的未变项**不要求**写继承记录（`adjudication-r48.md` §1，已裁定）。

## 三件要做的

**Q1 — F1–F10 逐条打勾。** 每条给“实现位置 `file:line` + 你构造的反例是否被拦 + 拦在签发前还是读后”。
有一条不达标就是 P1。请**自己构造反例**（可用纯内存输入调用签发器/读取函数），不要只读代码。

**Q2 — 上一轮 8 条功能性反例是否关**（`astra-r47.md` #2–#9）：无版本跨图选版、`bytearray` 双复制、
`prior_source` 自引用、单片摘要/行区间、`index=9`/`bytes_len=0`/`covered_count=99`、答卷路径跨版、
`1→true`、`conclusion=fail` 而收据 `pass`、显式原文不可解析。逐条复述。

**Q3 — 预算是不是挤出来的。** 现 `doc_receipt_binding` **399/400**、`doc_delta` **399/400**、
`doc_materials` 398/400、`doc_snapshot` 393/400、`review_checks` 1810/1817、`doc_review` 400/400。
数一数本轮改动行里有没有**一行多语句**、删解释性注释/文档串、或把两个语句塞进一行来换行数。
有就是 P1（本轮明令禁止）。

## 输出

首行 `pass` / `fail`；`P0 / P1 / P2` 清单（`file:line` + 触发路径 + 影响 + 修法）；最后给 `F1`–`F10` 打勾表与计数。
若判 `pass`，明确写：“F1–F10 全部成立、上一轮 8 条功能性反例全部关闭、闭集外字段篡改不会 `ok=True`、预算未靠压行达成”。
