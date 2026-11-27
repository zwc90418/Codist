
## 10.15 2026-11-28 02:35 DRW-0028/T02 第 3 轮：代码全绿却发不出评审——自检提示词自相矛盾（开 DRW-0038 修通道）

- `D-187e0d166c37`（1297 s）：worker 按独立调查的结构性重做把代码与用例全做绿——
  `supervisor_preview.py` **392 行**（净减 7）、单语法白名单落地、`F-02` 0 行收口、`F-08`/`F-12`/`F-13` 按构造消灭、
  5 处历史非标准正对照迁为拒例、四门 + `arch check` + 47/47 全绿、写集零越界、禁改快照零变更。**代码侧已经达标**。
- 卡点在评审通道：`codist.review run` 连续 4 轮（15 次探针）全部失败，worker 按协议 `propose(repair)` 停手，未伪造评审记录。
- 我自己实测复现（`run/investigations/probe_diag.py`，三次）：`terminal=succeeded`、`exit=0`、`receipt_hash` 空、
  `error=receipt_unverifiable`，输出文件是 `OK\n{"request_hash":…,"result":{"status":"OK"}}`。
  根因：`_PROBE_PROMPT = "只回 OK。不要调用工具、不要写文件。"` 与同一次调用追加的「以一段 JSON 回执收尾」互斥，
  模型两个都照做 → 严格 `json.loads` 必挂。**这是一条自检永远判自己失败的死路**，而它挡的是全仓所有评审。
- 旁证：agy 回落不可救——评审提示词远超 REQ-170 的 30000 字符上限，被正确拒绝（那是上限在起作用，不是缺陷）。
  这一条记 P2 债：评审没有可用的第二通道。
- 处置：开 **DRW-0038**（独立 repair 图，rev1 hash `b3576564…`，单 `fix-only` 任务，写集
  `channel_adapter.py` + `tests/test_channel_adapter.py`，scope `REQ-170`/`AC-196`，三条 case 在 C-03/C-04/C-05 点名）：
  `drawing check --stage full` 一次 pass → placeholder + 债表第 63 条 → `queue add --repair`（已激活）→
  guidance `8d937e89…`。判定强度不放宽：夹带额外文字仍判失败。
- 教训（写下来）：**自检提示词必须与它所验证的回执契约同源**，否则探针会周期性地把自己判死，而这种失败看起来像「通道坏了」。
