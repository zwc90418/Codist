# DRW-0064/T01 rev3 r7：宿主评审瞬断后有界重试

## 结论

worker `D-214306301b024832bbbf64de2ecb6d7d` / run `9193de0eefef457c8c347c0a104ed488` 已完成 r6 实现并保留草稿；督导独立复跑 C-02–C-08、drawing check 均退出 0。第 1 轮宿主自审因 codex `gpt-6.2-astra/high` 返回 `terminal_state_unverifiable`（`turn/start` 失败）而未产出结构化报告，属于通道瞬断，不是评审 fail，也不是代码门禁失败。

批准一次有界重试续派：保留当前代码与测试，复跑门禁并重新请求宿主评审；若第二次仍无结构化评审终态，停止盲派并转独立通道调查。本裁决不是受理。

## 执行要求

1. 不得撤回或重写已完成代码；只做门禁复跑、证据整理与宿主评审请求。
2. 重新生成绑定新 dispatch/run 的 `review-request-1.json`，等待匹配的 `review-result-1.json`；只有 `status=completed` 且报告 SHA-256 匹配才继续自审/交付。
3. 若评审再次 `failed`、`rejected` 或 `terminal_state_unverifiable`，写 `blocked.md` 并发布 `propose_pending`，不得连续盲目重试或修改评审通道求绿。
4. C-01 可沿用同任务真实实施前红测 `dispatch/DRW-0064/T01/run/C-01-d0f2261c-unittest.out`；C-02–C-08 必须用当前最终代码复跑并保存真实输出。
5. 继续遵守 r6 的全部契约、写集、行数、错误面与 90 项 C-06 方法要求；不得删 case、skip/expectedFailure、留 force 后门或写 Git。

## 证据

- `run/workers/9193de0eefef457c8c347c0a104ed488/gate-results.json`：C-01 red，C-02–C-08 green。
- 督导复跑输出 `dispatch/DRW-0064/T01/run/supervisor-r6-C-02.out` 至 `supervisor-r6-C-08.out` 全部退出 0；`supervisor-r6-drawing-check.out` 退出 0。
- `dispatch/DRW-0064/T01/review-result-1.json`：`status=failed`、`reason=input_incomplete`、`code=E_FIELD_MISSING`、`report=null`，绑定 dispatch/run/round/请求 SHA 均匹配。
- custom-cli 标准信封已补写并由官方督导消费，`dispatch.ended seq=1948 outcome=returned terminal_state=propose_pending`。

## 后续

重试后仍须独立 astra @2 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
