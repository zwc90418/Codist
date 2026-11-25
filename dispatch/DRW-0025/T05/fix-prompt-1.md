<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=src/codist/supervisor_wake.py,src/codist/supervisor.py,src/codist/supervisor_loop.py,src/codist/dispatch.py,src/codist/process_tree.py,src/codist/worker.py,src/codist/worker_notifier.py,src/codist/worker_receipt.py,src/codist/supervisor_reconcile.py,tests/test_supervisor_wake.py,tests/support.py -->

# 裁定 R3（T05）：独立评审 5×P1 + 2×P2 逐条修（同一轮顺带把评审债常量 +1）

独立评审全文 `dispatch/DRW-0025/T05/review-r1.md`，结论 `fail`（P0=0 / P1=5 / P2=2 / P3=0），
每条都引用了图里 `expect` 或 PRD `AC-200`/`REQ-174`，**全部在契约内**。

## P1（必须全修）

1. **门禁结果自证**：受审 worker 自己写 `gate-results.json`，督导只比哈希 → 没执行过的命令也能一致。
   修：督导侧**自己复跑**该任务的注册命令（图纸 `steps[].run.cmd`），用真实退出码与输出判定全绿；
   worker 的 `gate-results.json` 只作**参考**、不作验收依据。要有一条负例：worker 谎报 exit=0 而实跑非零 → 不推进、落 wake。
2. **冷启动后迟到的信封不被消费**：`in_flight` 短路了信箱检查。修：无本地 `active` 时每个 tick 仍扫 `run/inbox/*.done.json`；
   补「启动时无信封 → 下一 tick 信封到达 → 被消费并推进」的用例。
3. **DSH 未确认终止时重启可能并发重派**：不要把督导自身 PID 当作远端 worker 的存活证据。
   修：凡「远端会话未确认终止」一律暂停并落 wake（`remote_unconfirmed`），直到确认；补用例。
4. **无关风险 note 触发误暂停**：`affects_current=false` 的 note 改变账本字节，被当成禁写违规。
   修：禁写判定只看**受保护文件集**（worker 能写的那些），账本只允许追加本任务相关事件；
   补「无关 note 前后快照 + worker 正常完工」的对照用例。
5. **暂停后失去静默监督**：`wake_packet.json` 存在时每个 tick 提前返回，仍在跑的进程树不再被 `stall_timeout_s` 回收。
   修：暂停只停「新业务动作」，**仍持有时继续做 stall 监督与回收**；补用例（软预算触发后静默至 300s → 回收并切组）。

## P2（必须修）

1. **旧通道 `timeout_s` 为 `None`** → `dispatch.requested` 形状要求 int。修：用**生效超时**（组配置缺省时取执行器默认值），
   不放宽 `ledger_shapes`。
2. **合法 `conclusion=fail` 报告被通用错误吞掉**：先跑只允许 pass 的 `_release_basis` 再判阻断 finding。
   修：先分流阻断 finding（`fail` → `repair`），把任务目标与原因带进 wake packet；补用例。

## 顺带（同一轮，别开第二轮）

`tests/support.py` 的 `EXPECTED_DEBT_TOTAL` 37→**39**、`EXPECTED_DEBT_OUTSTANDING` 按实测补两项
（ARCH rev38、rev39 两条占位债，顺序照 `review_debt.outstanding('.')` 的真实输出），注释写清来源。

## 验收

```
py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop tests.test_supervisor_queue
py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro tests.test_agents_config
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```
三条 `exit=0`。落 `run/22..28-*.out`（每条 finding 一条）+ `29-targeted.out` + `30-arch-check.out`；
`report.md` 追加「评审 R1 处置」，逐条写「已修 + 证据文件」。仍不发起自评审。
