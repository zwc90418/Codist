<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=src/codist/supervisor_wake.py,tests/test_supervisor_wake.py -->

# 裁定 R4（T05）：复审 2×P1 + 1×P2 的修法（红步骤不许在完工树复跑）

复审 r2 全文 `dispatch/DRW-0025/T05/review-r2.md`，结论 `fail`（P0=0/P1=2/P2=1）。三条都成立，按下面修。

## P1-1（我上一轮让你复跑全部门禁，做过头了）

图纸里 **C-01 与 C-02 命令相同**：C-01 要求**实现前**红（退 1 / `AssertionError`），C-02 要求**实现后**绿（退 0）。
"完工时把所有注册命令复跑一遍"必然把 C-01 判红 → 永远无法验收。修法：

- 验收时**只复跑 green 步骤**（`expect` 语义是"退出 0 / 通过"的那些）；
- **red 步骤不复跑**，改为核验"实现前留下的失败证据"：`run/` 里对应的 `.out` 文件必须存在、
  哈希与 `report.md`/`gates.log` 记录一致，且其 mtime 早于本任务实现的落盘时间；
- 新增用例：同一命令的 red 步骤（历史失败收据齐全）+ green 步骤（现在退 0）→ 正常推进；
  red 步骤**缺**失败收据 → `wake`（`red_evidence_missing`），不推进；
  green 步骤实跑非零 → `wake`（你现在已有这条，保留）。

## P1-2 账本漂移判定过粗

现在只比"账本头"，验收期间追加一条**无关** `note.recorded`（`affects_current=false`）就会误暂停。
修：把"漂移"定义为**与本任务相关的事实变化**，至少：

- 允许：`note.recorded`（任意 `affects_current`）、**其它任务**的事件、`arch.registered`、`review.*`；
- 拒绝（→ `wake`）：本任务的 `task.*` 事件、本任务受审报告/收据/信封的字节变化、图纸 pin 变化、`dispatch.*` 属于本 `dispatch_id` 的重复/冲突写入。

补用例：验收期间追加无关 note → 仍推进到 `accept`；追加本任务 `task.*` → 暂停。

## P2-1 连续静默阈值在暂停/恢复后丢失

暂停再恢复后 `self.stalls` 归零，第二组再静默只算第一次，可能无限切组。
修：静默计数落在**可持久化**的状态里（`run/supervisor/stall.json` 或 `heartbeat.json` 的字段），
恢复后接着计数；补用例：两组连续静默 → 达阈值唤醒督导（`wake`），不静默地一直切组。

## 验收

```
py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop
py -X utf8 -m codist.arch check arch/ARCH-0001.md
```
两条 `exit=0`；证据落 `run/31..34-*.out`；`report.md` 追加「评审 R2 处置」逐条写清。
仍不发起自评审（督导侧跑）。
