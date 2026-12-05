# T01 r2 施工合同（DRW-0055 / T01 / revision 1）

r1 交付经我复跑：C-01..C-05 全绿，`review_channel.py` 1402（净增 0）、`agents_config.py` 383/400。**但 `tests.test_worker_contract` 有 1 条红**：

```
FAIL: tests.test_worker_contract.Channels.test_review_and_worker_share_probe
Ran 182 tests — FAILED (failures=1, skipped=1)
```

你也在回执里报了它（propose(fix-only)），判断是"共享探针夹具漏填 `name`/`timeout_s`"。**我不批"改夹具"这条路先**，理由是它掩盖了真问题：这条用例原本靠**旧的直调探针**接受这份夹具，现在严格校验跑到了旧探针入口——也就是说你的改动**让 code 路径的行为变严了**。

而本图的授权理由（`operator@2026-12-01T02:27+08:00:m8-override-drw0055`）白纸黑字写着"**不改既有行为**"。所以先修这一点。

## 要做的

1. **把严格校验的适用范围收回到 r1 之前**：`review_channel.py:378` 那处"探针前复用原严格校验"如果是新加的，确认它**只对非 code 类型生效**（或只在原本就会执行的位置执行），使 **code 路径的校验强度与改动前逐字一致**。
2. 验收：`tests.test_worker_contract` 在**不改任何测试文件**的前提下 182 项全绿（1 skip 保持）。
3. 如果第 1 条做不到（例如校验点无法按类型分叉），再回来提 `propose`：说明为什么必须变严、影响面、以及与"不改既有行为"的冲突点，**不要自行改测试文件来换绿**。

## 硬约束（不变）

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/review_channel.py` | 1402 | **1402（净增 0）** |
| `src/codist/agents_config.py` | 383 | 400 |

**禁写**：`tests/test_worker_contract.py`、`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除 `report-r2.md`）、`supervisor_*.py`、`channel_adapter.py`、`worker.py`、`review_channel.py` 以外的所有生产模块（除上文两个文件）、`.codist/agents.json`。不许手造 `reviewers.json`。

## 必跑证据

- `tests.test_worker_contract`（必须 182 全绿，含 `test_review_and_worker_share_probe`）
- `tests.test_agents_config`、`tests.test_review_channel`、`tests.test_review_run_path`
- 图纸 C-01..C-05 原命令
- `py -X utf8 -m codist.drawing check drawings/DRW-0055.md --root . --stage list` → exit 0
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → 只允许原有三条棘轮红
- **code 路径等价性证据**：说明改动前后 `code` 类型的校验点、错误码、调用顺序是否逐字一致（引用改动前的行号与内容）

## 回执

`dispatch/DRW-0055/T01/report-r2.md`。结论先行 → 严格校验收回到哪里 → 182 项证据 → 等价性说明 → 行数 → 未动项。
