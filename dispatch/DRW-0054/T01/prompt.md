# 施工：DRW-0054 / T01「常驻督导透传显式重派目标」

你是施工 worker（codex `gpt-6.2-sol`，high，工作区 `F:\codist`）。图纸 **DRW-0054 rev1 已注册**（`drawing_hash 13c1a256…`），本任务已激活（`task.activated` seq 1497）。

## 要做的事（一句话）

常驻督导今天的 `_launch` 调 `worker.prepare` 时**不传目标**，所以 `worker run --dispatch-target` 那个早就存在的显式重派入口只剩手工路径。把它接上——但**判定不在这里发明**，复用既有 `judge_redispatch` 与收敛守卫。

## 先读

1. 图纸 `drawings/DRW-0054.md` 的 **T01** 块：`D-01…D-09`、12 个 step（C-01…C-12）与 `must_not`。**逐字按它做**。
2. `src/codist/supervisor_wake.py`（`_tick` 的阶段分流、`_launch`）、`src/codist/supervisor_preview.py`、`src/codist/worker.py`（`prepare`、`_dispatch_route`、`run --dispatch-target`）、`src/codist/supervisor_judge.py`（`judge_redispatch`）。
3. 调查结论 `dispatch/M10/investigation-dispatch-r1.md` 的第四层：入口已存在，只是没接上。

## 关键约束（违反就退工）

1. **识别发生在阶段分流之前**：`_tick` 现在是"有旧 wake 就停 / `close` 发收口包 / 非 `dispatch` 直接返回"。显式重派必须在**这些提前返回之前**被识别（用已验证的**活动 pin**、`active_contract` 与 `current_task` 定位），否则 `next=done`、已进下一里程碑这两种情况永远够不着。
2. **判定放 `supervisor_judge.py`**：新增**纯函数**（无 I/O、不读盘、无事件写入）——输入是清单字节 + 已验证 pin/契约/current，输出"精确的一个目标 + 匹配行"或拒绝原因；**不改** `judge_redispatch` 的既有判据。
3. **读盘只用既有安全读**：复用 `supervisor_loop._read_safe_bytes`；只有"返回 None"算缺失，链接、越界、不可读、超限都拒绝。
4. **`supervisor_wake.py` 全文件净增 ≤ 2 行**（它 398/400）。这一条是硬顶，超了就说明判定塞错地方了。
5. `supervisor_preview.py` 399/400：透传可选目标、保留图钉与提示词检查，**也别超**。
6. `worker.py` 457→≤477：`prepare` 与 CLI 共用 `_dispatch_route`；常驻路径消费**注入的匹配行**，不重读清单。
7. **不绕守卫**：在飞、终态、熔断、lease、`judge_redispatch`、收敛守卫一个都不许跳；不新增事件类型、不改图队列 schema、不写第二份 `current_task`、不碰 `supervisor_queue`/`supervisor_budget`（属主 DRW-0025）。
8. **没有匹配时不得派后继普通任务**——这是图纸 `done_when.fail` 里的一条。

## 要新建的测试（≤110 行）

`tests/test_m10_dispatch_wiring.py`，类 `DispatchWiring`，三个方法名**逐字**：

- `test_resident_redispatch_forwards_target`：显式目标在 `next=done` 与"已进下一里程碑"两种场景下都被透传，跨重复 tick **只启动一次**；
- `test_resident_redispatch_denial_does_not_launch`：无匹配/被守卫拒绝时**不启动**任何派工；
- `test_resident_redispatch_rejects_invalid_list`：清单被链接/越界/不可读/超限时拒绝（不落成"没有重派"）。

离线、临时根、注入时钟；不要 mock 掉 `judge_redispatch` 的判定本身。

## 写集

`src/codist/supervisor_wake.py`、`src/codist/supervisor_preview.py`、`src/codist/worker.py`、`src/codist/supervisor_judge.py`、`tests/test_m10_dispatch_wiring.py`、`dispatch/DRW-0054/T01/**`。

禁止：其他 `src/**`、`ledger/**`、`arch/**`、`prd/**`、`drawings/**`、`reviews/**`、`.codist/**`、`supervisor_queue.py`、`supervisor_budget.py`、Git 写操作。

行数实测（超了停下报数，不要挤）：`supervisor_wake` 398/400、`supervisor_preview` 399/400、`worker` 457/477、`supervisor_judge` 506/706。

## 证据（C-01…C-12 全跑，逐条贴退出码）

```
py -X utf8 -m unittest tests.test_m10_dispatch_wiring
py -X utf8 -m unittest tests.test_m10_redispatch
py -X utf8 -m unittest tests.test_m10_preflight
py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_preview
py -X utf8 -m unittest tests.test_supervisor_converge tests.test_supervisor_judge
git diff --check
```

`tests.test_supervisor_wake`/`test_supervisor_preview`/`test_supervisor_converge` 里若有用例因这次改动转红，**先判断是真回归还是夹具过期**：真回归就修实现；夹具过期就在回执里写清为什么，并**只改该夹具能表达的最小处**（不要为了让套件绿而放宽断言）。

## 回执

`dispatch/DRW-0054/T01/report.md`（首行 `STATUS: done`；卡住写 `blocked.md` 首行 `STATUS: blocked`）：①结论 ②改了哪些行、每条对应哪个 D-0x ③C-01…C-12 与五组回归的退出码 ④`supervisor_wake` 净增行数与四个模块的实测行数 ⑤剩余风险。

不要写账本、不要跑 `scripts/review.py`、不要开宿主 Goal。
