# codex 只读评审：A2 claims 条款级（REQ-76）

你是独立评审者。仓库 `<仓库根>`。**只读**：不修改任何文件、不写账本、不写 Git、
不新增/删除测试。你的结论只来自仓库里的事实与可复跑命令。

## 本轮改了什么

- 新判据：`dispatch/M3/A2/criteria.md`。
- strict 实现：`src/codist/claims.py`、`src/codist/claims_check.py`、
  `src/codist/claims_store.py`（新增 `check_strict` / `--strict` / schema v2 读取）。
- 新测试：`tests/test_claims_strict.py`（47 条）。
- 回填结果：`dispatch/M3/A2/claims.proposed.json`（1129 条，schema
  `codist/source-claims@2`，**不是**正式 `reqdiscuss/codist/claims.json`）。
- 生成器与审计辅助：`dispatch/M3/A2/tools/classify.py` 等（不是交付面，
  但可用于复核 proposed 的生成口径）。

正式 `reqdiscuss/codist/claims.json`、`coverage.json`、`prd/**`、`drawings/**`
**不应被改动**。如果发现改动，直接报 P0。

## 请重点回答

### 1 条款切分
- 是否覆盖 REQ-76 要求的三类可判定条款（列表项、表格数据行、含规范词的句子）；
  有没有漏切/多切；标题、表头、纯叙述是否被误算成需求。
- `anchor_claims.split` 对“没有三类可判条款”的节合成一条标题条款；本轮对其中
  5 个 REQ 的唯一来源节保留为 prd，并用 `body_digest` 绑定整节正文。这个例外
  是否可接受？`body_digest` 是否真的防住“只签标题、正文漂走”？
- 表格表头/统计表数据行/历史表数据行是否被正确判为 `out_of_scope`。
- 判据把“规范性句子”的最小稳定单元定为**物理行**（同一行多句共享一个判定，
  逐句拆会改动 v1 的 1129 条 id 契约）。若你认为粒度不够，请给出不改 1129 条
  id 契约的迁移方案；否则按 P2（已知限制）记录，不作为 P1 阻断。

### 2 id 与 digest
- id 是否稳定（不随行号漂移）；只在前一节增删条款时的影响是否被说明。
- digest 是否真绑正文；`full_digest` 是否抓住列表项/段落的续行漂移；
  `section_digest` 是否兜住没切成条款的段落/代码块；正文改动是否会让旧判定
  作废；有没有“digest 对不上但仍算已认领”的路径。
- `text` / `kind` / `basis` / `full_digest` / `body_digest` / `section_digest`
  是否与正文一致，能否被用来伪造判定。

### 3 strict 判据
逐条验证 strict 是否真的拒绝：
- 未判定条款（缺失 / `undecided`）；
- 无 target；
- target 不是真实 REQ；
- digest 不符；
- 一个 `prd` 条款回指多条 REQ（`targets[]` 即使单元素、list、逗号/顿号/空白
  分隔）；
- `undecided > 0`；
- `merged` / `waived` / 锚点级豁免；
- 某条 REQ 没有任何 `prd` 条款认领。
重点找“填了但没判”的空壳：例如 `to_prd` 是否被当成已认领、空 reason、
stale 判定是否仍能通过 REQ 覆盖、`targets` 的边界形状是否有洞。

### 4 proposed 回填真实性
- 它是不是把章节 verdict 直接复制到条款？看 `basis`（clause vs section）、
  `stats.changed_vs_old`（265 条 verdict 变化、148 条 prd→out、54 条非
  prd→prd（49 merged + 5 out）、21 条改 target）是否真实。
- 抽查 `prd` 条款：target 是否语义正确；有没有把背景/理由/历史/索引写成 prd；
  有没有把真正的需求写成 out_of_scope。
- 抽查 `out_of_scope` 条款：reason 是否具体；有没有整节一律 out 而漏掉规范句。
- 特别检查：`2026-10-21-decisions#04` 的六条 prd 是否分别回指
  REQ-33/81/28/33/08/08，`#c02` 的元规则是否确应 out；`2026-10-21-repair#02`、
  `scope-drift#02` 是否确属问题分析；`REQUIREMENTS#11#c10` 是否应 prd→REQ-05
  （与 REQ-49 冲突）、`#c15` 是否确被 REQ-49 取代。
- 检查 90 条 REQ 是否都有至少一条未漂移 `prd` 条款；有没有为了覆盖而硬塞。
  注意：`source_refs` 是锚点级回指；merged 子节/code-table 子节回指父节 REQ
  是合法的，strict 不要求 target 的 `source_refs` 含 clause 锚点。
- 特别检查：REQ-72 的主来源节 `m2-executability#11` 是否已被 `prd` 认领，而不是
  只靠 `prd-validation#03#c08` 的 sidecar 条款。

### 5 测试是否假绿
- `tests/test_claims_strict.py` 是否真断言（不是只比 exit 0）；是否覆盖正例、
  各类反例、id 稳定性、digest 漂移、strict 与非 strict 差异。
- 有没有改旧测试期望、放宽 `claims check` 判据、删除锚点/REQ/AC。
- 跑一遍目标测试与（若时间允许）全量测试，确认 `Ran ... / OK`。

### 6 边界
- 有没有误改 `drawings/**`、`prd/**`、`reqdiscuss/**`、账本、Git。
- 正式 `reqdiscuss/codist/claims.json` 是否仍是旧的 1129 条章节级回填。
- `claims check` 非 strict 是否仍 exit 0；`sources check --prd` 是否仍 exit 0。

## 可复跑命令

```powershell
$env:PYTHONPATH="<仓库根>\src"
py -m codist.claims check --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md --strict
py -m codist.claims check --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md
py -m codist.claims check
py -m codist.sources check --prd prd/PRD-0001.md
py -m unittest tests.test_claims_strict
py -m unittest discover -s tests -t .
```

可以用 Python 读 `claims.proposed.json` 做抽查（只读）。

## 输出格式

- 先给总结论：`P0=n / P1=n / P2=n`。
- 再逐条列 finding：`[P0/P1/P2] 文件:行 问题 → 建议`。
- 明确写“未发现未处置 P0/P1”或列出阻断项。
- 不要复述背景，不要修改文件。
