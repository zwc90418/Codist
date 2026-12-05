# DRW-0056/T02 · R48 调查裁定：关闭 R47 P1-1（契约不要求）+ 采用有界签发判据

写于 2026-12-03T18:05-05:00。依据 `dispatch/DRW-0056/T02/investigation-r48.md`
（agy `gemini-4-carbon-high` 只读，36665 B）。

## 1. R47 P1-1（ARCH 未变项 `REQ-01` 无继承记录）：**关闭，不修**

**裁定**：契约不要求，评审要求过度。**根因在我的派工书**——`prompt-r47.md` 第 3 行与
`review-task-r47.md` 把 R45 P1-1 的“前版不要取 `rev-1`，从而不把未变项误列为应审项”
口语化简写成“继承 `REQ-01`、只派 `REQ-02`”，评审照着这句字面要求去查继承记录。

原文与代码依据（三条互相独立）：

| 依据 | 原文/事实 |
|---|---|
| `PRD-0001` REQ-208 | 「宿主按**本次注册对象的独立 scope** 生成待审行……delta 只有在项与相关输入未变且有可复核前版独立收据时才继承覆盖并保留来源」——继承的对象是“scope 内未变项”，不是“scope 外的项” |
| `DRW-0056.md:11` / `:367` / `:484` | 「PRD 全量 REQ/AC，**ARCH 变化范围**和上游 pin」「不新造 scope 计算权威」「不得另造生产者专用身份/scope」 |
| `arch_register._review_scope`（对称差 `^`）+ `doc_facts.doc_scope` 同构；`tests/test_review_record_gate.py:536` 锁定“两版 ARCH 组件 REQ 无对称差 → 空 scope 必须拒” | 强行把 `REQ-01` 塞进 `inherited`/`evidence_shards` 会立刻击穿 `doc_delta.py:78`（三类分流并集必须等于 `expected_set`）与 `review_checks.py:1578`（收据含 scope 外额外项） |

**因此**：生产代码零改动；`astra-r47.md` P1-1 记为**已裁定关闭（评审过度）**。
若将来要“ARCH 也对未变组件记继承来源”，必须先改图纸 `:11` 并把 `arch_register.py` 纳入写集，
且会让本仓 `ARCH-0001` 升 rev71 时 200+ 条未变 REQ 全部落 `missing_prior_report` —— 这反证对称差是刻意设计。

## 2. 采用「有界签发判据」（T02 的复审口径，即刻生效）

**问题**：连续四轮 P1 数 5 → 3 → 4 → **10**，具体反例每轮都修掉、下一轮换个方向又来 10 条。
根因是复审任务书里那条**无界判据**（`review-task-r47.md` Q4）：
> “指出任何还能先签发/先读 `.raw` 的已知矛盾形态”

三份 JSON 全在内存时，“不读 `.raw` 即可推知的任何矛盾”= 要求 400 行签发器覆盖三份文档几十个字段的
全部静态 schema 与冗余展示字段的代数蕴涵，**结构上不可收敛**（调查给了无限变体清单作证）。

**采用的判据**（调查 §CONVERGENCE 第 3 节，逐字）：

1. **签发前必拦闭集 = `F1`–`F9`**（缺 `.raw` 亦须零签发、零读 `.raw`）：
   ① 主报告过 `review_schema.validate_report` 且 `rubric` 常量一致；
   ② 宿主 `exec_sha256`/作者通道/首读 `receipt+exec` 字节摘要·长度·schema 匹配；
   ③ 三方 `artifact` 六字段、`type/mode/stage`、`conclusion == verdict`、`independence_declared is declared`、显式 `raw` 可解析；
   ④ 协议常量一致，`(exits, reviewers, prior_source, content_shards)` 经 `canonical_bytes` **类型严格**相等，`prior_source` 满足 `1 <= artifact_rev < rev` + 成员资格 + 双 `hex64`；
   ⑤ `receipt/exec/facts/answers/shards/snapshot` 路径精确落在本版 `evidence_root(identity)` 且 `bytes_len >= 2`；
   ⑥ `content_shards` 连续覆盖 `[0, bytes_len)`、行号正整数单调、单片整件 `sha256 == artifact.sha256`；
   ⑦ 每片唯一真实只读成功退出、`exits[*].ok` 严格布尔、`attempt_count == len(exits)`、`reviewer.channel` 与末片证明 `canonical_bytes` 相等且对作者独立；
   ⑧ 权威 `pins`（投影 ∪ 已验注册事件）、`upstream_materials`、`materials`、`upstream_lines` 一致；
   ⑨ `evidence_shards` 清单字段与计数求和、`summary`、`doc_receipt.{covered_count,missing_count}` 自洽。
2. **闭集外字段的收敛红线**：凡不在上述闭集内（含需读 `.raw`/`facts`/`shards`/`answers`/`prior_chain` 重算的内容，
   及 `brief`/`note`/失败诊断文案等非授权字段），在 `read_prior_bytes` 单次冻结校验之后由重放或注册门裁决；
   **只要篡改后 `verify_document_receipt` 与注册门不返回 `ok=True`/`pass`，且历史缺 `.raw` 时 `inherited` 恒为空集，即判合规**，
   不再以“可在读 `.raw` 前推知矛盾”定 P0/P1。
3. **继承范围红线**：delta 继承只对与注册端共用的权威 `scope` 内项目生效；ARCH 对称差 `scope` 之外的未变项不写继承记录。

**这不是放宽 AC**：`REQ-208`/`REQ-129` 的“缺 scope 任一项即拒”仍在（读后判）；本裁定只回答
“每条检查归属哪一层、什么才算 P1”，不回答“可以少查”。**`F10`（`read_prior_bytes` 单次冻结）本身也要修**（R47 P1-3）。

## 3. R47 余下九条的处置

| R47 条 | 分类 | 处置 |
|---|---|---|
| #1 继承记录 | — | **关闭**（见 §1） |
| #2 无版本跨图选版不查已验事件 | A | 修（`F8`） |
| #3 `read_prior_bytes` 双次复制 | A | 修（`F10`） |
| #4 `prior_source` 自引用先签发 | A | 修（`F4`） |
| #5 单片摘要/行区间 | B | 修（`F6`，归 `doc_delta.check_content_shards`，签发器与重放共用） |
| #6 证据分片字段不完整 | B | 修（`F9`）——**实测 `index=9`、`covered_count=99` 返回 `ok=True`，是真放行口子** |
| #7 答卷/证明未绑同一对象 | A | 修（`F5`+`F7`）——**实测三例返回 `ok=True`** |
| #8 主报告自身矛盾越过签发 | B | 修（`F1`+`F3`）——**实测两例返回 `ok=True`** |
| #9 显式原文不可解析走事件分支 | A | 修（`F3`） |
| #10 一行多语句 + AST 只扫单函数 | D | 修（排版 + 扩到两个预算模块的改动行） |

补丁范围与行数按调查 §PATCH_PLAN：`doc_receipt_binding` 395→390、`review_checks` 1811→1800、
`doc_delta` 369→397、`doc_materials` 391→399、`doc_snapshot` 370→392、`doc_facts` 396 不变。
