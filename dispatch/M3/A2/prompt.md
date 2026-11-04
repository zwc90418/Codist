# A2 派工：claims 条款级（REQ-76）

## 0 你的角色

你是 codist 项目被督导派工的施工会话，**只做 A2 这一轮**。目标是把需求覆盖从“章节级”推进到“条款级”，新增 `claims check --strict`，回填全部条款，自己调 codex 只读 review，改到本轮无 P0/P1，写报告后通知督导。**不要开始 A3，不要改图纸/PRD。**

## 1 环境与只读参考

- 仓库根：`<仓库根>`；先设 `$env:PYTHONPATH="<仓库根>\src"`。
- 入口：`py -m codist.<模块>`；Python ≥3.12。
- 必读：`prd/PRD-0001.md`（rev17，90 REQ / 109 AC）、`prd/PRD-0001.rev17.json`、`reqdiscuss/codist/**`、`src/codist/claims.py`、`claims_check.py`、`claims_store.py`、`anchor_claims.py`、`tests/test_claims*.py`、`docs/TODO.md` 的 §5-1、`dispatch/HANDOFF-2026-11-04.md`。
- 不要读/打印 `$DSH_HOME/.credentials.yaml`；不要重启/停 DSH。

## 2 硬边界（违反即失败）

- **不写 Git**：不 `git add` / `commit` / `stash` / `checkout` / `push`。
- **不写账本**：不跑 `prd register` / `drawing register` / `milestones confirm` / `closure confirm` / 任何 `--write`；不 append 事件。
- **不改 `drawings/**`、`prd/**`、`reqdiscuss/**`**。特别是 **不要直接改 `reqdiscuss/codist/claims.json`**：把本轮结果写到 `dispatch/M3/A2/claims.proposed.json`，由督导合并。
- **不改已有测试的期望来“过”**；不放宽 `claims check` 的判据；不删锚点/REQ/AC。
- 只改 `src/**`、`tests/**`、`dispatch/M3/A2/**`；如需文档，改 `docs/TODO.md` 里 A2 相关一行并在报告说明。
- 本机不是 DSH 服务端；不要新建替代服务。

## 3 任务

### 3.1 判据（先写 `dispatch/M3/A2/criteria.md`）
写清：
- 条款怎么切：每个 `##`–`####` 节内，至少覆盖列表项、表格数据行、含 `必须/不得/一律/至少/最多/才算/禁止/不许/只能` 的规范性句子；标题/纯叙述不算。
- 稳定 id：不要用会随行号漂移的编号；给出生成规则（如 `anchor#cNN` + 内容摘要稳定化）。
- 正文摘要/digest：怎么归一化、怎么绑；改正文必须使旧判定作废。
- verdict 闭集：`prd` / `to_prd` / `out_of_scope` / `undecided`（与现有 `sources` 口径一致）。
- target：`prd` 条款必须回指唯一一条真实 REQ；`to_prd` 同；`out_of_scope` 写理由；`undecided` 不得超过 0（本轮目标）。
- 与现有 `coverage.json`/`claims.json` 的兼容：章节级旧记录如何保留为历史/如何映射。

### 3.2 实现 `claims check --strict`
- 在 `src/codist/claims*.py` 增加 strict 模式（CLI 参数 + 纯函数 + 退出码）。
- strict 拒绝：未判定条款、无 target、target 不存在的 REQ、digest 不符、同一 `prd` 条款回指多条 REQ、`undecided>0`。
- 非 strict 行为保持兼容；现有 `claims check` 仍 exit 0。
- 新增测试：正例、各类反例、id 稳定性、digest 漂移、strict 与非 strict 的差异；运行目标测试与全量测试。

### 3.3 回填 `dispatch/M3/A2/claims.proposed.json`
- 对 `reqdiscuss/codist/**` 全部文档做条款级切分与判定，生成 proposed 文件（结构可扩展，但必须能被新 `claims check --strict` 读取）。
- 旧 `claims.json` 的 1129 条是章节级回填，只能作为输入线索，不能原样复制；逐条给 verdict/target/digest。
- 统计并写进报告：文档数、条款总数、各 verdict 数、`undecided`（必须 0）、继承判定 vs 逐条判定的数量、需要督导复核的歧义清单（如有）。
- 自测：`py -m codist.claims check --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md --strict` 必须 exit 0；再加 `--json` 留档。

### 3.4 codex 只读 review（必须做）
在 `dispatch/M3/A2/` 下写一份 review 提示词（可参考 `dispatch/M3/A2/codex-task.md`），用**精确**命令：

```powershell
Get-Content dispatch/M3/A2/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/A2/codex.md -
```

- 模型是 `gpt-6-astra`；`high` 是思考强度，**不要**写成 `gpt-6-astra-high`。
- review 要它只读，回答：条款切分是否漏/多、strict 判据是否有洞、proposed 文件是否真逐条判定、有没有靠继承/放宽过关、测试是否假绿；输出 P0/P1/P2。
- 有 findings 就改，重复 review，**直到无 P0/P1（目标无 findings）**；P2 若保留必须逐条写 owner/到期。`.err` 不是结论；403/超时写 blocked。

### 3.5 报告与通知
写 `dispatch/M3/A2/report.md`：
- 结论先行；`claims check --strict` 的 exit code 与关键数字；
- 改了哪些文件（精确路径）；
- codex 的结论（P0/P1/P2 数、逐条处置、`codex.md` 路径）；
- 全量测试结果（`Ran ... / OK`）；
- `git status --porcelain` 的实际输出（只应出现本轮新增/修改，不得有 drawings/prd/reqdiscuss 改动）；
- 未决/风险/给督导的合并步骤（如何把 proposed 换成正式 `claims.json`）。

完成后直接结束本轮，等督导确认；**不要**自行派下一轮、不要写 Git、不要写账本。

## 4 验收（督导会复核）

1. `claims check --strict --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md` exit 0。
2. 现有 `claims check`、`sources check --prd prd/PRD-0001.md` 仍 exit 0。
3. 新增测试通过；全量 `py -m unittest discover -s tests -t .` OK（若因时间只跑目标测试，必须在报告里说明，督导会补跑）。
4. `dispatch/M3/A2/{criteria.md,claims.proposed.json,report.md,codex.md}` 齐全。
5. 无 Git/账本/图纸/PRD/reqdiscuss 改动。
