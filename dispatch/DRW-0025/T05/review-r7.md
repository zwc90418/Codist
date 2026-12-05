静态复审通过：`tests/test_supervisor_wake.py:349` 的新增反例将 `gates.log` 唯一一行指向红门禁 `C-01` 的输出 `run/01-C-01.out`，但门禁 ID 写为 `C-02`、退出码为 `0`；它断言 tick 动作为 `wake`、tick 与唤醒记录的触发原因均为 `red_evidence_missing`，且不产生 `task.completed` 或 `task.accepted`，原有八个反例也全部保留。

```json
{"verdict":"pass","p0":0,"p1":0,"p2":0,"p3":0}
```