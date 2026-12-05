STATUS: done

## 结论

B、C、A、P2 已修。C-01–C-12 全部退出 0；六组指定套件共 122 项通过；`tests.test_supervisor_wake` 未新增失败。派工收口不按发起者 ID 分叉；是否能推进取决于同一套图钉、激活轮次、最新请求和任务状态判据。

## B / C / A / P2 逐条处置

| 项 | 改了什么（文件:行） | 证明它的用例 | 删掉哪一行会让它变红 |
|---|---|---|---|
| B：图钉和重开边界 | `src/codist/supervisor_judge.py:351` 比较派工图钉与当前图钉，拒绝跨 close/reopen；`src/codist/supervisor_wake.py:261` 在读证据与跑闸门前检查。 | `tests/test_m10_dispatch_wiring.py:218`：rev2 只激活图、rev1 关后重开；两例都以原码拒绝，无证据读取、闸门执行或推进。 | 去掉 `supervisor_judge.py:351` 的图钉比较，或跳过 `supervisor_judge.py:353` 的边界判断，各红一例。 |
| B：写入复核 | `src/codist/supervisor_wake.py:366` 持锁复核；`src/codist/supervisor_wake.py:300` 同锁登记评审；`src/codist/supervisor_wake.py:297` 和 `src/codist/supervisor_wake.py:318` 显式绑定任务事件的 `object.rev`。 | `tests/test_m10_dispatch_wiring.py:256`：分别在三次推进的取锁入口插入 close/reopen，账本只增加这两条夹具事件。 | 去掉 `supervisor_wake.py:366`，三个写入场景都红；绕过 `supervisor_wake.py:301`，登记评审场景单独红。 |
| C：按任务选收口 | `src/codist/supervisor_judge.py:333` 每个任务只保留最新请求；`src/codist/supervisor_wake.py:119` 逐任务筛选，后派的阻塞任务不挡前派任务。 | `tests/test_m10_dispatch_wiring.py:295`：T02 在途后被阻塞，T01 仍能登记评审并受理；`tests/test_m10_dispatch_wiring.py:386`：同任务的新请求不合格也不回退到旧请求。 | 只看 `supervisor_wake.py:119` 的第一条，或让 `supervisor_judge.py:333` 保留最早请求，分别打红两用例。 |
| C：恢复状态 | `src/codist/supervisor_judge.py:340` 使用 `task.unblocked.to`；`repairing` 不进入收口。 | `tests/test_m10_dispatch_wiring.py:323`：恢复到 `repairing` 后不收口、不重新派工。 | 去掉 `supervisor_judge.py:340` 的 `to` 分支即红。 |
| A：同判据 | `src/codist/supervisor_judge.py:320` 是纯判定；`src/codist/supervisor_wake.py:118` 在分流前共享结果，未新增发起者 ID 限制，也未更改生产角色权限。 | `tests/test_m10_dispatch_wiring.py:345`：`codist.flow` 的孤儿回执与已结束派工各跑合法、重新激活失绑两例；仅在夹具内开放 operator 的派工写入。 | 跳过 `supervisor_wake.py:120` 的统一拒绝，两条路径的失绑断言都红。 |
| P2：签名兼容 | `src/codist/supervisor_preview.py:391` 仅向可接受关键字的签名注入 `pre_probe`。 | `tests/test_m10_dispatch_wiring.py:404`：位置专用参数保持默认值，真实 prepare 成功派工。 | 去掉 `supervisor_preview.py:391` 的参数类别限制即红。 |

九个内存变异均打红对应断言，无测试运行错误。

## 交付与行数

- `src/codist/supervisor_wake.py`：395 / 400；`src/codist/supervisor_preview.py`：400 / 400。
- `src/codist/worker.py`：458 / 477，未改；`src/codist/supervisor_judge.py`：649 / 706。
- `tests/test_m10_dispatch_wiring.py`：418 行；仅追加 7 个测试方法，既有断言及 T02 测试不动。
- 未改生产账本、图纸、权限或队列 schema；未运行评审、暂存或提交。开工时误执行了一次只读 `git status`，未写入 Git。

## 证据退出码（C-01–C-12 与六组套件原样）

```text
C-01 => 0
C-02 => 0
C-03 => 0
C-04 => 0
C-05 => 0
C-06 => 0
C-07 => 0
C-08 => 0
C-09 => 0
C-10 => 0
C-11 => 0
C-12 => 0
tests.test_m10_dispatch_wiring => 0 (12)
tests.test_m10_redispatch => 0 (13)
tests.test_m10_preflight => 0 (28)
tests.test_supervisor_preview => 0 (50)
tests.test_supervisor_converge => 0 (14)
tests.test_supervisor_judge => 0 (5)
tests.test_supervisor_wake => 1 (30 项，1 failure + 1 error，均为 K2 已登记用例)
```

## 剩余风险

未发现本轮新增阻塞。operator 夹具证明的是收口判据一致，不表示生产账本允许 operator 写派工事件。
