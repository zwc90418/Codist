# T01 r5 施工合同（DRW-0055 / T01 / revision 1）—— 只解决容量

r4 评审结论：**P1-1 已关闭（pass）**，覆盖范围、测试可信度都 pass，**唯一阻塞是容量**：

```
E_ARCH_RATCHET_GROWTH /ratchet/src/codist/review.py: src/codist/review.py 从 2090 增到 2096，无足额增长审批
```

**先把话说清**：r4 题面里那个"≤2014"是我按错误的基线算出来的（我当时量到 2008，实际 HEAD 是 **2090**），是我的错，不是你的交付错误。真实闸门是 **`arch check` 对 `review.py` 的净增为 0**：HEAD 2090 → 交付必须仍 **2090**。

## 要做的

保留 r4 的全部行为（P1-1 的正式阶段严格校验、直调探针兼容、非 code reuse 零读盘、合法配置与分组 agents 跑通），把 `review.py` 压回 **2090 行**：在**同一文件内**做等价压缩，优先选与本次改动相邻、语义明确的位置（重复的 `if x: return ...` 合并、冗余临时变量内联、多行 `continue`/`append` 合并），**不许**删错误码、不许改拒绝顺序、不许动 2090 基线里与本任务无关的分支逻辑。

新测试文件 `tests/test_m8_review_formal_guard.py` 不受行数限制，四组对照保持不变。

## 硬约束

| 文件 | 必须 | 说明 |
|---|---|---|
| `src/codist/review.py` | **2090 行（净增 0）** | `arch check` 不得新增红项 |
| `src/codist/review_channel.py` | 1402 行 / AST 1940 | 不许动 |
| `src/codist/agents_config.py` | 387 行 | 不许动 |

**禁写**：`tests/test_worker_contract.py`、`tests/test_review_channel.py`、`tests/test_agents_config.py`、`tests/test_review_run_path.py`（既有测试一字不改）、`agents_config.py`、`review_channel.py`、`prd/**`、`drawings/**`、`ledger/**`、`reviews/**`、`dispatch/**`（除 `report-r5.md`）、`.codist/agents.json`。

## 必跑证据

- `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → **只有原有三条**棘轮红（`channel_adapter`、`supervisor_judge`、`worker`），**不含 `review.py`**
- `tests.test_m8_review_formal_guard`（3 项）＋ `tests.test_worker_contract`（182，1 skip）＋ `tests.test_review_channel`/`test_agents_config`/`test_review_run_path`（54）
- `py -X utf8 -m codist.drawing check drawings/DRW-0055.md --root . --stage list` → exit 0
- `review.py` 行数与 `git diff --stat`（证明只净增 0）
- 压缩处逐条说明"语义不变"（改了哪几行、为什么等价）

## 回执

`dispatch/DRW-0055/T01/report-r5.md`。结论先行 → 压缩点清单与等价理由 → 2090 行证据 → 套件与 arch/drawing 输出 → 未动项。
