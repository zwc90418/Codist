# A2 判据：claims 条款级（REQ-76）

> 版本：2026-11-04（A2 施工轮）。本文件是 `claims check --strict` 与
> `dispatch/M3/A2/claims.proposed.json` 的共同判据。非 strict 的 v1 行为不变。

## 1 输入与现状

- 输入：`reqdiscuss/codist/*.md` 全部 26 份文档、280 个 `##`–`####` 节。
- 结构条目：`codist.anchor_claims.split` 切出 **1129** 条。这个数字与旧
  `claims.json` 的 1129 条逐 id 相同，但旧文件是**章节级回填**（同节所有条款
  复制同一个 verdict/target），本轮不沿用。
- 权威：PRD `prd/PRD-0001.md` rev17（90 REQ / 109 AC），`REQ -> source_refs`
  作为条款回指的唯一机器线索。
- `coverage.json` 继续承担 L0 章节级判定；本轮不改、不降级、不删除任何锚点。

## 2 条款怎么切

每个 `##`–`####` 节内，按文档顺序切三类**可判定条款**：

1. **列表项**：任意缩进的 `-` / `*` / `+` / `1.` 条目（围栏代码块内不算）。
2. **表格数据行**：跳过分隔行（`|---|`），表头单独记为结构条目；数据行按整行
   的单元格文本判定。
3. **规范性句子**：不含列表/表格标记、但含下列规范词的段落行：
   `必须`、`不得`、`一律`、`至少`、`最多`、`才算`、`禁止`、`不许`、`只能`。

