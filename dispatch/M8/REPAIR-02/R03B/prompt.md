# REPAIR-02/R03B：4 条码改判（采纳 R03 评审的 P1）

<!-- preflight: task=REPAIR-02/R03B order=dispatch/M8/REPAIR-02/R03B/order.json stage=build write=tests/fixtures/emitted-codes.json,tests/gate_remedies.py -->

你是 `F:\codist`（施工链工具仓）的施工 worker。R03 已把 33 条未分类码补进第三类，但只读评审提出 **4 条 P1**：这 4 条不能只靠改候选输入解除。督导裁定采纳评审意见，按下面重新分类。**不改 `src/**`、不改 `test_gate_liveness.py`。**

## 0. 裁定（这不是建议）

| 码 | 新归属 | 理由 |
|---|---|---|
| `BLOCK_WORKER_CONTEXT` | `STATE_GATES`，`human_decision_only=True`，`scenario="HUMAN"` | 已注册 PRD/ARCH pin 不符、里程碑计划 pin 过期 → 必须由操作员重确认或重钉，不是改输入能解 |
| `BLOCK_WORKER_DENYLIST` | `STATE_GATES`，`human_decision_only=True`，`scenario="HUMAN"` | 派发后审计发现受保护文件被改动 → 必须由操作员定位并恢复，再重派 |
| `E_CONFIG_WRITE_CONFLICT` | `CORRUPT_ENV` | `os.replace` 完成后目录标识复核失败（环境在写入期间变了），属环境损坏 |
| `E_LEDGER_VIEW` | `CORRUPT_ENV` | 兜底 `OSError`/`ValueError`，含已注册图纸无法通过真实性核验，属环境/账本损坏 |

`test_gate_liveness.run_liveness_report` 只要求**非** `human_decision_only` 的 `STATE_GATES` 码被场景族真实触发；两条 `BLOCK_*` 标 `human_decision_only=True` 后即可豁免触发，但**必须**有可执行 `remedy`（`BLOCK_` 码的既有规则）。`CORRUPT_ENV` 只校验 `remedy`/`verify` 形状与两两不相交，`F7b` 只实跑 `E_HEAD_MISMATCH`/`E_ARCH_SNAPSHOT_*`/`E_REGISTRY_DRIFT` 四个，新增两条不需要新场景。

## 1. 改法

1. `tests/fixtures/emitted-codes.json`：从 `codes` 里**删掉这 4 条**（其余保持不动、仍升序、无重复）。
2. `tests/gate_remedies.py`：
   - `STATE_GATES` 里按现有 `_state("HUMAN", [...], human_decision_only=True, note="...")` 的写法加两条 `BLOCK_*`。`remedy` 给**真实可执行**的操作员命令（用现有占位符风格，如 `{python}`、`{root}`、`{drawing_file}`），并在 `note` 写清"为什么只能由人决定"。
   - `CORRUPT_ENV` 里按现有 `_corrupt([[...]], verify=[...], note="...")` 的写法加两条，`remedy`/`verify` 给真实 CLI（如 `ledger verify --full`、`drawings check`、`config` 重写等；按每个码的实际产生路径选，不要为了凑形状乱写）。
3. 不许动既有条目，不许改 `test_gate_liveness.py`，不许改 `src/**`。

## 2. 证据（追加到 `dispatch/M8/REPAIR-02/R03B/evidence.log`，**用 `| Out-File -Encoding utf8` 或 `*>`，不要用 `Tee-Object` 产生 UTF-16**）

```
py -X utf8 -m unittest tests.test_gate_liveness -v
py -X utf8 -c "from tests.gate_remedies import scan_emitted_codes, STATE_GATES, CORRUPT_ENV, load_edit_candidate; s=scan_emitted_codes(); u=set(STATE_GATES)|set(CORRUPT_ENV)|set(load_edit_candidate()); print(len(s), s==u, sorted(s-u), sorted(u-s))"
py -X utf8 dispatch/M8/tools/run_gates.py
```

期望：`test_gate_liveness` 6/6 OK；三分类等式 `True [] []`；12 行门禁全 `exit=0`。

## 3. 自评审

```
codex exec --skip-git-repo-check -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M8/REPAIR-02/R03B/review-r1.md -
```

评审题：① 4 条是否按裁定归类、夹具里是否已删除；② 两条 `BLOCK_*` 的 `remedy` 是否是真实可执行命令、`human_decision_only` 是否成立；③ 两条 `CORRUPT_ENV` 的 `remedy`/`verify` 是否与源码产生路径匹配；④ 既有条目是否零改动；⑤ 三分类是否仍不相交且并集等于扫描全集。P0/P1 修后复审到 pass。

## 4. 回执 `dispatch/M8/REPAIR-02/R03B/report.md`

```
## 结论
## 改动
（夹具删了哪 4 条、gate_remedies 加了哪 4 条、各自 remedy/verify）
## 证据
（test_gate_liveness + 三分类等式 + 12 行门禁）
## 自评审
（轮次 / P0 P1 P2 / 结论 / 修了什么）
## 风险与欠账
（没有就写「无」）
```
