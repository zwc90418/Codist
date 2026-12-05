# codex 只读复核（聚焦）：A2 claims 条款级（REQ-76）

你是独立评审者。仓库 `<仓库根>`。**只读**：不修改任何文件、不写账本、不写 Git。
上一轮（`dispatch/M3/A2/codex.round7.md`）报了 4 个 P1 + 1 个 P2；本轮只复核这些
是否已修，以及 strict 是否仍有效。不要跑全量测试（上一轮已因沙箱临时目录权限失败，
不是代码结论）；按本提示末尾的窄命令验证即可。

## 必须逐条核对的已修项

在 `dispatch/M3/A2/claims.proposed.json` 里确认（用 Python 读 JSON 即可）：

1. `codist/FLOW.draft#02#c06` -> `out_of_scope`，理由说明“上一代历史对照”。
2. `codist/FLOW.draft#06#c06` -> `out_of_scope`，理由说明被 REQ-39 取代。
3. `codist/FLOW.draft#15#c03` -> `out_of_scope`，理由说明被 REQ-06 修正（六个非终态）。
4. `codist/FLOW.draft#01#c01` -> `prd` / `target=REQ-07`（blocked 定义）。
5. `codist/DRAWING.draft#09#c20` -> `prd` / `target=REQ-05`（命令/路径可移植）。
6. `codist/2026-10-21-rule-injection#05#c04` -> `prd` / `target=REQ-29`（注入失败阻塞开工）。
7. `codist/2026-10-23-closure#15#c06` -> `prd` / `target=REQ-60`（锚点基线/retired）。
8. `codist/FLOW.draft#09#c08`、`codist/FLOW.draft#10#c03` -> `out_of_scope`，理由分别说明被 REQ-38/39、REQ-39 取代。
9. 上一轮“表格规则行被误判为背景”的两类：`codist/2026-10-21-rulings#06#c04`
   应为 `prd→REQ-11`；`codist/REQUIREMENTS.draft#03#c02`、`#03#c04` 应为
   `prd→REQ-01`。
10. 上一轮“背景/暂缓被误认领”的两类：`codist/2026-10-23-closure#04#c01`
    应为 `out_of_scope`（历史现象）；`codist/REQUIREMENTS.draft#09#c16`
    应为 `out_of_scope`（成本项暂缓）。

## strict 有效性抽查

- 运行 `claims check --strict`，应 exit 0。
- 用内存反例确认 strict 仍拒绝：缺失/undecided、无/未知 target、单元素
  `targets`、list/dict、逗号/顿号/空白多 target、空 reason、merged/waived、
  锚点豁免、digest/full_digest/section_digest 漂移；`to_prd` 不认领 REQ。
- 确认 `text`/`kind` 与文档不一致会报 `E_CLAIM_SHAPE`。
- 确认 1129 个 id 与正式 `claims.json` 完全一致，90 条 REQ 都有未漂移 `prd`
  认领，`undecided=0`、`to_prd=0`。

## 不要重复的边界

- 正式 `reqdiscuss/codist/claims.json`、`coverage.json`、`prd/**`、`drawings/**`、
  账本不得改动。
- `basis` 是自述，不作为机器证明；物理行多句共享判定是已登记的 P2（owner
  supervisor，到期 A2 合并后下一轮），不作为 P1。

## 窄验证命令

```powershell
$env:PYTHONPATH="<仓库根>\src"
py -m codist.claims check --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md --strict
py -m codist.claims check --claims dispatch/M3/A2/claims.proposed.json --prd prd/PRD-0001.md
py -m codist.claims check
py -m codist.sources check --prd prd/PRD-0001.md
py -m unittest tests.test_claims_strict.StrictCheckTest tests.test_claims_strict.IdAndDigestTest tests.test_claims_strict.RepositoryProposedTest
```

（如果 `py` 找不到解释器，用 `C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`，
设 `PYTHONPATH=<仓库根>\src`。）

## 输出格式

- 先给：`P0=n / P1=n / P2=n`。
- 逐条列 finding：`[P0/P1/P2] 文件:行 问题 → 建议`。
- 明确写“未发现未处置 P0/P1”或列出阻断项。
- 不要复述背景，不要修改文件。