不切：围栏代码块（``` 或 ~~~）、引用块（`>`）、纯标题、纯叙述段落（不含规范词且不是列表/
表格行）、变更记录表。

**结构占位**：`anchor_claims.split` 对“没有三类可判条款”的节会合成一条标题
条款，保证锚点仍可见。它不是语义条款，proposed 里记 `kind:"heading"` 并判
`out_of_scope`；例外见 §3 的“标题单条节”。

**规范性句子的最小单元是物理行**：同一行里若有两句规范句，它们共享这一条
条款的一个判定；两句需要不同判定时，必须在源文档拆行（本轮不改
`reqdiscuss/**`）。这是与 v1 **1129 条 id 契约**的兼容选择——逐句拆会改变
id 集与全部既有判定，必须先做 v1→v2 迁移，超出 A2 边界。`full_digest` /
`section_digest` 保证整行与整节正文改动都会使判定作废。

**续行**：列表项/段落后面的续行（含空行后的缩进续段）计入该条的
`full_digest`；若续行本身含规范词，它仍会按 v1 规则单独成为一条条款（保持
1129 条 id 集不变）。这会造成同一句话被“上一条的全文摘要”和“本条”同时绑定，
是有意的保守重复，不是漏判：两处都会随正文漂移。

## 3 稳定 id

- 格式：`<anchor>#c<NN>`，例如 `codist/REQUIREMENTS.draft#03#c02`。
- `anchor` = `<project>/<file-stem>#<节序号>`，节序号按文档顺序从 `01` 起；
  `NN` = 该节内条款序号，从 `01` 起。
- **不使用行号**：插入空行、改标题以外的正文、在后面的节增删条款，都不会
  改变其他节的 id。只在前面的条款前插入新条款时，该节后续 `NN` 会顺移；
  这是“节内序号”的已知代价，由 digest 兜住内容（见 §4）。
- proposed 条目同时写 `anchor` / `kind` / `text` / `digest`，id 只作键，不承
  载内容语义。

## 4 正文摘要 / digest

- 算法与现有 `anchor_claims.digest` 完全一致：
  `sha256(text.strip().encode("utf-8")).hexdigest()[:16]`。
- 归一化只做**首尾空白**剥离；内部空白、全半角、大小写、标点、代码围栏都保留。
  任何正文改动（包括只改一个空格）都会改变 digest，使旧判定作废——这是有意的
  从严方向，避免“改写一句话但复用旧判定”。
- **full_digest**：把该列表项/段落所在的整个块——本行之前的同段前文、本行、
  后续续行（含空行后的缩进续段），到空行或下一个列表/表格块为止——一起纳入，
  `sha256("\n".join(parts).strip())[:16]`。只改段落首行、只改续行、只改空行后
  的缩进段，都会让 `full_digest` 变，strict 仍判 `E_CLAIM_STALE`。
- **body_digest**：仅标题 fallback 条款有；见 §9。它绑定整节正文（含围栏代码
  块内容，去空行），防止“只签标题、正文或代码漂走”。
- **section_digest**：每条条款都带，绑定整个节的 `raw` 正文（含围栏代码块与
  没被切成条款的段落）。strict 对每条条款都比较它；任何未被条款 digest 覆盖的
  段落/代码改动也会让该节所有判定作废。这是“没有沉默文本”的兜底，不替代
  条款级判定。
- 绑定：strict 把 `entry.digest` / `full_digest` / `body_digest` /
  `section_digest` 与当前 `document_claims` 的对应值逐条比较。任一不等或缺失 →
  `E_CLAIM_STALE`，该条判定作废，且**不能**算作已认领 REQ。
- 切分器或 digest 算法一改，必须整份重新生成；旧 proposed 不得继续使用。

## 5 verdict 闭集

strict 只接受四个值：

| verdict | 含义 | 必填 | 是否认领 REQ |
|---|---|---|---|
| `prd` | 条款已进入已注册 PRD | `target`（唯一真实 REQ） | 是 |
| `to_prd` | 已决定要进 PRD、但还没落到已注册 REQ | `target`（唯一真实 REQ） | 否 |
| `out_of_scope` | 不是产品需求（背景/历史/索引/重复/被取代） | `reason` | 否 |
| `undecided` | 未决 | — | 否，且 strict 直接拒 |

- `merged` / `waived` 只保留在 v1 非 strict 兼容路径；strict 出现即
  `E_CLAIM_VERDICT`。
- 本轮 proposed：`prd=697`、`to_prd=0`、`out_of_scope=432`、`undecided=0`。

## 6 target

- `prd` / `to_prd` 必须写**一个字符串** `target`，值必须是 PRD `requirements[]`
  里真实存在的 `REQ-xx`。
- 不接受：`targets[]`（即使只有一个元素）、target 是 list/dict、逗号/顿号/
  空白分隔的多条 REQ。一个条款只能回指唯一一条 REQ；多条就拆条款或合并需求。
- `out_of_scope` 不写 target，必须写非空 `reason`；带 `target`/`targets` 直接
  `E_CLAIM_SHAPE`（目标只属于 prd/to_prd）。
- 反向覆盖：每条 REQ 至少被一条**未漂移的 `prd` 条款**认领；`to_prd` 不算，
  原子节豁免（`waived`）在 strict 下不算。
- `source_refs` 是**锚点级**回指，不是条款级回指：merged 子节的条款回指父节
  REQ、code-table 子节回指父节 REQ-25 都是合法的；strict 只判 target 是真实
  REQ，不要求 target 的 `source_refs` 含该 clause 的锚点，否则子节无法逐条
  认领。锚点→REQ 的双向核对仍由 `sources check --prd` 负责。

## 7 strict 拒绝清单

`claims check --strict` 逐条拒绝：

1. 条款缺失或 `undecided` → `E_CLAIM_UNDECIDED`；
2. verdict 不在四值闭集（含 `merged` / `waived`）→ `E_CLAIM_VERDICT`；
3. `prd` / `to_prd` 无 target → `E_CLAIM_NO_TARGET`；
4. target 不是一条真实 REQ → `E_CLAIM_TARGET_UNKNOWN`；
5. 一个条款给多条 REQ（`targets[]` 即使单元素、target 是 list/dict、分隔字符串）
   → `E_CLAIM_MULTI_TARGET`；单个 target 带残留分隔符（如 `REQ-33,`）同样拒；
6. digest / full_digest / body_digest / section_digest 缺失或与正文不符 →
   `E_CLAIM_STALE`（且该条不认领 REQ）；
7. `out_of_scope` 无理由 → `E_CLAIM_NO_REASON`；
8. 账本多出文档里不存在的条款 → `E_CLAIM_UNKNOWN`；
9. 锚点级原子节豁免 → `E_CLAIM_VERDICT`（strict 要求逐条）；
10. 某条 REQ 没被任何 `prd` 条款认领 → `E_REQ_NO_CLAIM`；
11. 结构不是 `{schema, claims:{id: 对象}}` → `E_CLAIM_SHAPE`。

退出码：`0` 无 finding；`2` 有 finding；`3` 输入不可用（PRD、claims、正文目录）。

## 8 与 v1 / coverage 的兼容

- **不改** `reqdiscuss/codist/claims.json`、`coverage.json`、任何 `reqdiscuss/**`
  正文；v1 的 1129 条原样留在 git 历史与工作区，作为“章节级回填”的历史。
- 本轮结果写 `dispatch/M3/A2/claims.proposed.json`，schema
  `codist/source-claims@2`，顶层带 `project: "reqdiscuss/codist"`，strict CLI
  用该字段定位正文目录（否则退回 claims 文件父目录）。
- 合并方式：督导确认后，把 proposed 的 `claims` 换成
  `reqdiscuss/codist/claims.json` 的 `claims`（同 id、同 digest），schema 升
  `@2`，再跑 `claims check --strict`。v1 的 `merged`/`waived` 不进入 v2；需要
  保留的历史由 git diff 与 proposed 的 `stats.changed_vs_old` 说明。
- `basis`（`clause` / `section`）是判定者的**自述**，strict 只校验它在闭集内，
  不把它当作“已逐条复核”的机器证明；真正的机器证明是 digest/full_digest/
  body_digest 与 `kind` 的逐条比对。
- 非 strict 对 **v1 文件**行为不变（`merged`/`waived` 仍按旧判据）；`to_prd` 是
  v2 增量，非 strict 也接受它、但同样不认领 REQ。v1 从未出现 `to_prd`，所以
  没有旧判定被改写；差异由 `tests/test_claims_strict.py` 的 v1 merged/waived
  对照用例锁住。
- 旧 `claims.json` 的章节级 target 只作为“候选线索”与 diff 统计；proposed 的
  697 条 `prd` 全部按条款正文重新判定，265 条 verdict 与旧记录不同（54 条非
  prd→prd：49 条 merged、5 条 out_of_scope；148 条由 prd 降为 out_of_scope；
  21 条改 target）。

## 9 标题单条节例外

`delivery#05`、`drawing-refine#10`、`review-round2#05`、`m2-executability#10`、
`m2-executability#11` 五个节没有列表项、表格行或含规范词的句子（正文是整段
叙述），而它们分别是 REQ-32 / REQ-46 / REQ-50 / REQ-71 / REQ-72 的唯一来源。
为了不让这些 REQ 在 strict 下无人认领，保留这五条标题为 `prd`，
`kind:"heading"`，并额外写 `body_digest`：它是整节正文（含代码围栏，去空行）
的 `sha256(...)[:16]`。strict 对**文档带 `body_digest` 的 fallback 条款**比较
`entry.body_digest` 与 `document.body_digest`（不看 `entry.kind`，防止改 kind
绕过），正文或代码一改即 `E_CLAIM_STALE`。这是**显式例外**，不是把标题当规范
条款；它绑定的是整节正文，不是只签标题。督导可复核或改为拆节。

## 10 需督导复核的歧义

1. 上述五个标题单条节（REQ-32/46/50/71/72）的 prd 判定；`body_digest` 绑定
   整节正文，但正文段落没有被拆成多条条款。
2. `REQUIREMENTS.draft#11#c10` 与 REQ-49 的启动器裁决冲突：本轮把
   `{python}` 替换/`CODIST_PYTHON`/哈希占位符判 `prd→REQ-05`，并在 note 里
   标冲突；`#c15` 的 `bin/codist` 零安装判 `out_of_scope`（被 REQ-49 取代）。
3. `2026-11-02-prd-validation#01#c09` 的“需求讨论文档统一放
   `reqdiscuss/<项目名>/`”是仓库组织约定，已由 `AGENTS.md` 承载；本轮判
   `out_of_scope`，不属于 PRD 产品需求。
4. `2026-10-21-decisions#04` 的六条 prd 分别回指
   REQ-33/81/28/33/08/08；`#c02` 的“AGENTS.md 不是源”是元规则，判
   `out_of_scope`，其可执行部分由 REQ-29 的规则注入承载。
5. `2026-10-22-requirement-consistency#04#c03` 一条同时点名 REQ-52/53，按
   “唯一 REQ”判 out_of_scope（落点索引）。
6. `2026-10-23-closure#20#c04` 的“authority_of 符号授予写权”已被 #21 的
   写权裁决取代，本轮判 out_of_scope；`prd-validation#03#c08` 的 sidecar
   字段保留要求判 prd→REQ-72。
7. **已知限制（P2，owner=supervisor，到期=A2 合并后的下一次 claims 迭代）**：
   规范性句子按物理行做最小稳定单元，同一行多句共享一个判定；逐句拆需要
   v1→v2 id 迁移，本轮不做。需要逐句独立判定时，先拆源文档行或另立迁移轮。
