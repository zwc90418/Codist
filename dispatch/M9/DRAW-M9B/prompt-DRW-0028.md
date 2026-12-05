# DRW-0028 草稿：开工前预检 + 停机阶段简报（REQ-175 / REQ-177，AC-201 / AC-203）

> 共用规则见 `dispatch/M9/DRAW-M9B/README.md`，**先读它**。本文件只给这张图的专属范围。

## 这张图有一个额外前件（我已知，别改）

`supervisor_preview` 与 `supervisor_brief` 现在是 **`planned`** 状态，声明它们即可；
但 `supervisor_preview` 要落地的 `task_guidance` 增量拼接依赖 `supervisor_wake` 里已建好的派发路径
（T05/T06 已收口）。所以：

- `prerequisite` 里写 `drawing_registered(DRW-0025, rev1)`；
- 任务顺序先 `preview`（喂给派发）、后 `brief`（消费派发的结果）；
- **不许改 `supervisor_wake.py` 的既有行为**，只能调用它的公开函数。若确实需要它暴露一个钩子，
  在 `report.md` 里写成「需要 DRW-0025 amend」，图里不要自己改它。

## 范围

- 需求：`REQ-175`（AC-201，5 个 case）、`REQ-177`（AC-203，4 个 case）
- 模块：`supervisor_preview`（`planned`，service）、`supervisor_brief`（`planned`，io）、`supervisor`（cli）。
- AC 命令逐字照 PRD：

```
tests/test_supervisor_preview.py::Preview.test_guidance_appended_without_hash_change       AC-201 c1
tests/test_supervisor_preview.py::Preview.test_first_attempt_not_blocked                  AC-201 c2
tests/test_supervisor_preview.py::Preview.test_custom_prompt_recorded                     AC-201 c3
tests/test_supervisor_preview.py::Preview.test_invalid_three_axes_rejected                AC-201 c4
tests/test_supervisor_preview.py::Preview.test_weakened_denylist_rejected                 AC-201 c5
tests/test_supervisor_briefs.py::Brief.test_four_triggers_after_inflight_finish           AC-203 c1
tests/test_supervisor_briefs.py::Brief.test_second_trigger_creates_numbered_file          AC-203 c2
tests/test_supervisor_briefs.py::Brief.test_no_credentials_or_abs_path                    AC-203 c3
tests/test_supervisor_briefs.py::Brief.test_worker_write_briefs_dir_rejected              AC-203 c4
```

## 建议任务分解（4 个）

| 任务 | kind | 模块 | 交付 | 证哪些 case |
|---|---|---|---|---|
| T01 | build | `supervisor_preview` | `supervisor preview --drawing <ID>` 离线预派生整图任务提示词；`task_guidance` 只做**增量**拼接，拼接后图纸哈希不变；常规首派 `attempt=1` 零等待直发 | AC-201 c1, c2 |
| T02 | build | `supervisor_preview` | 非常规派工（重试 `attempt>=2`/修轮/repair/adhoc）接受督导直写提示词，机器校验三轴合法性与完整禁写集（削弱即拒派），通过后把实际提示词路径与 `sha256` 记入 `dispatch.requested` | AC-201 c3, c4, c5 |
| T03 | build | `supervisor_brief` | 四类触发（熔断 / `BLOCK_*` / 队列跑空 / `stage=close`）在**在途轮收尾后**按注入时钟写 `dispatch/briefs/YYYY-MM-DD.md`，同日递增 `-NN`、单次 ≤30 行、正文五项齐全、无凭据与本机绝对路径 | AC-203 c1, c2, c3 |
| T04 | integration | `supervisor_brief` + 既有禁写集 | `dispatch/briefs/` 纳入 worker 禁写集（worker 尝试写被拒），但督导自身写简报不受影响；简报与 `wake_packet.json` 的写入顺序不得交叠 | AC-203 c4 |

## `must_not` 必须包含

1. 简报**不得**写在途轮的收尾之前（触发只登记意图，落盘在收尾后）。
2. 简报**不得**含凭据、token、本机绝对路径、主机名。
3. `task_guidance` **不得**改已注册契约字段（`scope`/`forbidden`/`steps`/`done_when`）或削弱禁写集。
4. 三轴非法或禁写集被削弱时**一律拒派**，不得降级为 warn。
5. 不得把 `dispatch/briefs/` 的写权下放给 worker。

## 产物

`drawings/DRW-0028.md` + `dispatch/M9/DRAW-M9B/report-DRW-0028.md`。
